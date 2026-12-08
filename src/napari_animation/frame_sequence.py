from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Sequence
from typing import TYPE_CHECKING

import numpy as np
from napari.utils.events import EmitterGroup

from .interpolation import (
    Interpolation,
    InterpolationMap,
    interpolate_viewer_state,
)
from .utils import pairwise
from .viewer_state import ViewerState

if TYPE_CHECKING:
    import napari

    from .key_frame import KeyFrame, KeyFrameList


class LRUDict(dict):
    def __init__(self, *args, cache_size=None, **kwargs):
        self._cache_size = None
        if cache_size is not None and cache_size > 0:
            self._cache_size = cache_size
        self._q = deque()
        super().__init__(*args, **kwargs)

    def __getitem__(self, key):
        value = super().__getitem__(key)
        if self._cache_size is not None:
            # bring that key back to the top
            self._q.remove(key)
            self._q.append(key)
        return value

    def __setitem__(self, key, value):
        if self._cache_size is not None:
            while len(self) >= self._cache_size:
                evicted_key = self._q.popleft()
                super().__delitem__(evicted_key)
            super().__setitem__(key, value)
            self._q.append(key)

    def clear(self):
        self._q.clear()
        super().clear()


class FrameSequence(Sequence[ViewerState]):
    """Final sequence of of rendered animation frames, based on keyframes.

    This object acts like an immutable sequence of frames, interpolated from
    a sequence of (mutable) KeyFrames.  It can be indexed at any (valid) frame
    in the animation, and will inteprolate (and cache) viewer state on demand.

    If the KeyFrameList changes in any way, the cache is cleared.

    Parameters
    ----------
    key_frames : KeyFrameList
        A KeyFrameList from which to render the final frame sequence.
    """

    def __init__(self, key_frames: KeyFrameList, cache_size: int = 10) -> None:
        super().__init__()
        self._key_frames = key_frames
        key_frames.events.inserted.connect(self._rebuild_keyframe_index)
        key_frames.events.removed.connect(
            self._rebuild_keyframe_index, position='first'
        )
        key_frames.events.changed.connect(
            self._rebuild_keyframe_index, position='first'
        )
        key_frames.events.reordered.connect(self._rebuild_keyframe_index)

        self.__current_index = 0
        self.events = EmitterGroup(
            source=self, n_frames=None, _current_index=None
        )

        self.state_interpolation_map: InterpolationMap = {
            'camera.angles': Interpolation.SLERP,
            'camera.zoom': Interpolation.LOG,
            'dims.ndisplay': Interpolation.BOOL,
        }

        # cache of interpolated viewer states
        self._cache: dict[int, ViewerState] = LRUDict(cache_size=cache_size)

        # map of frame number -> (kf0, kf1, fraction)
        self._keyframe_index: dict[int, tuple[KeyFrame, KeyFrame, float]] = {}
        self._rebuild_keyframe_index()

    def _rebuild_keyframe_index(self, event=None):
        """Create a map of frame number -> (kf0, kf1, fraction)"""
        self._keyframe_index.clear()
        self._cache.clear()

        n_keyframes = len(self._key_frames)

        if n_keyframes == 0:
            self.events.n_frames(value=len(self))
            return
        elif n_keyframes == 1:
            f = 0
            kf1 = self._key_frames[0]
        else:
            f = 0
            for kf0, kf1 in pairwise(self._key_frames):
                for s in range(kf1.steps):
                    fraction = kf1.ease(s / kf1.steps)
                    self._keyframe_index[f] = (kf0, kf1, fraction)
                    f += 1

        self._keyframe_index[f] = (kf1, kf1, 0)
        self.events.n_frames(value=len(self))

    def __len__(self) -> int:
        """The total frame count of the animation"""
        return len(self._keyframe_index)

    def __getitem__(self, key: int) -> ViewerState:
        """Get the interpolated state at frame `key` in the animation."""
        if key < 0:
            key += len(self)

        if key not in self._cache:
            try:
                kf0, kf1, frac = self._keyframe_index[key]
            except KeyError as err:
                raise IndexError(
                    f'Frame index ({key}) out of range ({len(self)} frames)'
                ) from err
            if frac == 0:
                self._cache[key] = kf0.viewer_state
            else:
                self._cache[key] = interpolate_viewer_state(
                    kf0.viewer_state,
                    kf1.viewer_state,
                    frac,
                    self.state_interpolation_map,
                )

        return self._cache[key]

    def _validate_crop(self, viewer, canvas_only):
        if not canvas_only:
            raise ValueError('crop_to_data requires canvas_only=True')
        if not hasattr(viewer, 'export_figure'):
            raise ValueError(
                'crop_to_data requires napari export_figure support'
            )
        if any(
            frame.viewer_state.dims['ndisplay'] != 2
            for frame in self._key_frames
        ):
            raise ValueError('crop_to_data requires 2D keyframes')

    def iter_frames(
        self,
        viewer: napari.viewer.Viewer,
        canvas_only: bool = True,
        scale_factor: float = None,
        *,
        crop_to_data: bool = False,
    ) -> Iterator[np.ndarray]:
        """Iterate over interpolated viewer states, and yield rendered frames."""
        if crop_to_data:
            self._validate_crop(viewer, canvas_only)
        for state in self:
            if crop_to_data:
                state.apply(viewer)
                yield viewer.export_figure(
                    scale_factor=1 if scale_factor is None else scale_factor,
                    flash=False,
                )
                continue

            frame = state.render(viewer, canvas_only=canvas_only)
            if scale_factor not in (None, 1):
                from scipy import ndimage as ndi

                frame = ndi.zoom(frame, (scale_factor, scale_factor, 1))
                frame = frame.astype(np.uint8)
            yield frame

    def set_movie_frame_index(self, viewer: napari.viewer.Viewer, index: int):
        self[index].apply(viewer)
        self._current_index = index

    @property
    def _current_index(self):
        return self.__current_index

    @_current_index.setter
    def _current_index(self, frame_index):
        if frame_index != self._keyframe_index:
            self.__current_index = frame_index
            self.events._current_index(value=frame_index)

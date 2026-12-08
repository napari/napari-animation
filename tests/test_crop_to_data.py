import imageio.v3 as iio
import numpy as np
import pytest
from napari.components import ViewerModel

from napari_animation import Animation


class CanvasProbe(ViewerModel):
    def screenshot(self, **kwargs):
        return np.zeros((16, 32, 4), dtype=np.uint8)

    def export_figure(self, *, scale_factor, flash):
        assert not flash
        extent = np.zeros(
            (4 * scale_factor, 6 * scale_factor, 4), dtype=np.uint8
        )
        extent[:, :, :3] = self.dims.current_step[0] * 100
        extent[:, :, 3] = 255
        return extent


@pytest.fixture
def animation():
    viewer = CanvasProbe()
    viewer.add_image(np.zeros((2, 2, 3), dtype=np.uint8), rgb=False)
    animation = Animation(viewer)
    animation.capture_keyframe()
    viewer.dims.set_current_step(0, 1)
    animation.capture_keyframe(steps=1)
    return animation


def test_crop_to_data_export(animation, tmp_path):
    target = tmp_path / 'cropped.gif'
    animation.animate(target, crop_to_data=True, scale_factor=2)
    images = list(iio.imiter(target))

    assert len(images) == 2
    assert all(image.shape[:2] == (8, 12) for image in images)
    assert np.all(images[0][:, :, :3] == 0)
    assert np.all(images[1][:, :, :3] == 100)


def test_crop_to_data_frame_options(animation):
    frames = animation._frames
    viewer = animation.viewer
    assert all(
        image.shape == (16, 32, 4) for image in frames.iter_frames(viewer)
    )
    assert all(
        image.shape == (4, 6, 4)
        for image in frames.iter_frames(viewer, crop_to_data=True)
    )
    with pytest.raises(ValueError, match='requires canvas_only'):
        list(frames.iter_frames(viewer, canvas_only=False, crop_to_data=True))


def test_crop_rejects_incompatible_keyframes_before_export(
    animation, tmp_path
):
    animation.viewer.dims.ndisplay = 3
    animation.capture_keyframe()
    destination = tmp_path / 'not-created.gif'
    with pytest.raises(ValueError, match='requires 2D keyframes'):
        animation.animate(destination, crop_to_data=True)
    assert not destination.exists()

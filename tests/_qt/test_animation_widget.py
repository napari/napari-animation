from types import SimpleNamespace

import numpy as np
import pytest
from qtpy.QtWidgets import QWidget

from napari_animation import Animation, KeyFrame, ViewerState
from napari_animation._qt import AnimationWidget
from napari_animation._qt.frame_widget import FrameWidget
from napari_animation.easing import Easing


def test_animation_widget(make_napari_viewer, qtbot):
    viewer = make_napari_viewer()
    viewer.add_image(np.random.random((28, 28)))
    aw = AnimationWidget(viewer)
    qtbot.addWidget(aw)

    aw._capture_keyframe_callback()
    assert len(aw.animation.key_frames) == 1
    aw._capture_keyframe_callback()
    assert len(aw.animation.key_frames) == 2
    aw._replace_keyframe_callback()
    assert len(aw.animation.key_frames) == 2
    aw._delete_keyframe_callback()
    assert len(aw.animation.key_frames) == 1


def test_changing_ease_rebuilds_interpolated_frames(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    animation = parent.animation = Animation(
        SimpleNamespace(camera={}, dims={}, layers={})
    )
    widget = FrameWidget(parent)
    states = [
        ViewerState(camera={'center': (0.0, 0.0, x)}, dims={}, layers={})
        for x in (0.0, 100.0)
    ]
    frames = [
        KeyFrame(state, np.zeros((1, 1, 4)), steps=4) for state in states
    ]
    animation.key_frames.extend(frames)
    animation.key_frames.selection.active = frames[-1]
    sequence = animation._frames
    assert sequence[1].camera['center'][-1] == pytest.approx(25)

    widget.easeComboBox.setCurrentText('exponential')

    assert len(sequence) == 5
    assert sequence[0] == states[0]
    assert sequence[-1] == states[-1]
    assert sequence[1].camera['center'][-1] == pytest.approx(
        100 * Easing.EXPONENTIAL(0.25)
    )


def test_changing_ease_without_a_selected_frame_sets_capture_default(qtbot):
    parent = QWidget()
    qtbot.addWidget(parent)
    parent.animation = Animation(None)
    widget = FrameWidget(parent)

    widget.easeComboBox.setCurrentText('exponential')

    assert widget.get_easing_func() is Easing.EXPONENTIAL
    assert len(parent.animation._frames) == 0

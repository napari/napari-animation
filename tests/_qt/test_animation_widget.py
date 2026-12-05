import numpy as np
import pytest

from napari_animation._qt import AnimationWidget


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


def test_widget_edits_existing_animation(qtbot):
    from napari.components import ViewerModel

    from napari_animation import Animation

    class ViewerWithoutCanvas(ViewerModel):
        def screenshot(self, **kwargs):
            return np.zeros((16, 16, 4), dtype=np.uint8)

    viewer = ViewerWithoutCanvas(ndisplay=3)
    animation = Animation(viewer)
    animation.capture_keyframe()
    viewer.camera.zoom = 2
    animation.capture_keyframe(steps=3)
    animation.set_movie_frame_index(2)

    widget = AnimationWidget(viewer, animation=animation)
    qtbot.addWidget(widget)
    assert widget.animation is animation
    assert widget.keyframesListWidget.model().rowCount() == 2
    assert widget.saveButton.isEnabled()
    assert widget.animationSlider.isEnabled()
    assert widget.animationSlider.value() == 2

    widget._capture_keyframe_callback()
    assert len(animation.key_frames) == 3
    animation.capture_keyframe(steps=2)
    assert widget.keyframesListWidget.model().rowCount() == 4

    previous_max = widget.animationSlider.maximum()
    widget.close()
    animation.capture_keyframe()
    assert widget.animationSlider.maximum() == previous_max

    with pytest.raises(ValueError, match="same viewer"):
        AnimationWidget(ViewerWithoutCanvas(), animation=animation)

    empty_widget = AnimationWidget(viewer)
    qtbot.addWidget(empty_widget)
    assert empty_widget.animation is not animation
    assert not empty_widget.animationSlider.isEnabled()
    assert not empty_widget.saveButton.isEnabled()

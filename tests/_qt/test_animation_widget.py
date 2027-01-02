import numpy as np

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


def test_delete_selected_keyframes(make_napari_viewer, qtbot):
    viewer = make_napari_viewer()
    viewer.add_image(np.zeros((28, 28)))
    aw = AnimationWidget(viewer)
    qtbot.addWidget(aw)
    frames = aw.animation.key_frames
    delete = aw.keyframesListControlWidget.deleteButton

    for _ in range(3):
        aw._capture_keyframe_callback()
    middle = frames[1]
    frames.selection.clear()
    assert not delete.isEnabled()

    frames.selection.update([frames[0], frames[2]])
    assert delete.isEnabled()
    delete.click()
    assert list(frames) == [middle]

    frames.selection.add(middle)
    assert delete.isEnabled()
    delete.click()
    assert not frames
    assert not delete.isEnabled()

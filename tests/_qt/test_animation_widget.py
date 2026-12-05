import numpy as np
import pytest

from napari_animation._qt import AnimationWidget
from napari_animation._qt.savedialog_widget import SaveDialogWidget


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


@pytest.mark.parametrize('checked', [False, True])
def test_save_dialog_wrap_option(checked, qtbot, tmp_path, monkeypatch):
    dialog = SaveDialogWidget()
    qtbot.addWidget(dialog)

    def accept():
        option = dialog.optionsWidget.wrapCheckBox
        assert not option.isChecked()
        option.setChecked(checked)
        dialog.selectFile('animation.mp4')
        return True

    monkeypatch.setattr(dialog, 'exec_', accept)
    params = dialog.getAnimationParameters(directory=str(tmp_path))

    assert params['wrap'] is checked

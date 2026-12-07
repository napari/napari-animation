from pathlib import Path

from napari import Viewer
from qtpy.QtCore import Qt
from qtpy.QtWidgets import (
    QErrorMessage,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from napari_animation.animation import Animation

from .frame_widget import FrameWidget
from .keyframelistcontrol_widget import KeyFrameListControlWidget
from .keyframeslist_widget import KeyFramesListWidget
from .savedialog_widget import SaveDialogWidget


class AnimationWidget(QWidget):
    """Widget for interatviely making animations using the napari viewer.

    Parameters
    ----------
    viewer : napari.Viewer
        napari viewer.
    animation : napari_animation.Animation, optional
        Existing animation for the same viewer. Its keyframes can be edited
        in this widget and updates from Python appear in the keyframe list.

    Attributes
    ----------
    viewer : napari.Viewer
        napari viewer.
    animation : napari_animation.Animation
        napari-animation animation in sync with the GUI.
    """

    def __init__(
        self,
        viewer: Viewer,
        parent=None,
        *,
        animation: Animation | None = None,
    ):
        if animation is not None and animation.viewer is not viewer:
            raise ValueError(
                'Animation must use the same viewer as the widget'
            )
        super().__init__(parent=parent)
        self.viewer = viewer
        self.animation = Animation(viewer) if animation is None else animation

        # Initialise User Interface
        self.keyframesListControlWidget = KeyFrameListControlWidget(
            animation=self.animation, parent=self
        )
        self.keyframesListWidget = KeyFramesListWidget(
            self.animation.key_frames, parent=self
        )
        self.frameWidget = FrameWidget(parent=self)
        self.saveButton = QPushButton('Save Animation', parent=self)
        self.animationSlider = QSlider(Qt.Horizontal, parent=self)
        self.animationSlider.setToolTip('Scroll through animation')
        n_frames = len(self.animation._frames)
        self.animationSlider.setRange(0, max(0, n_frames - 1))
        self.animationSlider.setEnabled(bool(n_frames))
        self.animationSlider.setValue(self.animation._frames._current_index)
        self._on_keyframes_changed()
        self.keyframesListControlWidget.deleteButton.setEnabled(
            bool(self.animation.key_frames.selection.active)
        )

        # Create layout
        self.setLayout(QVBoxLayout())
        self.layout().addWidget(self.keyframesListControlWidget)
        self.layout().addWidget(self.keyframesListWidget)
        self.layout().addWidget(self.frameWidget)
        self.layout().addWidget(self.saveButton)
        self.layout().addWidget(self.animationSlider)

        # establish key bindings and callbacks
        self._add_keybind_callbacks()
        self._add_callbacks()

    def _add_keybind_callbacks(self):
        """Bind keys"""
        self._keybindings = [
            ('Alt-f', self._capture_keyframe_callback),
            ('Alt-r', self._replace_keyframe_callback),
            ('Alt-d', self._delete_keyframe_callback),
            ('Alt-a', lambda e: self.animation.key_frames.select_next()),
            ('Alt-b', lambda e: self.animation.key_frames.select_previous()),
        ]
        for key, cb in self._keybindings:
            self.viewer.bind_key(key, cb, overwrite=True)

    def _add_callbacks(self):
        """Establish callbacks"""
        self.keyframesListControlWidget.deleteButton.clicked.connect(
            self._delete_keyframe_callback
        )
        self.keyframesListControlWidget.captureButton.clicked.connect(
            self._capture_keyframe_callback
        )
        self.saveButton.clicked.connect(self._save_callback)
        self.animationSlider.valueChanged.connect(self._on_slider_moved)
        keyframes = self.animation.key_frames
        frames = self.animation._frames
        self._animation_callbacks = (
            (frames.events.n_frames, self._nframes_changed),
            (keyframes.events.inserted, self._on_keyframes_changed),
            (keyframes.events.removed, self._on_keyframes_changed),
            (keyframes.events.changed, self._on_keyframes_changed),
            (
                keyframes.selection.events.active,
                self._on_active_keyframe_changed,
            ),
            (frames.events._current_index, self._on_frame_index_changed),
        )
        for event, callback in self._animation_callbacks:
            event.connect(callback)

    def _input_state(self):
        """Get current state of input widgets as {key->value} parameters."""
        return {
            'steps': int(self.frameWidget.stepsSpinBox.value()),
            'ease': self.frameWidget.get_easing_func(),
        }

    def _capture_keyframe_callback(self, event=None):
        """Record current key-frame"""
        self.animation.capture_keyframe(**self._input_state())

    def _replace_keyframe_callback(self, event=None):
        """Replace current key-frame with new view"""
        self.animation.capture_keyframe(**self._input_state(), insert=False)

    def _delete_keyframe_callback(self, event=None):
        """Delete current key-frame"""
        if self.animation.key_frames.selection.active:
            self.animation.key_frames.remove_selected()
        else:
            raise ValueError('No selected keyframe to delete !')

    def _on_keyframes_changed(self, event=None):
        n_keyframes = len(self.animation.key_frames)
        has_frames = bool(self.animation.key_frames)

        self.keyframesListControlWidget.deleteButton.setEnabled(has_frames)
        self.keyframesListWidget.setEnabled(has_frames)
        self.frameWidget.setEnabled(has_frames)
        self.saveButton.setEnabled(n_keyframes > 1)

    def _on_frame_index_changed(self, event=None):
        """Callback on change of last set frame index."""
        frame_index = event.value
        self.animationSlider.blockSignals(True)
        self.animationSlider.setValue(frame_index)
        self.animationSlider.blockSignals(False)

    def _on_active_keyframe_changed(self, event):
        """Callback on change of active keyframe in the key frames list."""
        active_keyframe = event.value
        self.keyframesListControlWidget.deleteButton.setEnabled(
            bool(active_keyframe)
        )

    def _on_slider_moved(self, event=None):
        frame_index = event
        if frame_index < len(self.animation._frames):
            with self.animation.key_frames.selection.events.active.blocker():
                self.animation.set_movie_frame_index(frame_index)

    def _save_callback(self, event=None):
        saveDialogWidget = SaveDialogWidget(self)
        animation_kwargs = saveDialogWidget.getAnimationParameters(
            self, 'Save animation', str(Path.home())
        )

        if animation_kwargs.get('filename', None) is not None:
            try:
                self.animation.animate(**animation_kwargs)
            except ValueError as err:
                # Should handle other types, differently maybe
                error_dialog = QErrorMessage()
                error_dialog.showMessage(str(err))
                error_dialog.exec_()

    def _nframes_changed(self, event):
        has_frames = bool(event.value)
        self.animationSlider.setEnabled(has_frames)
        self.animationSlider.blockSignals(has_frames)
        self.animationSlider.setMaximum(event.value - 1 if has_frames else 0)

    def closeEvent(self, ev) -> None:
        # release callbacks
        for key, _ in self._keybindings:
            self.viewer.bind_key(key, None)
        for event, callback in self._animation_callbacks:
            event.disconnect(callback)
        return super().closeEvent(ev)

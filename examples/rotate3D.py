"""
Rotate a 3D image through 360 degrees
=====================================

Rotate the viewing direction around the camera's up direction. Five
keyframes, spaced a quarter turn apart, let napari animate a complete
turn at a constant speed. A single transition from 0 to 360 degrees
would interpolate between two identical orientations.
"""

import napari
import numpy as np
from scipy.spatial.transform import Rotation

from napari_animation import Animation
from napari_animation.easing import Easing

# Adjust these settings to frame your image and control the rotation speed.
initial_angles = (0.0, 0.0, 90.0)
zoom = 7.0
fps = 30
steps_per_quarter_turn = 30

# Two offset blocks make the changing orientation easy to see.
volume = np.zeros((48, 48, 48), dtype=np.uint8)
volume[8:28, 10:24, 12:36] = 160
volume[20:39, 23:35, 26:35] = 255

viewer = napari.Viewer(ndisplay=3)
viewer.add_image(volume, name="Blocks")
viewer.camera.angles = initial_angles
viewer.camera.zoom = zoom

animation = Animation(viewer)
animation.capture_keyframe()
view = np.asarray(viewer.camera.view_direction)
up = np.asarray(viewer.camera.up_direction)

for degrees in (90, 180, 270, 360):
    rotation = Rotation.from_rotvec(up * np.deg2rad(degrees))
    viewer.camera.set_view_direction(tuple(rotation.apply(view)), tuple(up))
    animation.capture_keyframe(steps=steps_per_quarter_turn, ease=Easing.LINEAR)

animation.animate("rotate3D.mp4", fps=fps)

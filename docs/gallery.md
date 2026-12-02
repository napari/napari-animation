# Examples gallery

Examples can be found in our [examples](https://github.com/napari/napari-animation/tree/main/examples) folder. Simple examples for both interactive and headless use of the plugin follow.

There is also a [Programmatic jupyter notebook example](https://github.com/napari/napari-animation/tree/main/examples/programmatic_notebook_example.ipynb).

## Rendering without a visible window

Keyframe thumbnails and animation frames use `viewer.screenshot()`, so
rendering requires a working OpenGL context even with
`napari.Viewer(show=False)`. Before capturing keyframes, check that
`viewer.screenshot(canvas_only=True, flash=False)` returns an image.

If Qt reports `QOpenGLWidget: Failed to create context`, check the display
backend and graphics driver. `QT_QPA_PLATFORM=offscreen` can start Qt
without a visible window, but OpenGL support still depends on the
platform. On Linux, a virtual X server with OpenGL support is another
option. See [Running napari headlessly](https://napari.org/stable/howtos/headless.html).

```{eval-rst}
.. include:: gallery/index.rst
    :start-after: :orphan:
    :end-before: .. toctree::
```

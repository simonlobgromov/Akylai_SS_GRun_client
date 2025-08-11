# animation

Fullscreen GIF animation helper used for basic UX feedback on the device.

## Contents
- `gif.py` — contains class `Animate` that loads and plays a GIF in a fullscreen OpenCV window.
- `listening.gif` — the default animation shown during recording/waiting states.

## Class: `Animate`
Public interface:
- `set_task(task: str) -> None`
  - Sets current UI state. Supported values:
    - `recording` — normal playback loop
    - `sending` — animation thread yields control (continues immediately to next loop iteration)
    - `play_answer` — normal playback loop
    - `terminate_session` — stops the animation and closes the window
- `play_gif(thread) -> None`
  - Blocks and renders the animation frames in a fullscreen window named "GIF Animation".
  - The `thread` argument should be a `threading.Thread` handle from the caller (typically `threading.current_thread()` from the control thread). The animation stops when either:
    - `self.task == 'terminate_session'`, or
    - `thread.is_alive()` becomes `False` (caller thread ended)
  - Pressing `q` also sets `terminate_session` and exits.

## How it works
- Loads `./animation/listening.gif` with PIL and extracts all frames into memory.
- Rescales frames to a target virtual display of `480x480` while preserving aspect ratio.
- Converts frames for OpenCV display and shows them in a fullscreen window.
- The current `task` influences the inner loop (e.g., `sending` fast‑paths `continue`).

## Dependencies
- `opencv-python` (cv2)
- `Pillow` (PIL)
- `numpy`

These are already part of the project’s `requirements.txt` via `pillow`; ensure `opencv-python` is installed on the device image used for development/debugging environments with a display. On minimal device images you might use a different display stack.

## Typical usage
In `app.py` the animation is controlled from the scenario flow:
```python
from animation.gif import Animate
import threading

animate = Animate()
animate.set_task('recording')
animation_thread = threading.Thread(
    target=animate.play_gif,
    args=(threading.current_thread(),)
)
animation_thread.start()

# ... run recording / sending / playback ...
animate.set_task('sending')
# ... network request ...
animate.set_task('play_answer')
# ... after playback ...
animate.set_task('terminate_session')
```

Notes:
- Passing `threading.current_thread()` lets the animation stop automatically if the control thread exits.
- To stop on demand, call `set_task('terminate_session')`.

## Troubleshooting
- No window / errors like "The function is not implemented" in cv2:
  - Your environment may be headless (no X/Wayland). Use a framebuffer‑capable build or run on a host with a display.
- Window not closing:
  - Ensure you set `terminate_session` or the passed `thread` has actually terminated.
- Performance / high CPU:
  - Large GIFs are decoded once at startup; if you replace the GIF, consider optimizing its resolution and frame count.

## Customizing
- Replace `listening.gif` with another asset and adjust `gif_path` in `gif.py` if needed.
- Modify the target `screen_width`/`screen_height` in `gif.py` for your panel resolution.
- Extend the `task` handling to add more UI states. 
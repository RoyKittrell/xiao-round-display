# Folder scenes (Mac-rendered)

Helper 2.19 discovers trusted, owner-authored Python scenes without rebuilding the
helper. Install the matching Desktop firmware once to add its generic frame
receiver. A new or edited scene after that needs no firmware flash.

Open **Scenes → Open Scenes Folder…**. This is the `scenes` directory in the
helper's Application Support directory, separate from source control and the app
bundle. Copy the repository's `scenes/soft_orbits` example into this folder, or
create another subfolder containing `scene.json` and `scene.py`.

Discovery runs every two seconds off the menu thread. Each valid scene appears
under **Scenes → Folder Scenes**, with **Show …** and its declared options.
Existing firmware scenes, carousel exclusions, saved profiles, calibration and
feed opt-ins are preserved. Unsupported firmware displays an upgrade hint rather
than attempting a transfer. Gym firmware does not offer Desktop scene controls.

## Manifest

```json
{
  "version": 1,
  "id": "my_scene",
  "name": "My Scene",
  "options": [
    {"id": "glow", "label": "Glow", "type": "bool", "default": true},
    {"id": "theme", "label": "Theme", "type": "choice", "choices": ["Gold", "Blue"], "default": "Gold"},
    {"id": "speed", "label": "Speed", "type": "range", "min": 1, "max": 10, "step": 1, "default": 3}
  ]
}
```

IDs must be unique lowercase identifiers, beginning with a letter. Manifests are
limited to 16 KB and 12 options; range controls have at most 100 steps. Invalid
folders are isolated and reported in the local `scene-plugin-catalog.json`.
Removing a folder removes its menu entry and stops its active feed. No source or
assets are deleted when another scene is selected.

## Renderer

```python
from PIL import Image, ImageDraw

def render(ctx):
    image = Image.new("RGB", (240, 240), "black")
    draw = ImageDraw.Draw(image)
    draw.ellipse((80, 80, 160, 160), fill="gold")
    return image
```

`ctx` includes `width`, `height`, `elapsed` seconds since selection, `unix_time`
and validated `options`. Return a 240 × 240 Pillow image. Keep important content
inside the circular viewport. Python code is reloaded for each frame, so edits
are picked up while playing. Store assets beside `scene.py` and resolve them
relative to `__file__`. The renderer has a two-second subprocess timeout.
This is fault isolation, **not a security sandbox**: only run code you trust with
your Mac account's privileges. Discovery alone never executes render code.

Frames use acknowledged CRC-protected RGB565 patches over the selected existing
transport. Unchanged patches are skipped. The firmware borrows its existing
background canvas, uses bounded packet storage and commits only complete frames.
The Mac attempts a render about once per second; actual playback is limited by
changed pixels and transport latency. This is suitable for dashboards and gentle
animation, not a substitute for the native high-frame-rate clock renderer.
USB is the reference path. Full-frame Bluetooth/Wi-Fi playback performance still
needs testing on each target. No external feeds are enabled by installing a scene.

## Current boundaries

Folder scenes require the Mac helper; native scenes continue independently.
Choose a native scene or use the normal top double-tap to leave a folder scene.
A disconnected Mac leaves the last complete frame visible. Folder-scene option
values are saved separately per display. They are not yet included in named
Profiles or the firmware carousel checklist. The existing native carousel and
sleep schedule can still advance/blank the display as configured.

## For an LLM adding a scene

Create one folder with the manifest and Pillow renderer above. Do not edit the
native scene enum, compile firmware, enable accounts, reset profiles or modify
other scenes. Test with `tests/check_scene_plugins.py` and follow the example.
Keep personal settings and runtime catalog/selection files out of Git.

# Folder scenes with local rendering

Helper 2.20 treats the owner's **Scenes Folder** as the scene catalogue. Every
shipped Desktop scene has a `scenes/<id>/scene.json` definition. Existing clock,
astronomy, weather and status renderers remain reusable firmware engines; their
stable IDs preserve older profiles, carousel masks and controls.

Open **Scenes → Open Scenes Folder…** in the helper. The folder lives in the
helper's Application Support directory, outside the installed app and source
repository. Discovery runs every two seconds off the menu thread. The helper
uploads changed definitions through the display's existing authenticated USB,
Bluetooth or pinned Wi-Fi connection. There is no new unauthenticated endpoint.

The XIAO caches the catalogue and renders locally. It receives drawing data once,
not a video stream. Installing a new scene that uses the supported drawing
language needs no firmware upload and no helper code changes. Complex new engine
capabilities still require a firmware update; copying arbitrary Python/C++ into
the folder does not turn it into native microcontroller code.

## Add a scene

Create a subfolder with this `scene.json`:

```json
{
  "version": 1,
  "id": "desk_orbit",
  "name": "Desk Orbit",
  "renderer": "local",
  "options": [
    {"id": "show_trail", "label": "Orbit line", "type": "bool", "default": true}
  ],
  "program": {
    "background": "#06191c",
    "commands": [
      {"type": "circle", "x": 120, "y": 120, "radius": 5, "color": "#f2d487"},
      {"type": "orbit", "x": 120, "y": 120, "rx": 85, "ry": 60,
       "radius": 4, "color": "#f2d487", "period_ms": 12000,
       "trail": {"option": "show_trail"}},
      {"type": "clock_text", "x": 72, "y": 180, "color": "#ffffff", "size": 2}
    ]
  }
}
```

It appears in **Scenes** with **Show Desk Orbit** and its declared options. The
catalogue is synchronised even before selection. Edit the JSON to update it.
The bundled **Soft Orbits** example provides palette, speed and orbit-line
options. Its original Mac renderer is preserved for reference; the new manifest
uses local rendering.

New scenes start **excluded from the carousel**, preserving the owner's existing
selection. **Include in Carousel** offers a persistent checklist for both existing
and new local scenes, including All/None. New profiles also save folder scene
inclusions, options and selected folder scene. Older profiles still load; no
profile file is rewritten merely by installing the update.

## Drawing language

Commands are drawn in order. Colours accept `"#RRGGBB"` or a 16-bit RGB565 integer.
Coordinates are pixels, clipped to the 240 × 240 canvas; the physical screen is
circular. Keep important text inside its edges.

| Type | Fields |
|---|---|
| `circle` | `x`, `y`, `radius` (0–120), `color`, optional `fill` |
| `line` | `x1`, `y1`, `x2`, `y2`, `color` |
| `rect` | `x`, `y`, `width`, `height` (1–240), `color`, optional `fill` |
| `text` | `x`, `y`, `text` (up to 32 printable ASCII characters), `color`, optional `size` (1–4) |
| `clock_text` | `x`, `y`, `color`, optional `size`, `format` (0 = HH:MM:SS, 1 = 12-hour HH:MM) |
| `orbit` | centre `x`/`y`, `rx`/`ry` (1–110), `radius` (1–16), `color`, `period_ms` (500–3600000), optional `phase` (degrees), `trail`, `trail_color` |

`clock_text` uses the existing device civil clock/RTC synchronisation. Orbit
periods describe looping artwork, not astronomical ephemerides. Motion uses the
microcontroller's local clock, so it continues when the Mac disconnects.

Options use `bool`, `choice` or integer `range` as in the bundled example. Any
supported command field may bind to an option using `{"option":"id"}`. A binding
may include a `map` from stringified option values to drawing values (for example
palette names to RGB colours). Bindings are validated data; there is no `eval`,
script execution or arbitrary expression interpreter on the display.

Each scene has at most 12 options, 24 commands and 1024 compiled bytes. The device
cache holds up to 32 native/local scene definitions within 32 KB. Scene IDs are
unique lowercase identifiers beginning with a letter. Duplicate IDs, hash
collisions, unsupported commands and oversized catalogues are rejected. Invalid
manifests are isolated and reported in the local catalogue's `errors` field.
CRC-checked, bounded transfers commit only a complete valid catalogue. An
interrupted transfer retains the previous cached version.

## Existing native engines

A built-in scene definition looks like:

```json
{"version":1,"id":"clocks","name":"Clocks","renderer":"native","native_id":2,"options":[]}
```

Keep the shipped native IDs stable. The firmware contains the fast clock faces,
images, astronomy calculations and other engine assets. Folder definitions own
catalogue membership/names; the existing clock filters, weather location controls
and explicit account/feed opt-ins continue working. Removing a definition never
deletes its engine or assets. A missing/empty cache retains a native recovery
fallback. The Mac can rediscover and restore the catalogue later.

## Cache and hardware

ESP32-S3 and C6 use a dedicated LittleFS catalogue file with complete-version
replacement and a previous-version recovery file. Existing NVS calibration,
Wi-Fi keys, partitions, Sun storage and SD files are preserved. Only an entirely
erased filesystem partition may be initialised automatically; a non-empty volume
that fails to mount is left untouched. The last selected local scene is restored
from cache after restart. Native scenes keep their existing boot behaviour.

Nordic uses a bounded session RAM cache and reports `persistent=0`; it needs the
helper to reload custom definitions after power loss. Hardware capabilities are
queried before sending the new protocol. Older firmware keeps native scenes and
shows an upgrade hint for new local scenes.

Rendering speed depends on program complexity and hardware. Existing native
clock engines retain their original rendering path; local scenes use the same
frame cadence and dirty-region display updates. USB physical validation is
reported separately from compiler/mock validation; do not assume wireless
reconnection/performance on an untested board.

## Optional Mac-rendered compatibility mode

An explicitly selected `"renderer":"mac"` scene may still use `scene.py` returning
a 240 × 240 Pillow image. This requires the Mac, uses acknowledged RGB565 patches
and is much slower than local animation. Its renderer runs in a subprocess with
a two-second timeout. This is fault isolation, **not a security sandbox**; it has
the owner's Mac privileges. Discovery never executes it. Only trusted local code
should use this mode. Mac-rendered scenes are not in the autonomous carousel.

Installation only migrates the byte-for-byte unchanged shipped Mac example, with
a local recovery copy. Owner-edited renderers and assets are kept unchanged.

## Development checks

`tests/check_local_scene_library.py` runs the real Python compiler and sync code
against the production C++ receiver under ASan/UBSan, including local motion,
cache/reboot, hot add/edit, touch exit, malformed/expired/partial uploads and safe
example migration. Run the full `tools/check.py` suite before publication.
Never commit runtime catalogues, per-device selections, cached programs, profiles,
recovery copies, credentials or user-created local scenes.

# FORM//FLUX

Python code that types itself into animated 3D sculptures (**1080×1920**, **30 FPS**, **15 s or 20 s**, H.264 MP4).

Every character visible on screen is a real character from the source code that draws the sculpture. In the bouquet episode, scene lighting picks each character along an ASCII luminance ramp instead — from `.` in deep shade to `@` in full light.

![The six FORM//FLUX sculptures: rose, butterfly, watch, cherry tree, astronaut, and bouquet](preview.jpg)

---

## Episodes

| CLI Name | Class | Title | Duration | Mode | File |
| --- | --- | --- | ---: | --- | --- |
| `rose` | `Rose` | `rose` | 15 s | Self-typing | [`episodes/rose.py`](episodes/rose.py) |
| `butterfly` | `Butterfly` | `butterfly` | 15 s | Self-typing | [`episodes/butterfly.py`](episodes/butterfly.py) |
| `watch` | `Watch` | `watch` | 15 s | Self-typing | [`episodes/watch.py`](episodes/watch.py) |
| `cherry` | `CherryTree` | `object_001` | 20 s | Formed from frame 1 | [`episodes/cherry.py`](episodes/cherry.py) |
| `astronaut` | `Astronaut` | `OBJECT_005 // THE LOST ASTRONAUT` | 20 s | Formed + pixel backdrop | [`episodes/astronaut.py`](episodes/astronaut.py) |
| `bouquet` | `Bouquet` | `OBJECT_006 // THE DIGITAL BOUQUET` | 15 s | Formed + light-ramp ASCII | [`episodes/bouquet.py`](episodes/bouquet.py) |
| `custom` | `CustomImage` | `custom` | 15 s | Uploaded image → 3D ASCII relief | [`episodes/custom.py`](episodes/custom.py) |

---

## Requirements

- **OS:** Windows, macOS, or Linux
- **GPU:** Graphics card and driver supporting **OpenGL 4.1** (used via `moderngl` in headless mode — no window opens)
- **Python:** Python 3.12+ (recommended via [uv](https://docs.astral.sh/uv/) or standard `venv`)
- **Packages** ([`requirements.txt`](requirements.txt)): `numpy`, `scipy`, `moderngl`, `Pillow`, `imageio-ffmpeg`

FFmpeg (bundled via `imageio-ffmpeg`) and the monospace font (`DejaVuSansMono-Bold.ttf`) are included with the setup.

---

## Installation

Clone the repository and install dependencies using either **uv** or standard **pip**.

### Option 1: Using `uv` (recommended)

```bash
git clone https://github.com/kushagra0333/form-flux.git
cd form-flux
uv venv --python 3.12
uv pip install -r requirements.txt
```

### Option 2: Using standard `venv` + `pip`

```bash
git clone https://github.com/kushagra0333/form-flux.git
cd form-flux
python -m venv .venv
```

Activate the virtual environment, then install dependencies:

- **Windows (PowerShell):**
  ```powershell
  .venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  ```
- **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  pip install -r requirements.txt
  ```

---

## Usage

Run [`render.py`](render.py) with an episode name. No preview window opens; progress prints to the terminal every 45 frames and outputs are written to `out/` by default (no audio track).

### Render full videos

```bash
uv run render.py rose         # out/formflux_rose.mp4
uv run render.py butterfly    # out/formflux_butterfly.mp4
uv run render.py watch        # out/formflux_watch.mp4
uv run render.py cherry       # out/formflux_cherry.mp4
uv run render.py astronaut    # out/formflux_astronaut.mp4
uv run render.py bouquet      # out/formflux_bouquet.mp4
```

*(If using standard `venv`, replace `uv run` with `python`.)*

### Render still frames (PNG)

Pass one or more timestamps in seconds with `--still` to inspect frames quickly without encoding a video:

```bash
uv run render.py rose --still 9.5 12
```

Saves `out/rose_09.50.png` and `out/rose_12.00.png`.

### Render a custom uploaded image (CLI)

```bash
uv run render.py custom --image path/to/photo.jpg --theme sakura --ramp standard --density 1.0 --speed 1.0
```

### Web Studio (Interactive Browser App)

Launch the hybrid FastAPI web studio to browse and preview every sculpture in the browser, customize themes/ramps/speed/density, share personalized Gift View links, and upload any image to animate in 3D ASCII:

```bash
uv run uvicorn web.server:app --reload
```

Then open `http://127.0.0.1:8000` in your browser.

### Docker

Build and run the headless EGL renderer with:

```bash
docker build -t form-flux .
docker run --rm -p 8001:8001 -e PORT=8001 form-flux
```

This maps the app to `http://127.0.0.1:8001`, avoiding a conflict when port 8000 is already in use. The container uses Mesa EGL for headless OpenGL and does not need an X display.

- **Choose any sculpture:** Switch between all 6 built-in episodes plus **Custom Image**.
- **Customize live:** Pick a color theme, ASCII character ramp (preset or custom), animation speed, and glyph density.
- **Share with loved ones:** Add an optional dedication message and sender name to generate a `/share/<id>` link that opens directly in clean **Gift View** mode.
- **Upload & animate an image:** Drop or select a PNG, JPEG, or WebP photo for instant live 3D ASCII depth-relief animation and backend MP4 export.
- **Export:** Record a `.webm` clip directly from the browser (`MediaRecorder`) or trigger a full 1080×1920 H.264 `.mp4` render via the OpenGL backend (`moderngl`).

### CLI options

| Argument | Description | Default |
| --- | --- | --- |
| `episode` | Episode to render: `rose`, `butterfly`, `watch`, `cherry`, `astronaut`, `bouquet` | *(required)* |
| `--still T [T ...]` | Save PNG still frames at the given timestamp(s) in seconds instead of an MP4 | `None` |
| `--out DIR` | Output directory for rendered `.mp4` or `.png` files | `out` |

### Video export settings

Videos are encoded via FFmpeg ([`engine/export.py`](engine/export.py)) with:

- **Resolution & FPS:** 1080×1920, 30 FPS
- **Codec:** H.264 (`libx264`, `high` profile, `slow` preset, `crf=18`)
- **Color & Pixel Format:** `yuv420p`, BT.709 color space/primaries/transfer, `tv` range
- **Streaming:** `+faststart` moov atom placement

---

## Project Structure

```text
form-flux/
├── render.py                  # CLI entrypoint (video & still rendering)
├── requirements.txt           # Python dependencies
├── preview.jpg                # Gallery preview of all six episodes
├── engine/                    # Shared rendering & animation engine
│   ├── camera.py              # Camera rig and projection
│   ├── episode.py             # Base Episode interface and defaults
│   ├── export.py              # FFmpeg H.264 MP4 writer
│   ├── geometry.py            # Curved sheets, tubes, ellipsoids, normals, curvature
│   ├── glyphs.py              # Font atlas, GPU instancing, per-character shading
│   ├── lighting.py            # Key/rim lights, shadows, occlusion
│   ├── particles.py           # Character flight and detachment physics
│   ├── pixels.py              # Optional pixel-art backdrop layers & dithering
│   ├── quotes.py              # Extracts lines of source code for glyph text
│   ├── renderer.py            # OpenGL frame pipeline & bloom pass
│   ├── sampling.py            # Lays rows of characters across 3D surfaces
│   └── timeline.py            # Tracks which function is quoted and when
├── episodes/                  # Individual 3D sculpture definitions
│   ├── rose.py                # 01 — Golden-angle rose typed petal by petal
│   ├── butterfly.py           # 02 — Swallowtail flying on its own source
│   ├── watch.py               # 03 — Skeleton watch with working gear train
│   ├── cherry.py              # OBJECT_001 — White cherry tree at night
│   ├── astronaut.py           # OBJECT_005 — The Lost Astronaut
│   └── bouquet.py             # OBJECT_006 — The Digital Bouquet
└── fonts/
    ├── DejaVuSansMono-Bold.ttf
    └── LICENSE_DEJAVU.txt
```

---

## Creating a New Episode

1. Copy an existing episode such as [`episodes/butterfly.py`](episodes/butterfly.py) to `episodes/<name>.py`.
2. Subclass `Episode` from [`engine/episode.py`](engine/episode.py) and implement:
   - **Attributes:** `title`, `duration`, `parts`, `palette` (plus optional `lights`, `fov`, `glow`, `halo`, `fill`, `cell`, `rest_time`)
   - **Required methods:** `cues()`, `pose(t)`, `births()`, `tones()`, `camera(t)`
3. Register your class in `EPISODES` inside [`render.py`](render.py).

### Optional `Episode` & `Part` controls

| Option | Effect | Used in |
| --- | --- | --- |
| `formed = True` | Object is complete from the very first frame (no typing-in phase) | `cherry`, `astronaut`, `bouquet` |
| `Part(single=True)` | Renders one character per petal, particle, or star | `cherry` |
| `finish(t, gain, loose)` | Adjusts live per-character brightness and detachment | `cherry`, `astronaut`, `bouquet` |
| `tint(t, tone, text)` | Modifies each character's color (`deep` to `pale`) per frame | `astronaut`, `bouquet` |
| `settle = (start, end)` | Delays when a newly typed surface begins occluding geometry behind it | Engine default `(0.45, 0.80)` |
| `relief` (on `Part`) | Adds softly shaded cloth backing behind large readable characters | `astronaut` |
| `symbols` / `swap` | Controls which punctuation stays from code vs. swapping to `@#%` / `+=<` | `astronaut` |
| `backdrop()` | Returns pixel-art layers `(image, x, y)` drawn behind the sculpture in `cell`-pixel blocks (`█` renders a solid block) | `astronaut` |
| `ramp=1` (on `Part`) | Selects characters by lighting from `.` (shade) to `@` (highlight) | `bouquet` |
| `even=True` (on `Part`) | Distributes rows evenly across a surface | `bouquet` |
| `sparkle = 0.0` | Disables character twinkling and re-typing flicker | `bouquet` |
| `hollow` | Controls shade reach inside folds | `bouquet` |

### Quick customization tips

- **Cherry tree:** Change the `seed` passed to `generate_cherry_tree()` to alter branching; adjust `self.grip` in `plant()` to change falling petal density.
- **Bouquet:** Edit the `ROSES` table to adjust each rose's color, position, size, opening angle, and timing.

---

## License & Credits

- Licensed under the **MIT License** — see [`LICENSE`](LICENSE) (original project copyright © 2026 [Sxnjiq](https://github.com/Sxnjiq/formflux)). Keep the copyright and license notice when redistributing or modifying.
- Font: **DejaVu Sans Mono** (`fonts/DejaVuSansMono-Bold.ttf`), distributed under its own free license — see [`fonts/LICENSE_DEJAVU.txt`](fonts/LICENSE_DEJAVU.txt).

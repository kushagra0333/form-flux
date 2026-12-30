"""Custom image episode: turns any uploaded image into a 3D ASCII relief."""
import pathlib

import numpy as np
from PIL import Image, ImageOps

from engine.episode import Episode
from engine.geometry import Part, rotate, smooth
from engine.lighting import Lights
from engine.timeline import Cue

DEFAULT_PALETTE = {
    "surface": ((0.06, 0.08, 0.14), (0.28, 0.52, 0.92), (0.86, 0.94, 1.00)),
}

THEMES = {
    "cyber": {
        "surface": ((0.04, 0.09, 0.16), (0.12, 0.72, 0.95), (0.82, 0.98, 1.00)),
    },
    "rose": {
        "surface": ((0.14, 0.03, 0.06), (0.78, 0.16, 0.34), (1.00, 0.78, 0.86)),
    },
    "sakura": {
        "surface": ((0.12, 0.06, 0.10), (0.90, 0.56, 0.72), (1.00, 0.92, 0.96)),
    },
    "gold": {
        "surface": ((0.13, 0.08, 0.02), (0.86, 0.58, 0.14), (1.00, 0.93, 0.68)),
    },
    "emerald": {
        "surface": ((0.02, 0.11, 0.07), (0.14, 0.78, 0.48), (0.78, 1.00, 0.88)),
    },
    "ivory": {
        "surface": ((0.08, 0.08, 0.09), (0.62, 0.62, 0.66), (0.98, 0.98, 1.00)),
    },
}

RAMPS = {
    "standard": ".:=+*#%@",
    "blocks": " .:-=+*#",
    "minimal": " ·.:+*#@",
    "binary": "00110111",
    "symbols": ".~^+=#%@",
    "dense": " .',:;clodxkO0KXNWM",
}


def load_image_fields(image_path, cols=110, max_rows=140):
    """Load an image into normalized luminance[rows, cols] and true RGB[rows, cols, 3]."""
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img).convert("RGB")
    w, h = img.size
    aspect = h / max(w, 1)
    rows = int(np.clip(round(cols * aspect), 48, max_rows))
    img = img.resize((cols, rows), Image.Resampling.LANCZOS)
    rgb = np.asarray(img, dtype=np.float32) / 255.0
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    lo, hi = np.percentile(lum, [2, 98])
    if hi - lo > 1e-3:
        lum = np.clip((lum - lo) / (hi - lo), 0.0, 1.0)
    return lum, rgb


def load_heightfield(image_path, cols=110, max_rows=140):
    """Load an image into a normalized luminance grid [rows, cols]."""
    lum, _ = load_image_fields(image_path, cols=cols, max_rows=max_rows)
    return lum


def build_relief_sheet(lum, width=1.65, depth=0.38):
    """Turn luminance[rows, cols] into a 3D sheet P[1, nu, nv, 3]."""
    rows, cols = lum.shape
    height = width * (rows / max(cols, 1))
    # u runs left-to-right across columns; v runs bottom-to-top across rows
    xs = np.linspace(-width / 2, width / 2, cols)[:, None]
    ys = np.linspace(-height / 2, height / 2, rows)[None, :]
    z_grid = np.flipud(lum).T
    zs = (z_grid - 0.5) * depth
    sheet = np.stack([
        np.broadcast_to(xs, (cols, rows)),
        np.broadcast_to(ys, (cols, rows)),
        zs,
    ], axis=-1)
    return sheet[None, ...]


def animate_relief(sheet, lum_u_v, t, speed=1.0, motion=0.22):
    """Apply smooth breathing wave and gentle 3D sway to the relief sheet."""
    p = sheet.copy()
    u = p[..., 0]
    v = p[..., 1]
    wave = np.sin(t * 1.4 * speed + u * 2.4 + v * 1.8) * 0.035 * motion * 4.5
    pulse = 1.0 + 0.06 * np.sin(t * 0.9 * speed)
    p[..., 2] = p[..., 2] * pulse + wave * (0.35 + 0.65 * lum_u_v[None, ...])
    p = rotate(p, "y", np.sin(t * 0.55 * speed) * motion)
    p = rotate(p, "x", np.cos(t * 0.42 * speed) * motion * 0.45)
    return p


class CustomImage(Episode):
    title = "custom"
    duration = 15.0
    formed = True
    fov = 26.0
    fill = 0.16
    glow, halo = 0.24, 0.90
    sparkle = 0.35
    hollow = 0.65
    lights = Lights(key=(-0.45, 0.65, 1.15), key_gain=1.15,
                    ambient=0.34, rim=0.50, through=0.18, span=2.4)

    def __init__(self, image_path=None, theme="cyber", ramp="standard",
                 density=1.0, speed=1.0, title="custom", message="",
                 build_mode="scratch", depth=0.38, motion=0.22, glow=0.24):
        self.title = title or "custom"
        self.message = message or ""
        self.build_mode = "scratch" if build_mode == "scratch" else "formed"
        self.formed = self.build_mode == "formed"
        self.speed = float(np.clip(speed, 0.25, 2.5))
        self.density = float(np.clip(density, 0.5, 1.8))
        self.depth = float(np.clip(depth, 0.05, 0.9))
        self.motion = float(np.clip(motion, 0.0, 0.5))
        self.glow = float(np.clip(glow, 0.05, 0.6))
        self.palette = dict(THEMES.get(theme, DEFAULT_PALETTE))
        self.ramp_chars = RAMPS.get(ramp, ramp if len(ramp) >= 2 else RAMPS["standard"])
        self.parts = [
            Part("surface", "surface", glyph=0.029,
                 density=self.density, relief=0.12, ramp=1.0, even=True),
        ]

        if image_path and pathlib.Path(image_path).exists():
            lum, rgb = load_image_fields(image_path)
            self.img_rgb = np.transpose(np.flipud(rgb), (1, 0, 2)).astype(np.float32)
        else:
            # Fallback procedural radial sculpture when no image is supplied
            y, x = np.mgrid[-1:1:120j, -1:1:100j]
            r = np.sqrt(x * x + y * y)
            lum = np.clip(0.55 + 0.45 * np.cos(r * 7.5) * np.exp(-r * 1.1), 0.0, 1.0)
            self.img_rgb = None

        self.lum = np.flipud(lum).T.astype(np.float32)
        self.base_sheet = build_relief_sheet(lum, depth=self.depth)

    def cues(self):
        return [
            Cue(0.0, load_heightfield, "sampling image luminance"),
            Cue(4.5, build_relief_sheet, "sculpting 3d relief"),
            Cue(9.5, animate_relief, "breathing in motion"),
        ]

    def pose(self, t):
        return {
            "surface": animate_relief(
                self.base_sheet, self.lum, t,
                speed=self.speed, motion=self.motion,
            )
        }

    def births(self):
        shape = self.base_sheet.shape[:3]
        if self.formed:
            return {"surface": np.zeros(shape, dtype=np.float32)}
        # Build from scratch: characters type & fly in from bottom-center outward
        _, nu, nv = shape
        u = np.linspace(-1.0, 1.0, nu)[:, None]
        v = np.linspace(0.0, 1.0, nv)[None, :]
        dist = np.sqrt((u * 0.85) ** 2 + (v * 0.65) ** 2)
        dist = (dist - dist.min()) / max(float(dist.max() - dist.min()), 1e-6)
        birth_grid = 0.25 + dist * 6.5
        return {"surface": birth_grid[None, ...].astype(np.float32)}

    def tones(self):
        return {"surface": self.lum[None, ...].astype(np.float32)}

    def rgb_colors(self):
        if self.img_rgb is None:
            return None
        return {"surface": self.img_rgb[None, ...]}

    def finish(self, t, gain, loose):
        # Subtle breathing luminance across the whole frame
        pulse = 0.96 + 0.08 * np.sin(t * 1.1 * self.speed)
        return gain * pulse, np.zeros_like(loose)

    def camera(self, t):
        angle = np.sin(t * 0.35 * self.speed) * 0.14
        dist = 5.15 - 0.18 * smooth(0.0, self.duration, t)
        eye = (np.sin(angle) * dist, 0.06 * np.sin(t * 0.5 * self.speed), np.cos(angle) * dist)
        return eye, (0.0, 0.0, 0.0), 0.0

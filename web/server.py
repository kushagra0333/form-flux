"""FORM//FLUX hybrid web server: serves the interactive UI, share links,
custom image uploads, and real OpenGL/moderngl MP4 rendering jobs.
"""
import importlib
import io
import json
import pathlib
import re
import secrets
import threading
import time
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATIC_DIR = pathlib.Path(__file__).resolve().parent / "static"
OUT_DIR = ROOT / "out"
UPLOAD_DIR = OUT_DIR / "uploads"
SHARES_FILE = OUT_DIR / "shares.json"

OUT_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_IMAGE_TYPES = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/webp": ".webp",
}
MAX_UPLOAD_BYTES = 12 * 1024 * 1024  # 12 MB
SAFE_ID = re.compile(r"^[a-zA-Z0-9_-]{4,40}$")
SAFE_FILE = re.compile(r"^[a-zA-Z0-9_.-]+$")

EPISODES = [
    {
        "id": "rose",
        "class": "Rose",
        "title": "Rose",
        "code": "OBJECT_01",
        "duration": 15,
        "mode": "Self-typing",
        "description": "Golden-angle crimson rose typed petal by petal from its own source.",
        "accent": "#e84a72",
        "defaultTheme": "rose",
        "defaultRamp": "standard",
    },
    {
        "id": "butterfly",
        "class": "Butterfly",
        "title": "Butterfly",
        "code": "OBJECT_02",
        "duration": 15,
        "mode": "Self-typing",
        "description": "Swallowtail wings beating in flight, woven from mathematical curves.",
        "accent": "#f0a830",
        "defaultTheme": "gold",
        "defaultRamp": "symbols",
    },
    {
        "id": "watch",
        "class": "Watch",
        "title": "Skeleton Watch",
        "code": "OBJECT_03",
        "duration": 15,
        "mode": "Self-typing",
        "description": "Mechanical bronze gear train and sweeping hands ticking in real time.",
        "accent": "#d9a066",
        "defaultTheme": "gold",
        "defaultRamp": "blocks",
    },
    {
        "id": "cherry",
        "class": "CherryTree",
        "title": "Cherry Tree",
        "code": "OBJECT_001",
        "duration": 20,
        "mode": "Formed + particles",
        "description": "White blossom canopy drifting petals under a quiet night sky.",
        "accent": "#f2b8cf",
        "defaultTheme": "sakura",
        "defaultRamp": "minimal",
    },
    {
        "id": "astronaut",
        "class": "Astronaut",
        "title": "The Lost Astronaut",
        "code": "OBJECT_005",
        "duration": 20,
        "mode": "Formed + pixel backdrop",
        "description": "Zero-gravity drifter framed against a dithered deep-space nebula.",
        "accent": "#5cc8ff",
        "defaultTheme": "cyber",
        "defaultRamp": "symbols",
    },
    {
        "id": "bouquet",
        "class": "Bouquet",
        "title": "The Digital Bouquet",
        "code": "OBJECT_006",
        "duration": 15,
        "mode": "Light-ramp ASCII",
        "description": "Wrapped bouquet of blooming roses shaded strictly by ASCII luminance.",
        "accent": "#ff6b93",
        "defaultTheme": "rose",
        "defaultRamp": "standard",
    },
    {
        "id": "custom",
        "class": "CustomImage",
        "title": "Custom Image",
        "code": "OBJECT_CUSTOM",
        "duration": 15,
        "mode": "Upload + 3D relief",
        "description": "Upload any photo and watch it transform into a living 3D ASCII sculpture.",
        "accent": "#34d399",
        "defaultTheme": "cyber",
        "defaultRamp": "standard",
    },
]

EPISODE_MAP = {e["id"]: e for e in EPISODES}

THEMES = [
    {"id": "rose", "name": "Crimson Rose", "shade": "#240810", "mid": "#d93b68", "pale": "#ffd1e0", "bg": "#0b0508"},
    {"id": "sakura", "name": "Sakura Night", "shade": "#1e0e18", "mid": "#e892b6", "pale": "#ffedf5", "bg": "#09060b"},
    {"id": "cyber", "name": "Cyber Cyan", "shade": "#081726", "mid": "#22b8f0", "pale": "#d4f7ff", "bg": "#04080f"},
    {"id": "gold", "name": "Amber Gold", "shade": "#211505", "mid": "#e09a2b", "pale": "#fff0b8", "bg": "#0a0703"},
    {"id": "emerald", "name": "Emerald Mono", "shade": "#061f14", "mid": "#24c97d", "pale": "#c9ffea", "bg": "#030a07"},
    {"id": "ivory", "name": "Ivory Minimal", "shade": "#141417", "mid": "#a6a6b0", "pale": "#fafaff", "bg": "#060608"},
]

RAMPS = [
    {"id": "standard", "name": "Standard", "chars": ".:=+*#%@"},
    {"id": "blocks", "name": "Clean Tone", "chars": " .:-=+*#"},
    {"id": "minimal", "name": "Minimal Dots", "chars": " ·.:+*#@"},
    {"id": "symbols", "name": "Code Symbols", "chars": ".~^+=#%@"},
    {"id": "binary", "name": "Binary Pulse", "chars": "00110111"},
    {"id": "dense", "name": "Ultra Fine", "chars": " .',:;clodxkO0KXNWM"},
]

RAMP_MAP = {r["id"]: r["chars"] for r in RAMPS}
THEME_MAP = {t["id"]: t for t in THEMES}

# In-memory job tracker & lock for shares file
JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
SHARES_LOCK = threading.Lock()

# Single-threaded OpenGL live stream controller (OpenGL contexts are thread-bound)
LIVE_LOCK = threading.Lock()
LIVE_STATE = {
    "config": {
        "episode": "rose",
        "theme": "rose",
        "ramp": "standard",
        "density": 1.0,
        "speed": 1.0,
        "image_id": None,
        "message": "",
    },
    "camera": {
        "yaw": 0.0,
        "pitch": 0.0,
        "pan_x": 0.0,
        "pan_y": 0.0,
        "zoom": 1.0,
    },
    "playing": True,
    "loop": True,
    "finished": False,
    "restart": False,
    "t": 0.0,
    "duration": 15.0,
    "config_version": 1,
    "frame_seq": 0,
    "cam_dirty": False,
    "latest_jpeg": None,
    "error": None,
}
LIVE_CONDITION = threading.Condition(LIVE_LOCK)
LIVE_WORKER_STARTED = False


def _build_episode_from_config(cfg: dict):
    ep_id = cfg.get("episode", "rose")
    if ep_id not in EPISODE_MAP:
        ep_id = "rose"
    meta = EPISODE_MAP[ep_id]
    module = importlib.import_module(f"episodes.{ep_id}")
    cls = getattr(module, meta["class"])
    if ep_id == "custom":
        img_path = _find_upload(cfg.get("image_id"))
        episode = cls(
            image_path=str(img_path) if img_path else None,
            theme=cfg.get("theme", "cyber"),
            ramp=cfg.get("ramp", "standard"),
            density=float(cfg.get("density", 1.0)),
            speed=float(cfg.get("speed", 1.0)),
            title=cfg.get("message") or "custom",
            message=cfg.get("message") or "",
            build_mode=cfg.get("build_mode", "scratch"),
            depth=float(cfg.get("depth", 0.38)),
            motion=float(cfg.get("motion", 0.22)),
            glow=float(cfg.get("glow", 0.24)),
        )
    else:
        episode = cls()
        ramp = cfg.get("ramp", "")
        if ramp in RAMP_MAP:
            episode.ramp_chars = RAMP_MAP[ramp]
        elif len(ramp) >= 2:
            episode.ramp_chars = ramp
    return episode


def _live_gl_worker():
    """Dedicated thread owning a real moderngl Studio context for live streaming."""
    from PIL import Image
    from engine.renderer import HEIGHT, Studio, WIDTH

    current_version = -1
    studio = None
    last_time = time.monotonic()

    while True:
        with LIVE_LOCK:
            ver = LIVE_STATE["config_version"]
            cfg = dict(LIVE_STATE["config"])
            cam = dict(LIVE_STATE["camera"])
            playing = LIVE_STATE["playing"]
            loop = LIVE_STATE["loop"]
            finished = LIVE_STATE["finished"]
            cam_dirty = LIVE_STATE["cam_dirty"]
            LIVE_STATE["cam_dirty"] = False
            restart = LIVE_STATE["restart"]
            LIVE_STATE["restart"] = False
            if restart:
                LIVE_STATE["t"] = 0.0
                LIVE_STATE["finished"] = False
                finished = False
            cur_t = LIVE_STATE["t"]

        if ver != current_version or studio is None:
            try:
                if studio is not None:
                    try:
                        studio.ctx.release()
                    except Exception:
                        pass
                    studio = None
                episode = _build_episode_from_config(cfg)
                studio = Studio(episode, oversample=1)
                current_version = ver
                last_time = time.monotonic()
                with LIVE_LOCK:
                    LIVE_STATE["duration"] = float(episode.duration)
                    LIVE_STATE["t"] = 0.0
                    LIVE_STATE["finished"] = False
                    LIVE_STATE["error"] = None
                    cur_t = 0.0
                    finished = False
            except Exception as exc:
                with LIVE_LOCK:
                    LIVE_STATE["error"] = str(exc)
                    LIVE_CONDITION.notify_all()
                time.sleep(0.5)
                continue

        # Once constructed in play-once (share) mode, keep animating continuously
        # past `duration` so nothing restarts/rebuilds and nothing freezes.
        now = time.monotonic()
        dt = min(now - last_time, 0.25)
        last_time = now
        speed = float(cfg.get("speed", 1.0))
        dur = max(float(studio.episode.duration), 0.1)
        if playing:
            next_t = cur_t + dt * speed
            if loop:
                cur_t = next_t % dur
            else:
                cur_t = next_t
                if cur_t >= dur:
                    with LIVE_LOCK:
                        LIVE_STATE["finished"] = True

        try:
            rgb = studio.render_time(cur_t, camera_override=cam)
            img = Image.frombytes("RGB", (WIDTH, HEIGHT), rgb)
            # Resize for responsive real-time streaming while keeping exact 9:16 proportions
            img = img.resize((540, 960), Image.Resampling.BILINEAR)
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=82)
            jpeg = buf.getvalue()
            with LIVE_LOCK:
                LIVE_STATE["t"] = cur_t
                LIVE_STATE["latest_jpeg"] = jpeg
                LIVE_STATE["frame_seq"] += 1
                LIVE_STATE["error"] = None
                LIVE_CONDITION.notify_all()
        except Exception as exc:
            with LIVE_LOCK:
                LIVE_STATE["error"] = str(exc)
                LIVE_CONDITION.notify_all()
            time.sleep(0.25)


def _ensure_live_worker():
    global LIVE_WORKER_STARTED
    with LIVE_LOCK:
        if not LIVE_WORKER_STARTED:
            LIVE_WORKER_STARTED = True
            threading.Thread(target=_live_gl_worker, daemon=True).start()


def _load_shares() -> dict:
    if not SHARES_FILE.exists():
        return {}
    try:
        return json.loads(SHARES_FILE.read_text("utf-8"))
    except Exception:
        return {}


def _save_shares(data: dict) -> None:
    SHARES_FILE.write_text(json.dumps(data, indent=2), "utf-8")


def _engine_status() -> dict:
    try:
        import moderngl  # noqa: F401
        import imageio_ffmpeg  # noqa: F401
        import numpy  # noqa: F401
        import scipy  # noqa: F401
        return {"available": True, "reason": "OpenGL/moderngl renderer ready."}
    except Exception as exc:
        return {
            "available": False,
            "reason": (
                f"Backend renderer dependencies missing ({exc}). "
                "Install requirements.txt (with OpenGL 4.1 drivers) for real MP4 export. "
                "Browser preview and WebM recording still work immediately."
            ),
        }


def _find_upload(image_id: Optional[str]) -> Optional[pathlib.Path]:
    if not image_id or not SAFE_ID.match(image_id):
        return None
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = UPLOAD_DIR / f"{image_id}{ext}"
        if p.exists():
            return p
    return None


class ShareRequest(BaseModel):
    episode: str = "rose"
    theme: str = "rose"
    ramp: str = "standard"
    density: float = Field(default=1.0, ge=0.5, le=1.8)
    speed: float = Field(default=1.0, ge=0.25, le=2.5)
    build_mode: str = "scratch"
    depth: float = Field(default=0.38, ge=0.05, le=0.9)
    motion: float = Field(default=0.22, ge=0.0, le=0.5)
    glow: float = Field(default=0.24, ge=0.05, le=0.6)
    message: str = Field(default="", max_length=160)
    sender: str = Field(default="", max_length=60)
    image_id: Optional[str] = None
    yaw: float = 0.0
    pitch: float = 0.0
    pan_x: float = 0.0
    pan_y: float = 0.0
    zoom: float = 1.0


class CameraUpdate(BaseModel):
    yaw: Optional[float] = None
    pitch: Optional[float] = None
    pan_x: Optional[float] = None
    pan_y: Optional[float] = None
    zoom: Optional[float] = None
    reset: bool = False


class PlaybackUpdate(BaseModel):
    playing: Optional[bool] = None
    restart: bool = False


class StreamConfigRequest(BaseModel):
    episode: str = "rose"
    theme: str = "rose"
    ramp: str = "standard"
    density: float = Field(default=1.0, ge=0.5, le=1.8)
    speed: float = Field(default=1.0, ge=0.25, le=2.5)
    build_mode: str = "scratch"
    depth: float = Field(default=0.38, ge=0.05, le=0.9)
    motion: float = Field(default=0.22, ge=0.0, le=0.5)
    glow: float = Field(default=0.24, ge=0.05, le=0.6)
    message: str = Field(default="", max_length=160)
    image_id: Optional[str] = None
    loop: bool = True


class RenderRequest(BaseModel):
    episode: str = "rose"
    theme: str = "rose"
    ramp: str = "standard"
    density: float = Field(default=1.0, ge=0.5, le=1.8)
    speed: float = Field(default=1.0, ge=0.25, le=2.5)
    build_mode: str = "scratch"
    depth: float = Field(default=0.38, ge=0.05, le=0.9)
    motion: float = Field(default=0.22, ge=0.0, le=0.5)
    glow: float = Field(default=0.24, ge=0.05, le=0.6)
    message: str = Field(default="", max_length=160)
    image_id: Optional[str] = None
    yaw: float = 0.0
    pitch: float = 0.0
    pan_x: float = 0.0
    pan_y: float = 0.0
    zoom: float = 1.0


app = FastAPI(title="FORM//FLUX Web Studio")


@app.get("/api/health")
def health():
    return {
        "ok": True,
        "engine": _engine_status(),
    }


@app.get("/api/episodes")
def list_episodes():
    return {"episodes": EPISODES}


@app.get("/api/themes")
def list_themes():
    return {"themes": THEMES}


@app.get("/api/ramps")
def list_ramps():
    return {"ramps": RAMPS}


@app.post("/api/upload")
async def upload_image(file: UploadFile = File(...)):
    ext = ALLOWED_IMAGE_TYPES.get(file.content_type or "")
    if not ext:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file type. Please upload a PNG, JPEG, or WebP image.",
        )
    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=400,
            detail="Image is too large. Please keep uploads under 12 MB.",
        )
    image_id = f"img_{secrets.token_hex(6)}"
    dest = UPLOAD_DIR / f"{image_id}{ext}"
    dest.write_bytes(data)
    return {
        "image_id": image_id,
        "url": f"/api/uploads/{image_id}",
        "bytes": len(data),
    }


@app.get("/api/uploads/{image_id}")
def get_upload(image_id: str):
    path = _find_upload(image_id)
    if not path:
        raise HTTPException(status_code=404, detail="Uploaded image not found.")
    return FileResponse(path)


@app.post("/api/shares")
def create_share(req: ShareRequest):
    if req.episode not in EPISODE_MAP:
        raise HTTPException(status_code=400, detail="Unknown episode.")
    if req.theme not in THEME_MAP:
        raise HTTPException(status_code=400, detail="Unknown theme.")
    share_id = secrets.token_urlsafe(6).replace("-", "x").replace("_", "z")
    record = req.model_dump()
    record["id"] = share_id
    record["created_at"] = time.time()
    with SHARES_LOCK:
        shares = _load_shares()
        shares[share_id] = record
        _save_shares(shares)
    return {
        "share_id": share_id,
        "path": f"/share/{share_id}",
        "config": record,
    }


@app.get("/api/shares/{share_id}")
def get_share(share_id: str):
    if not SAFE_ID.match(share_id):
        raise HTTPException(status_code=400, detail="Invalid share id.")
    with SHARES_LOCK:
        shares = _load_shares()
        record = shares.get(share_id)
    if not record:
        raise HTTPException(status_code=404, detail="Share link not found.")
    return {"config": record}


@app.post("/api/stream/config")
def set_stream_config(req: StreamConfigRequest):
    if req.episode not in EPISODE_MAP:
        raise HTTPException(status_code=400, detail="Unknown episode.")
    engine = _engine_status()
    if not engine["available"]:
        return JSONResponse(status_code=503, content={"detail": engine["reason"]})
    with LIVE_LOCK:
        LIVE_STATE["config"] = req.model_dump()
        LIVE_STATE["loop"] = bool(req.loop)
        LIVE_STATE["finished"] = False
        LIVE_STATE["playing"] = True
        LIVE_STATE["t"] = 0.0
        LIVE_STATE["config_version"] += 1
        LIVE_STATE["error"] = None
    _ensure_live_worker()
    return {"ok": True, "config": req.model_dump()}


@app.post("/api/camera")
def update_camera(req: CameraUpdate):
    with LIVE_LOCK:
        cam = LIVE_STATE["camera"]
        LIVE_STATE["cam_dirty"] = True
        if req.reset:
            cam.update({"yaw": 0.0, "pitch": 0.0, "pan_x": 0.0, "pan_y": 0.0, "zoom": 1.0})
        else:
            if req.yaw is not None:
                cam["yaw"] = float(req.yaw)
            if req.pitch is not None:
                cam["pitch"] = float(max(-1.35, min(1.35, req.pitch)))
            if req.pan_x is not None:
                cam["pan_x"] = float(max(-3.0, min(3.0, req.pan_x)))
            if req.pan_y is not None:
                cam["pan_y"] = float(max(-3.0, min(3.0, req.pan_y)))
            if req.zoom is not None:
                cam["zoom"] = float(max(0.35, min(3.0, req.zoom)))
        return {"ok": True, "camera": dict(cam)}


@app.post("/api/playback")
def update_playback(req: PlaybackUpdate):
    with LIVE_LOCK:
        if req.playing is not None:
            LIVE_STATE["playing"] = bool(req.playing)
        if req.restart:
            LIVE_STATE["restart"] = True
            LIVE_STATE["t"] = 0.0
        return {
            "ok": True,
            "playing": LIVE_STATE["playing"],
            "t": round(LIVE_STATE["t"], 2),
            "duration": LIVE_STATE["duration"],
        }


@app.get("/api/stream/status")
def stream_status():
    with LIVE_LOCK:
        return {
            "playing": LIVE_STATE["playing"],
            "finished": LIVE_STATE["finished"],
            "loop": LIVE_STATE["loop"],
            "t": round(LIVE_STATE["t"], 2),
            "duration": LIVE_STATE["duration"],
            "frame_seq": LIVE_STATE["frame_seq"],
            "error": LIVE_STATE["error"],
            "camera": dict(LIVE_STATE["camera"]),
        }


@app.get("/api/stream")
def live_stream():
    """Live MJPEG stream of genuine OpenGL frames rendered at runtime by Studio."""
    engine = _engine_status()
    if not engine["available"]:
        return JSONResponse(status_code=503, content={"detail": engine["reason"]})
    _ensure_live_worker()

    def generate():
        last_seq = -1
        while True:
            with LIVE_CONDITION:
                LIVE_CONDITION.wait_for(
                    lambda: LIVE_STATE["frame_seq"] != last_seq, timeout=2.0
                )
                jpeg = LIVE_STATE["latest_jpeg"]
                last_seq = LIVE_STATE["frame_seq"]
            if jpeg:
                yield (
                    b"--frame\r\n"
                    b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
                )

    return StreamingResponse(
        generate(),
        media_type="multipart/x-mixed-replace; boundary=frame",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
    )


def _run_render_job(job_id: str, req: RenderRequest):
    def update(**fields):
        with JOBS_LOCK:
            JOBS[job_id].update(fields)

    try:
        update(status="initializing", message="Loading OpenGL renderer...")
        from engine.export import Mp4
        from engine.renderer import HEIGHT, WIDTH, Studio

        episode = _build_episode_from_config(req.model_dump())
        studio = Studio(episode)
        total = studio.timeline.frames
        filename = f"formflux_{req.episode}_{job_id}.mp4"
        out_path = OUT_DIR / filename
        cam_override = None
        if any([req.yaw, req.pitch, req.pan_x, req.pan_y, abs(req.zoom - 1.0) > 1e-4]):
            cam_override = {
                "yaw": req.yaw,
                "pitch": req.pitch,
                "pan_x": req.pan_x,
                "pan_y": req.pan_y,
                "zoom": req.zoom,
            }

        update(
            status="rendering",
            frame=0,
            total_frames=total,
            glyphs=int(studio.text.count),
            message=f"Rendering {total} frames ({studio.text.count:,} glyphs)...",
        )

        video = Mp4(out_path, WIDTH, HEIGHT, 30)
        start = time.time()
        try:
            for frame in range(total):
                video.write(studio.render_frame(frame, camera_override=cam_override))
                if frame % 5 == 0 or frame == total - 1:
                    elapsed = time.time() - start
                    pct = round(((frame + 1) / max(total, 1)) * 100, 1)
                    update(
                        frame=frame + 1,
                        progress=pct,
                        elapsed=round(elapsed, 1),
                        message=f"Frame {frame + 1}/{total} ({pct}%)",
                    )
        finally:
            video.close()

        update(
            status="done",
            progress=100.0,
            frame=total,
            filename=filename,
            video_url=f"/api/videos/{filename}",
            message="Render complete!",
        )
    except Exception as exc:
        update(status="error", error=str(exc), message=f"Render failed: {exc}")


@app.post("/api/render")
def start_render(req: RenderRequest):
    if req.episode not in EPISODE_MAP:
        raise HTTPException(status_code=400, detail="Unknown episode.")
    engine = _engine_status()
    if not engine["available"]:
        return JSONResponse(status_code=503, content={"detail": engine["reason"]})

    job_id = secrets.token_hex(5)
    with JOBS_LOCK:
        JOBS[job_id] = {
            "job_id": job_id,
            "episode": req.episode,
            "status": "queued",
            "frame": 0,
            "total_frames": EPISODE_MAP[req.episode]["duration"] * 30,
            "progress": 0.0,
            "message": "Queued for rendering...",
            "created_at": time.time(),
        }

    thread = threading.Thread(target=_run_render_job, args=(job_id, req), daemon=True)
    thread.start()
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str):
    with JOBS_LOCK:
        job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found.")
    return job


@app.get("/api/videos/{filename}")
def get_video(filename: str):
    if not SAFE_FILE.match(filename) or not filename.endswith(".mp4"):
        raise HTTPException(status_code=400, detail="Invalid filename.")
    path = OUT_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Video not found.")
    return FileResponse(path, media_type="video/mp4", filename=filename)


@app.get("/preview.jpg")
def preview_image():
    path = ROOT / "preview.jpg"
    if not path.exists():
        raise HTTPException(status_code=404, detail="preview.jpg not found.")
    return FileResponse(path, media_type="image/jpeg")


# Mount static assets and SPA catch-all routes
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/share/{share_id}")
def share_page(share_id: str):
    return FileResponse(STATIC_DIR / "index.html")

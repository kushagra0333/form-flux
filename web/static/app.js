/* FORM//FLUX Live OpenGL Web Studio — zero fake canvas approximation,
   100% genuine runtime frames from engine/renderer.py (Studio). */
(() => {
  "use strict";

  const state = {
    episodes: [],
    themes: [],
    ramps: [],
    engineAvailable: false,
    episode: "rose",
    theme: "rose",
    ramp: "standard",
    customRamp: "",
    speed: 1.0,
    density: 1.0,
    build_mode: "scratch",
    depth: 0.38,
    motion: 0.22,
    glow: 0.24,
    message: "",
    sender: "",
    imageId: null,
    playing: true,
    duration: 15,
    cameraMode: "orbit", // "orbit" | "pan"
    camera: {
      yaw: 0,
      pitch: 0,
      pan_x: 0,
      pan_y: 0,
      zoom: 1.0,
    },
    dragging: false,
    lastX: 0,
    lastY: 0,
    showingMp4: false,
    pollTimer: null,
    statusTimer: null,
    camTimer: null,
    camDirty: false,
    configTimer: null,
    giftMode: false,
  };

  const $ = (id) => document.getElementById(id);
  const streamImg = $("live-stream");

  function currentTheme() {
    return state.themes.find((t) => t.id === state.theme) || {
      id: "rose",
      mid: "#d93b68",
    };
  }

  function currentEpisodeMeta() {
    return state.episodes.find((e) => e.id === state.episode) || {
      id: state.episode,
      title: state.episode,
      code: "OBJECT_01",
      duration: 15,
      mode: "Self-typing",
    };
  }

  function hexToRgba(hex, alpha) {
    const h = hex.replace("#", "");
    const n = parseInt(h, 16);
    return `rgba(${(n >> 16) & 255}, ${(n >> 8) & 255}, ${n & 255}, ${alpha})`;
  }

  function applyAccent() {
    const theme = currentTheme();
    document.documentElement.style.setProperty("--accent", theme.mid);
    document.documentElement.style.setProperty("--accent-soft", hexToRgba(theme.mid, 0.18));
  }

  function updateHud() {
    const meta = currentEpisodeMeta();
    state.duration = meta.duration || 15;
    $("hud-code").textContent = meta.code;
    $("hud-mode").textContent = meta.mode;

    const msg = state.message.trim();
    const sender = state.sender.trim();
    const overlay = $("dedication-overlay");
    if (msg || sender) {
      overlay.classList.remove("hidden");
      $("dedication-text").textContent = msg;
      $("dedication-from").textContent = sender ? `— ${sender}` : "";
    } else {
      overlay.classList.add("hidden");
    }

    $("custom-upload-card").classList.toggle("hidden", state.episode !== "custom");
  }

  function renderEpisodeGrid() {
    const grid = $("episode-grid");
    grid.innerHTML = "";
    state.episodes.forEach((ep) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "ep-card" + (ep.id === state.episode ? " active" : "");
      btn.innerHTML = `
        <span class="ep-code">${ep.code}</span>
        <span class="ep-title">${ep.title}</span>
        <span class="ep-meta">${ep.duration}s · ${ep.mode}</span>
      `;
      btn.addEventListener("click", () => {
        state.episode = ep.id;
        if (ep.defaultTheme && !state.giftMode) state.theme = ep.defaultTheme;
        if (ep.defaultRamp && !state.giftMode) {
          state.ramp = ep.defaultRamp;
          state.customRamp = "";
        }
        resetCamera();
        showLiveStream();
        applyAccent();
        renderEpisodeGrid();
        updateHud();
        pushStreamConfig(true);
      });
      grid.appendChild(btn);
    });
  }

  function renderThemeSwatches() {
    const wrap = $("theme-swatches");
    if (!wrap) return;
    wrap.innerHTML = "";
    state.themes.forEach((th) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "swatch" + (th.id === state.theme ? " active" : "");
      btn.innerHTML = `<span class="swatch-dot" style="background:${th.mid}"></span>${th.name}`;
      btn.addEventListener("click", () => {
        state.theme = th.id;
        applyAccent();
        renderThemeSwatches();
        if (state.episode === "custom") pushStreamConfig(false);
      });
      wrap.appendChild(btn);
    });
  }

  function renderRampOptions() {
    const select = $("ramp-select");
    if (!select) return;
    select.innerHTML = "";
    state.ramps.forEach((r) => {
      const opt = document.createElement("option");
      opt.value = r.id;
      opt.textContent = `${r.name}  (${r.chars})`;
      select.appendChild(opt);
    });
    select.value = state.ramp;
  }

  function showLiveStream() {
    state.showingMp4 = false;
    $("mp4-player").classList.add("hidden");
    $("mp4-player").pause();
    streamImg.classList.remove("hidden");
    $("btn-toggle-source").textContent = "Show MP4";
  }

  function showMp4(url) {
    state.showingMp4 = true;
    const player = $("mp4-player");
    player.src = url;
    player.loop = !state.giftMode;
    player.controls = !state.giftMode;
    player.classList.remove("hidden");
    streamImg.classList.add("hidden");
    $("stream-loading").classList.add("hidden");
    player.play().catch(() => {});
    $("btn-toggle-source").classList.remove("hidden");
    $("btn-toggle-source").textContent = "Live OpenGL";
  }

  /* ---- Live OpenGL Stream Sync ---- */
  function startStream() {
    if (!state.engineAvailable) return;
    $("stream-loading").classList.remove("hidden");
    $("stream-loading-text").textContent = "Starting real-time OpenGL renderer…";
    streamImg.src = `/api/stream?ts=${Date.now()}`;
    streamImg.onload = () => {
      $("stream-loading").classList.add("hidden");
    };
  }

  async function pushStreamConfig(immediate = false) {
    if (!state.engineAvailable) return;
    const send = async () => {
      $("stream-loading").classList.remove("hidden");
      $("stream-loading-text").textContent = `Building ${currentEpisodeMeta().title} in OpenGL…`;
      try {
        await fetch("/api/stream/config", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            episode: state.episode,
            theme: state.theme,
            ramp: state.customRamp.trim() || state.ramp,
            density: state.density,
            speed: state.speed,
            build_mode: state.build_mode,
            depth: state.depth,
            motion: state.motion,
            glow: state.glow,
            message: state.message.trim(),
            image_id: state.imageId,
            loop: !state.giftMode,
          }),
        });
      } catch (err) {
        $("stream-loading-text").textContent = `Error: ${err.message}`;
      }
    };
    clearTimeout(state.configTimer);
    if (immediate) {
      await send();
    } else {
      state.configTimer = setTimeout(send, 240);
    }
  }

  function scheduleCameraPush() {
    state.camDirty = true;
    if (state.camTimer) return;
    state.camTimer = setInterval(async () => {
      if (!state.camDirty) {
        clearInterval(state.camTimer);
        state.camTimer = null;
        return;
      }
      state.camDirty = false;
      try {
        await fetch("/api/camera", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(state.camera),
        });
      } catch (_) {}
    }, 55);
  }

  function resetCamera() {
    state.camera = { yaw: 0, pitch: 0, pan_x: 0, pan_y: 0, zoom: 1.0 };
    fetch("/api/camera", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ reset: true }),
    }).catch(() => {});
  }

  function nudgeDirection(dx, dy) {
    if (state.cameraMode === "pan") {
      state.camera.pan_x = Math.max(-3.0, Math.min(3.0, state.camera.pan_x + dx * 0.18));
      state.camera.pan_y = Math.max(-3.0, Math.min(3.0, state.camera.pan_y + dy * 0.18));
    } else {
      state.camera.yaw += dx * 0.22;
      state.camera.pitch = Math.max(-1.35, Math.min(1.35, state.camera.pitch + dy * 0.18));
    }
    scheduleCameraPush();
  }

  function nudgeZoom(factor) {
    state.camera.zoom = Math.max(0.35, Math.min(3.0, state.camera.zoom * factor));
    scheduleCameraPush();
  }

  function setCameraMode(mode) {
    state.cameraMode = mode;
    $("cam-mode-orbit").classList.toggle("active", mode === "orbit");
    $("cam-mode-pan").classList.toggle("active", mode === "pan");
  }

  function startStatusPoll() {
    if (state.statusTimer) clearInterval(state.statusTimer);
    state.statusTimer = setInterval(async () => {
      if (state.showingMp4) return;
      try {
        const res = await fetch("/api/stream/status");
        if (!res.ok) return;
        const st = await res.json();
        if (st.error) {
          $("stream-loading").classList.remove("hidden");
          $("stream-loading-text").textContent = `OpenGL error: ${st.error}`;
          return;
        }
        if (st.frame_seq > 0) {
          $("stream-loading").classList.add("hidden");
        }
        const dur = st.duration || state.duration || 15;
        const t = st.t || 0;
        $("progress-fill").style.width = `${(t / Math.max(dur, 0.1)) * 100}%`;
        $("time-readout").textContent = `${t.toFixed(1).padStart(4, "0")}s / ${dur.toFixed(1)}s`;
      } catch (_) {}
    }, 250);
  }

  /* ---- Image Upload -> Live OpenGL Custom Sculpture ---- */
  async function handleFileUpload(file) {
    if (!file) return;
    const localUrl = URL.createObjectURL(file);
    $("dropzone-empty").classList.add("hidden");
    $("dropzone-preview").classList.remove("hidden");
    $("upload-thumb").src = localUrl;
    $("upload-name").textContent = file.name;
    $("upload-status").textContent = "Uploading to OpenGL engine…";

    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch("/api/upload", { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      state.imageId = data.image_id;
      $("upload-status").textContent = "Rendering live in 3D ASCII OpenGL";
      state.episode = "custom";
      renderEpisodeGrid();
      updateHud();
      showLiveStream();
      await pushStreamConfig(true);
    } catch (err) {
      $("upload-status").textContent = `Upload failed: ${err.message}`;
    }
  }

  /* ---- Shareable Links (preserves camera angle & custom image) ---- */
  async function generateShareLink() {
    $("share-feedback").textContent = "Generating link…";
    let url = `${location.origin}/?ep=${encodeURIComponent(state.episode)}&theme=${encodeURIComponent(state.theme)}&view=gift`;
    try {
      const res = await fetch("/api/shares", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          episode: state.episode,
          theme: state.theme,
          ramp: state.customRamp.trim() || state.ramp,
          density: state.density,
          speed: state.speed,
          build_mode: state.build_mode,
          depth: state.depth,
          motion: state.motion,
          glow: state.glow,
          message: state.message.trim(),
          sender: state.sender.trim(),
          image_id: state.imageId,
          ...state.camera,
        }),
      });
      if (res.ok) {
        const data = await res.json();
        url = `${location.origin}${data.path}`;
      }
    } catch (_) {}
    $("share-url").value = url;
    $("share-result").classList.remove("hidden");
    try {
      await navigator.clipboard.writeText(url);
      $("share-feedback").textContent = "Link copied to clipboard!";
    } catch (_) {
      $("share-feedback").textContent = "Shareable link ready — click Copy.";
    }
  }

  /* ---- Runtime Full HD MP4 Render ---- */
  async function startMp4Render() {
    const btn = $("btn-render-mp4");
    const box = $("render-progress");
    const bar = $("render-bar");
    const statusText = $("render-status-text");
    const download = $("render-download");

    btn.disabled = true;
    box.classList.remove("hidden");
    download.classList.add("hidden");
    bar.style.width = "0%";
    statusText.textContent = "Submitting runtime MP4 render…";

    try {
      const res = await fetch("/api/render", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          episode: state.episode,
          theme: state.theme,
          ramp: state.customRamp.trim() || state.ramp,
          density: state.density,
          speed: state.speed,
          build_mode: state.build_mode,
          depth: state.depth,
          motion: state.motion,
          glow: state.glow,
          message: state.message.trim(),
          image_id: state.imageId,
          ...state.camera,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Could not start render");

      if (state.pollTimer) clearInterval(state.pollTimer);
      state.pollTimer = setInterval(async () => {
        try {
          const jr = await fetch(`/api/jobs/${data.job_id}`);
          const job = await jr.json();
          statusText.textContent = job.message || job.status;
          bar.style.width = `${job.progress || 0}%`;
          if (job.status === "done") {
            clearInterval(state.pollTimer);
            btn.disabled = false;
            download.href = job.video_url;
            download.download = job.filename;
            download.classList.remove("hidden");
            showMp4(job.video_url);
          } else if (job.status === "error") {
            clearInterval(state.pollTimer);
            btn.disabled = false;
          }
        } catch (err) {
          clearInterval(state.pollTimer);
          btn.disabled = false;
          statusText.textContent = `Polling error: ${err.message}`;
        }
      }, 1000);
    } catch (err) {
      btn.disabled = false;
      statusText.textContent = err.message;
    }
  }

  function applyConfig(cfg, enterGiftMode) {
    if (!cfg) return;
    if (cfg.episode) state.episode = cfg.episode;
    if (cfg.theme) state.theme = cfg.theme;
    if (cfg.ramp) {
      const known = state.ramps.some((r) => r.id === cfg.ramp);
      if (known) {
        state.ramp = cfg.ramp;
        state.customRamp = "";
      } else {
        state.customRamp = cfg.ramp;
      }
    }
    if (cfg.speed) state.speed = Math.max(0.25, Math.min(2.5, Number(cfg.speed)));
    if (cfg.density) state.density = Math.max(0.6, Math.min(1.6, Number(cfg.density)));
    if (cfg.build_mode) state.build_mode = cfg.build_mode === "formed" ? "formed" : "scratch";
    if (cfg.depth !== undefined && cfg.depth !== null) state.depth = Math.max(0.08, Math.min(0.85, Number(cfg.depth)));
    if (cfg.motion !== undefined && cfg.motion !== null) state.motion = Math.max(0.0, Math.min(0.45, Number(cfg.motion)));
    if (cfg.glow !== undefined && cfg.glow !== null) state.glow = Math.max(0.05, Math.min(0.55, Number(cfg.glow)));
    if (cfg.message) state.message = cfg.message;
    if (cfg.sender) state.sender = cfg.sender;
    if (cfg.image_id) {
      state.imageId = cfg.image_id;
      $("dropzone-empty").classList.add("hidden");
      $("dropzone-preview").classList.remove("hidden");
      $("upload-thumb").src = `/api/uploads/${cfg.image_id}`;
      $("upload-name").textContent = "Shared photo";
      $("upload-status").textContent = "Loaded in OpenGL engine";
    }
    ["yaw", "pitch", "pan_x", "pan_y", "zoom"].forEach((k) => {
      if (cfg[k] !== undefined && cfg[k] !== null) state.camera[k] = Number(cfg[k]);
    });
    if (enterGiftMode) setGiftMode(true);
  }

  function setGiftMode(enabled) {
    state.giftMode = enabled;
    document.body.classList.toggle("gift-mode", enabled);
    $("gift-exit-bar").classList.toggle("hidden", true);
    const player = $("mp4-player");
    player.loop = !enabled;
    player.controls = !enabled;
  }

  function bindEvents() {
    $("btn-play").addEventListener("click", () => {
      state.playing = !state.playing;
      $("btn-play").textContent = state.playing ? "Pause" : "Play";
      fetch("/api/playback", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ playing: state.playing }),
      }).catch(() => {});
    });
    $("btn-restart").addEventListener("click", () => {
      if (state.showingMp4) {
        $("mp4-player").currentTime = 0;
      } else {
        fetch("/api/playback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ restart: true }),
        }).catch(() => {});
      }
    });
    $("btn-toggle-source").addEventListener("click", () => {
      if (state.showingMp4) showLiveStream();
      else if ($("mp4-player").src) showMp4($("mp4-player").src);
    });

    // Camera controls (orbit / pan / zoom / reset)
    $("cam-mode-orbit").addEventListener("click", () => setCameraMode("orbit"));
    $("cam-mode-pan").addEventListener("click", () => setCameraMode("pan"));
    $("cam-up").addEventListener("click", () => nudgeDirection(0, 1));
    $("cam-down").addEventListener("click", () => nudgeDirection(0, -1));
    $("cam-left").addEventListener("click", () => nudgeDirection(-1, 0));
    $("cam-right").addEventListener("click", () => nudgeDirection(1, 0));
    $("cam-zoom-in").addEventListener("click", () => nudgeZoom(0.86));
    $("cam-zoom-out").addEventListener("click", () => nudgeZoom(1.16));
    $("cam-reset").addEventListener("click", resetCamera);

    // Drag to orbit/pan directly on the live OpenGL stream
    streamImg.addEventListener("pointerdown", (e) => {
      state.dragging = true;
      state.lastX = e.clientX;
      state.lastY = e.clientY;
    });
    window.addEventListener("pointermove", (e) => {
      if (!state.dragging) return;
      const dx = e.clientX - state.lastX;
      const dy = e.clientY - state.lastY;
      state.lastX = e.clientX;
      state.lastY = e.clientY;
      const pan = e.shiftKey || state.cameraMode === "pan";
      if (pan) {
        state.camera.pan_x = Math.max(-3.0, Math.min(3.0, state.camera.pan_x - dx * 0.006));
        state.camera.pan_y = Math.max(-3.0, Math.min(3.0, state.camera.pan_y + dy * 0.006));
      } else {
        state.camera.yaw -= dx * 0.008;
        state.camera.pitch = Math.max(-1.35, Math.min(1.35, state.camera.pitch + dy * 0.008));
      }
      scheduleCameraPush();
    });
    window.addEventListener("pointerup", () => {
      state.dragging = false;
    });
    streamImg.addEventListener("wheel", (e) => {
      e.preventDefault();
      nudgeZoom(e.deltaY > 0 ? 1.09 : 0.92);
    }, { passive: false });

    // Keyboard navigation in all directions
    window.addEventListener("keydown", (e) => {
      if (["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
      if (e.code === "Space") {
        e.preventDefault();
        $("btn-play").click();
      } else if (e.key === "ArrowUp" || e.key === "w" || e.key === "W") {
        e.preventDefault();
        nudgeDirection(0, 1);
      } else if (e.key === "ArrowDown" || e.key === "s" || e.key === "S") {
        e.preventDefault();
        nudgeDirection(0, -1);
      } else if (e.key === "ArrowLeft" || e.key === "a" || e.key === "A") {
        e.preventDefault();
        nudgeDirection(-1, 0);
      } else if (e.key === "ArrowRight" || e.key === "d" || e.key === "D") {
        e.preventDefault();
        nudgeDirection(1, 0);
      } else if (e.key === "e" || e.key === "E") {
        nudgeZoom(0.86);
      } else if (e.key === "q" || e.key === "Q") {
        nudgeZoom(1.16);
      } else if (e.key === "r" || e.key === "R") {
        resetCamera();
      }
    });

    // Customize Look controls were removed — guard handlers safely
    if ($("msg-input")) {
      $("msg-input").addEventListener("input", (e) => {
        state.message = e.target.value;
        updateHud();
      });
    }
    if ($("sender-input")) {
      $("sender-input").addEventListener("input", (e) => {
        state.sender = e.target.value;
        updateHud();
      });
    }
    $("btn-create-share").addEventListener("click", generateShareLink);
    $("btn-quick-share").addEventListener("click", () => {
      generateShareLink();
      $("btn-create-share").scrollIntoView({ behavior: "smooth", block: "center" });
    });
    $("btn-copy-share").addEventListener("click", async () => {
      const url = $("share-url").value;
      if (!url) return;
      try {
        await navigator.clipboard.writeText(url);
        $("share-feedback").textContent = "Copied!";
      } catch (_) {
        $("share-url").select();
      }
    });
    $("btn-gift-view").addEventListener("click", () => {
      setGiftMode(true);
      pushStreamConfig(true);
    });
    $("btn-exit-gift").addEventListener("click", () => setGiftMode(false));
    $("btn-render-mp4").addEventListener("click", startMp4Render);

    // Custom image upload
    const input = $("image-input");
    const dz = $("dropzone");
    input.addEventListener("change", (e) => handleFileUpload(e.target.files[0]));
    ["dragenter", "dragover"].forEach((ev) => {
      dz.addEventListener(ev, (e) => {
        e.preventDefault();
        dz.classList.add("dragover");
      });
    });
    ["dragleave", "drop"].forEach((ev) => {
      dz.addEventListener(ev, (e) => {
        e.preventDefault();
        dz.classList.remove("dragover");
      });
    });
    dz.addEventListener("drop", (e) => {
      const file = e.dataTransfer && e.dataTransfer.files[0];
      if (file) handleFileUpload(file);
    });
  }

  async function init() {
    bindEvents();
    const [epRes, thRes, raRes, hlRes] = await Promise.all([
      fetch("/api/episodes").then((r) => r.json()),
      fetch("/api/themes").then((r) => r.json()),
      fetch("/api/ramps").then((r) => r.json()),
      fetch("/api/health").then((r) => r.json()),
    ]);
    state.episodes = epRes.episodes || [];
    state.themes = thRes.themes || [];
    state.ramps = raRes.ramps || [];
    state.engineAvailable = Boolean(hlRes.engine && hlRes.engine.available);

    const pill = $("engine-pill");
    if (state.engineAvailable) {
      pill.textContent = "OpenGL Live Ready";
      pill.className = "pill pill-ok";
    } else {
      pill.textContent = "OpenGL Unavailable";
      pill.className = "pill pill-warn";
      const reason = (hlRes.engine && hlRes.engine.reason) || "OpenGL engine unavailable.";
      $("stream-loading-text").textContent = reason;
      $("render-note").textContent = reason;
    }

    const match = location.pathname.match(/^\/share\/([a-zA-Z0-9_-]+)$/);
    if (match) {
      try {
        const sr = await fetch(`/api/shares/${match[1]}`);
        if (sr.ok) {
          const sdata = await sr.json();
          applyConfig(sdata.config, true);
        }
      } catch (_) {}
    } else {
      const qs = new URLSearchParams(location.search);
      if (qs.has("ep") || qs.has("theme") || qs.has("msg")) {
        applyConfig({
          episode: qs.get("ep"),
          theme: qs.get("theme"),
          ramp: qs.get("ramp"),
          speed: qs.get("speed"),
          density: qs.get("density"),
          message: qs.get("msg"),
          sender: qs.get("from"),
          image_id: qs.get("img"),
        }, qs.get("view") === "gift");
      }
    }

    if ($("msg-input")) $("msg-input").value = state.message;
    if ($("sender-input")) $("sender-input").value = state.sender;

    renderRampOptions();
    renderEpisodeGrid();
    renderThemeSwatches();
    applyAccent();
    updateHud();

    if (state.engineAvailable) {
      await pushStreamConfig(true);
      await fetch("/api/camera", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(state.camera),
      }).catch(() => {});
      startStream();
      startStatusPoll();
    }
  }

  init().catch((err) => {
    console.error("FORM//FLUX init error:", err);
  });
})();

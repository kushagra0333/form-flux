FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8000 \
    LIBGL_ALWAYS_SOFTWARE=1 \
    MESA_GL_VERSION_OVERRIDE=4.1 \
    MESA_GLSL_VERSION_OVERRIDE=410

# System libraries for headless OpenGL 4.1 software rendering (Mesa/EGL)
# and Pillow/FFmpeg runtime support on Render (no GPU / no X display).
RUN apt-get -o Acquire::Retries=5 update \
    && apt-get -o Acquire::Retries=5 install -y --no-install-recommends \
    libegl1 \
    libgl1 \
    libgl1-mesa-dri \
    libgles2 \
    libglib2.0-0 \
    libgomp1 \
    libx11-6 \
    libxext6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY engine ./engine
COPY episodes ./episodes
COPY fonts ./fonts
COPY web ./web
COPY render.py preview.jpg ./

RUN mkdir -p /app/out/uploads

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn web.server:app --host 0.0.0.0 --port ${PORT:-8000}"]

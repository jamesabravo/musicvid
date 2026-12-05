# Base container with Python, FFmpeg, and headless Blender
FROM python:3.11-slim

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# Install FFmpeg, C compiler (for native ntsc_vhs DSP utility), fonts, Blender, and runtime libs
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    blender \
    gcc \
    libc6-dev \
    libgomp1 \
    fonts-noto-mono \
    fonts-dejavu-core \
    libgl1 \
    libx11-6 \
    libxi6 \
    libxrender1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy project source and pre-compile native ntsc_vhs C utility
COPY . .
RUN mkdir -p /app/bin && gcc -std=c11 -O3 -ffast-math -fopenmp /app/src/native/ntsc_vhs.c -lm -o /app/bin/ntsc_vhs

# Set up volume for audio/midi inputs and video outputs
VOLUME ["/data"]

ENTRYPOINT ["python", "/app/musicvid"]
CMD ["--help"]


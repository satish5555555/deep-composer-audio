# Composer — Production Scaffold (Docker-ready)

This repository provides a production-oriented scaffold for an AI Composer + Enhancer pipeline that **uses only permissive / algorithmic components by default**, with optional ML hooks for future integration. This package includes a Dockerfile that installs system dependencies (including FluidSynth) and prepares the environment.

**Download**: This zip contains everything except any third-party SoundFonts or ML weights (you must supply those).

---
## What is included (high level)
- `server/model_service.py` — MultiScaleUNet enhancer (audio mastering/cleaning).
- `server/generator.py` — Deterministic algorithmic MIDI composer and renderer using FluidSynth (no ML weights required).
- `server/spatialize.py` — Ambisonic upmixer to convert stereo → N-channel outputs.
- `server/ml_models.py` — Hook for future ML model integration (no weights included).
- `server/app.py` — FastAPI-based web UI and API endpoints (upload, delete, train, improve, generate).
- `Dockerfile.prod` — Production-ready Dockerfile that installs FluidSynth and Python deps.
- `docker-compose.prod.yml` — Compose file for running the container with mounted volumes.
- `requirements.txt` — Python packages required for the app.
- `README.md` — This detailed document (you are reading it).
- `server/checkpoints/` — directory for model checkpoints (not included pre-trained).
- `server/uploads/` — directory for uploaded audio files.
- `server/uploads/outputs/` — where generated/improved files appear.

---
## Quickstart — Local (without Docker)
1. Unzip the archive and `cd composer`.
2. Create a Python venv and activate it:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
3. Install FluidSynth (system package):
   - Debian/Ubuntu: `sudo apt-get install fluidsynth`
   - macOS (Homebrew): `brew install fluid-synth`
4. Optional: place a high-quality commercial SoundFont (`.sf2`) somewhere accessible (see `SoundFont` section below).
5. Start the app:
   ```bash
   uvicorn server.app:app --host 0.0.0.0 --port 8000
   ```
6. Open `http://localhost:8000` in your browser.

---
## Running with Docker (recommended for production deployment)
### Build the image:
```bash
docker build -t composer:prod -f Dockerfile.prod .
```
or using docker-compose:
```bash
docker compose -f docker-compose.prod.yml up --build -d
```
The app will be available on port `8000` on the host.

### Volumes
- `./server/uploads` maps to `/home/composer/app/server/uploads` in the container (persist uploads and outputs).
- `./server/checkpoints` maps to `/home/composer/app/server/checkpoints` (store model checkpoints).

---
## Using the Generator
### Option A — High-quality rendering (recommended)
1. Install FluidSynth on the host or ensure it is available in the container (Dockerfile.prod installs it).
2. Provide a SoundFont `.sf2` file. For commercial use, ensure your SoundFont license permits commercial usage (some are free, some are restricted).
3. In the UI → Generate, enter a prompt and provide the path to the SoundFont (path inside container or host path mapped into container). Example: `/home/composer/app/server/sf2/MyCommercialFont.sf2`.
4. Click Generate. The generator will output `server/uploads/outputs/generated_<name>.wav`

### Option B — Deterministic fallback (no SoundFont)
If no SoundFont or FluidSynth is available, the generator creates a deterministic high-quality sine-pad render so you'll always get real audio output (but not sampled instruments).

---
## Spatialization / Multichannel (3D → 32D)
- The `spatialize` endpoint accepts a stereo WAV and decodes it into N channels using a FOA (first-order Ambisonics) approach and naive decoder. This is an algorithmic upmix and produces deterministic multichannel WAVs (e.g., 8-channel, 16-channel, 32-channel).
- For genuine native multichannel generative outputs you must train or obtain multichannel ML model weights (not included). The repo contains hooks to add model-based multichannel generation later.

---
## Enhancer (Mastering)
- The `improve` endpoint runs your `MultiScaleUNet` to perform mastering-like improvements. To use it at production level, train the model on high-quality paired data (raw vs mastered) and place checkpoints in `server/checkpoints/`.

---
## ML Integration (optional & advanced)
- `server/ml_models.py` intentionally **does not** auto-download any pretrained weights to avoid licensing conflicts. If you have permissive (Apache/MIT/BSD) model weights, place them under `server/ml_weights/<model_name>/` and implement a loader in `server/ml_models.py` that returns `generate_with_model(...)` function implemented to call the model.
- For commercial use, only use model weights that have licenses permitting commercial use.

---
## How this repository was created (step-by-step)
1. Base enhancer model (MultiScaleUNet) was taken from the user's `model_service.py` and validated for parameter counts and inference behavior.
2. An algorithmic MIDI composer module (`server/generator.py`) was written to produce deterministic MIDI sequences from text seeds using `pretty_midi` library.
3. FluidSynth CLI is used as the rendering backend; it was chosen because it is a stable, widely-available tool for rendering MIDI with SoundFonts.
4. A spatializer (`server/spatialize.py`) was added to algorithmically convert stereo to an Ambisonic-like FOA representation and decode to N channels (up to 32).
5. The FastAPI UI (`server/app.py` + templates) integrates upload/generate/improve workflows and lists outputs. Background threads are used for long-running jobs.
6. A production Dockerfile (`Dockerfile.prod`) installs system dependencies and configures the Python environment. `docker-compose.prod.yml` is provided for easy deployment.
7. Extensive README and licensing notes were added to make legal/commercial constraints explicit.

---
## Production checklist & recommendations
- Provide a commercially-licensed SoundFont or commercial sampler for high-quality instrument rendering.
- For Dolby Atmos/Certification: engage Dolby-authorized tools/workflow to produce deliverables; algorithmic upmix is not a certified substitute.
- For ML-based generation at scale: obtain permissively-licensed model weights or train your own models using large multi-channel datasets; expect substantial compute (multi-GPU).
- Add monitoring, logging, and a job queue (Redis + Celery or RQ) for robust job management in production.
- Secure endpoints (authentication, HTTPS, rate-limiting) before exposing to the public internet.
- Add backups for uploads and checkpoints, and configure storage lifecycle policies.
- Add CI tests and container scanning for security.

---
## Troubleshooting
- If FluidSynth fails: ensure `fluidsynth` is on `PATH` and SoundFont path is valid.
- If WAVs are silent: check output in `server/uploads/outputs/` and view logs printed to container/service stdout.
- If you need GPU ML acceleration later, switch to a GPU-enabled base image and install CUDA + PyTorch with matching CUDA versions.

---
## License & Notices
- All Python code in this repository is original or uses permissive dependencies; check each dependency's license in `requirements.txt` for details.
- SoundFonts and ML model weights must be verified by you for commercial licensing compliance.

---
If you want, I will now produce a final zip that includes this Docker setup and the full repo (it will be created below). After that, I can also produce a sample `docker run` and `docker-compose` deployment script and provide a checklist for deploying to a cloud VM (Ubuntu 22.04) with GPU support.


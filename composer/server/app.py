# app.py - FastAPI server providing a simple UI to upload/list/delete files and trigger train/generate/improve actions.
import os
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import shutil, subprocess, threading

BASE = Path(__file__).parent
UPLOADS = BASE / "uploads"
OUTPUTS = UPLOADS / "outputs"
CHECKPOINTS = BASE / "checkpoints"
UPLOADS.mkdir(parents=True, exist_ok=True)
OUTPUTS.mkdir(parents=True, exist_ok=True)
CHECKPOINTS.mkdir(parents=True, exist_ok=True)

app = FastAPI()
templates = Jinja2Templates(directory=str(BASE / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE / "static")) , name="static")

# simple background runner to not block responses
def run_in_thread(fn, *a, **kw):
    t = threading.Thread(target=fn, args=a, kwargs=kw, daemon=True)
    t.start()
    return t

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    files = sorted([f.name for f in UPLOADS.iterdir() if f.is_file()])
    outputs = sorted([f.name for f in OUTPUTS.iterdir() if f.is_file()])
    checkpoints = sorted([f.name for f in CHECKPOINTS.iterdir() if f.is_file()])
    return templates.TemplateResponse("index.html", {"request": request, "files": files, "outputs": outputs, "checkpoints": checkpoints})

@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    dest = UPLOADS / file.filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    return RedirectResponse("/", status_code=303)

@app.post("/delete")
def delete(filename: str = Form(...)):
    p = UPLOADS / filename
    if p.exists():
        p.unlink()
    return RedirectResponse("/", status_code=303)

@app.post("/delete_output")
def delete_output(filename: str = Form(...)):
    p = OUTPUTS / filename
    if p.exists():
        p.unlink()
    return RedirectResponse("/", status_code=303)

@app.post("/train")
def train_action(epochs: int = Form(...)):
    # Launch training in background using model_service.train_model
    def _train():
        from model_service import train_model
        try:
            train_model(data_dir=str(UPLOADS), epochs=epochs, batch_size=2, target_sr=48000, ckpt_dir=str(CHECKPOINTS))
        except Exception as e:
            print("Train error:", e)
    run_in_thread(_train)
    return RedirectResponse("/", status_code=303)

@app.post("/improve")
def improve_action(filename: str = Form(...)):
    # Improve file and save to outputs
    def _improve():
        from model_service import improve_music_or_audio
        inp = UPLOADS / filename
        out = OUTPUTS / f"improved_{filename}"
        try:
            improve_music_or_audio(str(inp), str(out))
        except Exception as e:
            print("Improve error:", e)
    run_in_thread(_improve)
    return RedirectResponse("/", status_code=303)

@app.post("/generate")
def generate_action(prompt: str = Form(...), duration: int = Form(30), model: str = Form('algorithmic'), soundfont: str = Form('')):
    # Real generation pipeline using algorithmic generator or optional ML hooks
    outfile = OUTPUTS / f"generated_{prompt[:20].replace(' ','_')}.wav"
    try:
        if model == 'algorithmic':
            from generator import generate
            generate(seed=prompt, duration=duration, out_wav=str(outfile), soundfont=(soundfont or None))
        else:
            # If ML model is configured in server/ml_models.py, call it (user must supply weights)
            from ml_models import generate_with_model
            generate_with_model(model_name=model, prompt=prompt, duration=duration, out_path=str(outfile), soundfont=(soundfont or None))
    except Exception as e:
        print('Generate error:', e)
    return RedirectResponse('/', status_code=303)

@app.get("/download/{fname}")
def download(fname: str):
    p = OUTPUTS / fname
    if p.exists():
        return FileResponse(str(p), media_type="application/octet-stream", filename=fname)
    p = UPLOADS / fname
    if p.exists():
        return FileResponse(str(p), media_type="application/octet-stream", filename=fname)
    return RedirectResponse("/", status_code=303)

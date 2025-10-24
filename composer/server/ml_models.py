# ml_models.py
"""
Optional ML model integration hooks.
This module intentionally does NOT download any pretrained weights automatically to avoid license violations.
If you have permissively-licensed model weights (Apache/MIT), place them under server/ml_weights/<model_name> and implement a loader here.
"""
from pathlib import Path
def generate_with_model(model_name: str, prompt: str, duration: int, out_path: str, soundfont: str = None):
    raise NotImplementedError("ML model generation is not configured. Please provide permissively-licensed model weights and implement loader in server/ml_models.py")

# src/services/yolo_service.py
from ultralytics import YOLO
import torch
import numpy as np
import cv2
from pathlib import Path

_MODEL_CACHE = {}


def _get_absolute_model_path(model_path: str) -> str:
    """Chuyển đường dẫn tương đối thành tuyệt đối"""
    if Path(model_path).is_absolute():
        return model_path

    # Base directory của project
    base_dir = Path(__file__).parent.parent.parent
    absolute_path = base_dir / model_path

    if not absolute_path.exists():
        raise FileNotFoundError(f"Model file not found: {absolute_path}")

    return str(absolute_path)


def _to_rgb(img_array: np.ndarray) -> np.ndarray:
    if img_array.ndim == 3 and img_array.shape[2] == 3:
        if np.allclose(img_array[0, 0, 0], img_array[0, 0, 2]):
            return cv2.cvtColor(img_array, cv2.COLOR_BGR2RGB)
        return img_array
    return img_array


def load_model(model_path: str):
    absolute_path = _get_absolute_model_path(model_path)

    if absolute_path not in _MODEL_CACHE:
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        _MODEL_CACHE[absolute_path] = YOLO(absolute_path).to(device)
    return _MODEL_CACHE[absolute_path]


def predict(model, img_array: np.ndarray):
    img_rgb = _to_rgb(img_array)
    results = model.predict(
        source=img_rgb,
        conf=0.4,
        iou=0.45,
        imgsz=640,
        verbose=False,
        device=model.device
    )
    return results[0]

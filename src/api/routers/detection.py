# api/routers/detection.py
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, Header
from typing import Tuple, Optional
from uuid import UUID, uuid4
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from io import BytesIO
import os
from pathlib import Path
from sqlalchemy.orm import Session
import colorsys
import random
import uuid
from jose import JWTError, jwt

from ...models.account import Account
from ...core.config import settings
from ...core.database import get_db
from ...models.model_registry import ModelRegistry
from ...models.species import Species
from ...models.history import History
from ...models.image_storage import ImageStorage
from ...services.yolo_service import load_model, predict
from ...schemas.species import SpeciesResponse
from ...core.security import get_current_user

router = APIRouter()

# --- Font ---
FONT_PATH = Path(__file__).parent.parent.parent / "utils" / \
    "fonts" / "Roboto-Italic-VariableFont_wdth,wght.ttf"
os.makedirs(FONT_PATH.parent, exist_ok=True)
if not FONT_PATH.exists():
    raise RuntimeError(f"Font not found: {FONT_PATH}")
FONT = ImageFont.truetype(str(FONT_PATH), 22)


# --- Màu cố định theo class_id ---
def get_class_color(class_id: int) -> Tuple[int, int, int]:
    random.seed(class_id)
    h = random.uniform(0, 1)
    s = random.uniform(0.6, 1.0)
    v = random.uniform(0.7, 1.0)
    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return (int(r * 255), int(g * 255), int(b * 255))


def get_text_bg_color(box_color: Tuple[int, int, int]) -> Tuple[int, int, int]:
    r, g, b = box_color
    brightness = (r * 299 + g * 587 + b * 114) / 1000
    return (255, 255, 255) if brightness < 128 else (0, 0, 0)


def draw_detection(
    draw: ImageDraw.Draw,
    x1, y1, x2, y2,
    text: str,
    box_color: Tuple[int, int, int],
):
    draw.rectangle([(x1, y1), (x2, y2)], outline=box_color, width=3)
    bbox = draw.textbbox((x1, y1 - 32), text, font=FONT)
    bg_color = get_text_bg_color(box_color)
    padding = 4
    bg_rect = [
        (bbox[0] - padding, bbox[1] - padding),
        (bbox[2] + padding, bbox[3] + padding)
    ]
    draw.rectangle(bg_rect, fill=bg_color)
    draw.text((bbox[0], bbox[1]), text, font=FONT, fill=box_color)


# api/routers/detection.py
# api/routers/detection.py - SỬA HÀM detect_image
@router.post("/detect")
async def detect_image(
    file: UploadFile = File(...),
    # current_user là đối tượng Account
    current_user: Account = Depends(get_current_user)
):
    db: Session = next(get_db())
    base_dir = Path(__file__).resolve().parent.parent.parent
    images_dir = base_dir / "public" / "images"
    detection_dir = base_dir / "public" / "image-detection"

    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(detection_dir, exist_ok=True)

    # --- Tên file ---
    unique_code = uuid4().hex[:8]
    ext = Path(file.filename).suffix or ".jpg"
    stem = Path(file.filename).stem
    original_name = f"{stem}_{unique_code}{ext}"
    annotated_name = f"{stem}_{unique_code}_annotated.jpg"

    # --- Đọc ảnh ---
    content = await file.read()
    original_img = Image.open(BytesIO(content)).convert("RGB")
    img_array = np.array(original_img)

    # --- Lưu ảnh gốc ---
    original_path = images_dir / original_name
    original_img.save(original_path)

    # --- Load model & predict ---
    active_model = db.query(ModelRegistry).filter(
        ModelRegistry.is_active == True).first()
    if not active_model:
        raise HTTPException(404, "No active model")

    model = load_model(active_model.file_path)
    results = predict(model, img_array)
    if not results.boxes:
        raise HTTPException(400, "No detection")

    # --- Vẽ lên ảnh ---
    annotated = original_img.copy()
    draw = ImageDraw.Draw(annotated)
    detections = []

    for box in results.boxes:
        cls_id = int(box.cls[0].item())
        conf = float(box.conf[0].item())
        if conf < 0.25:
            continue

        species = db.query(Species).filter(
            Species.model_id == active_model.id,
            Species.class_id == cls_id
        ).first()
        if not species:
            continue

        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        text = f"{species.name_vi} ({conf:.2f})"
        color = get_class_color(cls_id)
        draw_detection(draw, x1, y1, x2, y2, text, box_color=color)

        detections.append({
            "species": species,
            "confidence": conf,
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
        })

    if not detections:
        raise HTTPException(400, "No valid detection")

    # --- LƯU ẢNH ĐÃ VẼ ---
    annotated_path = detection_dir / annotated_name
    annotated.save(annotated_path)

    # --- LƯU VÀO DB: CHỈ ĐƯỜNG DẪN TƯƠNG ĐỐI ---
    # SỬA: Dùng current_user.id thay vì current_user
    image_storage = ImageStorage(
        account_id=current_user.id,  # SỬA: current_user.id
        file_path=str(original_path.relative_to(base_dir)),
        annotated_path=str(annotated_path.relative_to(base_dir)),
        file_size=len(content),
        file_type=file.content_type or "image/jpeg"
    )
    db.add(image_storage)
    db.commit()
    db.refresh(image_storage)

    # --- Lưu lịch sử ---
    # SỬA: Dùng current_user.id thay vì current_user
    for d in detections:
        db.add(History(
            account_id=current_user.id,  # SỬA: current_user.id
            image_id=image_storage.id,
            model_id=active_model.id,
            result_species=d["species"].name_en,
            confidence=d["confidence"],
            bounding_boxes=d["bbox"]
        ))
    db.commit()

    # --- Trả về ---
    return {
        "id": image_storage.id,  # THÊM: Trả về image_id để dùng cho feedback
        "annotated_image_url": f"/public/image-detection/{annotated_name}",
        "detections": [
            {
                "species_info": SpeciesResponse.from_orm(d["species"]),
                "confidence": d["confidence"],
                "bbox": d["bbox"]
            }
            for d in detections
        ]
    }


@router.post("/detect-preview")
async def detect_preview(
    file: UploadFile = File(...),
    token: Optional[str] = Header(None, alias="Authorization")
):
    user_id = None
    if token and token.startswith("Bearer "):
        try:
            payload = jwt.decode(token.split(
                " ")[1], settings.jwt_secret, algorithms=["HS256"])
            user_id = payload.get("sub")
        except JWTError:
            pass

    db: Session = next(get_db())
    base_dir = Path(__file__).resolve().parent.parent.parent
    detection_dir = base_dir / "public" / "image-detection"
    os.makedirs(detection_dir, exist_ok=True)

    content = await file.read()
    img = Image.open(BytesIO(content)).convert("RGB")
    img_array = np.array(img)

    active_model = db.query(ModelRegistry).filter(
        ModelRegistry.is_active == True).first()
    if not active_model:
        raise HTTPException(404, "No active model")

    model = load_model(active_model.file_path)
    results = predict(model, img_array)
    if not results.boxes:
        raise HTTPException(400, "No detection")

    annotated = img.copy()
    draw = ImageDraw.Draw(annotated)
    detections = []

    for box in results.boxes:
        cls_id = int(box.cls[0].item())
        conf = float(box.conf[0].item())
        if conf < 0.25:
            continue

        species = db.query(Species).filter(
            Species.model_id == active_model.id,
            Species.class_id == cls_id
        ).first()
        if not species:
            continue

        x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
        text = f"{species.name_vi} ({conf:.2f})"
        color = get_class_color(cls_id)
        draw_detection(draw, x1, y1, x2, y2, text, box_color=color)

        detections.append({
            "name_en": species.name_en,
            "name_vi": species.name_vi,
            "description": species.description,
            "harm": species.harm,
            "benefit": species.benefit,
            "prevention": species.prevention,
            "confidence": conf,
            "bbox": {"x1": x1, "y1": y1, "x2": x2, "y2": y2}
        })

    if not detections:
        raise HTTPException(400, "No valid detection")

    preview_name = f"{uuid.uuid4().hex[:8]}_{Path(file.filename).stem}_preview.jpg"
    preview_path = detection_dir / preview_name
    annotated.save(preview_path)

    return {
        "annotated_image_url": f"/public/image-detection/{preview_name}",
        "detections": detections
    }

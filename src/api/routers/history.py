from click import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, func, and_
from typing import List

from ...core.security import get_current_user
from ...models.account import Account

from ...models.feedback import Feedback
from ...core.database import get_db
from ...models.history import History
from ...schemas.history import HistoryResponse
from ...schemas.history_detail import HistoryDetailResponse, DetectionDetail

router = APIRouter(tags=["history"])


# api/routers/history.py - SỬA endpoint get_user_history
@router.get("/", response_model=List[HistoryResponse])
async def get_user_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(12, ge=1, le=100),
    user_id: str = None,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    # Nếu không phải admin và user_id được cung cấp, đảm bảo chỉ truy cập dữ liệu của chính người dùng
    if user_id and current_user.role != "admin":
        if user_id != str(current_user.id):
            raise HTTPException(
                status_code=403, detail="Not authorized to access this user's history")
    # 1. Lấy image_id mới nhất (duy nhất)
    latest_images = (
        db.query(
            History.image_id,
            func.max(History.detected_at).label('latest_detected_at')
        )
        .group_by(History.image_id)
    )
    if user_id:
        latest_images = latest_images.filter(History.account_id == user_id)
    latest_images = latest_images.subquery()

    # 2. Join để lấy 1 bản ghi mới nhất cho mỗi ảnh
    query = (
        db.query(History)
        .options(
            joinedload(History.image),
            joinedload(History.account)  # Thêm joinedload cho account
        )
        .join(
            latest_images,
            and_(
                History.image_id == latest_images.c.image_id,
                History.detected_at == latest_images.c.latest_detected_at
            )
        )
    )

    if user_id:
        query = query.filter(History.account_id == user_id)

    # 3. ĐẾM SỐ ẢNH DUY NHẤT
    total = query.count()

    # 4. PHÂN TRANG
    history = query.order_by(desc(History.detected_at)
                             ).offset(skip).limit(limit).all()

    # 5. TÍNH SỐ LOÀI VÀ SỐ ĐỐI TƯỢNG CHO MỖI ẢNH
    history_with_counts = []
    for h in history:
        # Lấy tất cả detections của ảnh này
        image_detections = db.query(History).filter(
            History.image_id == h.image_id).all()

        # Tính số đối tượng
        object_count = len(image_detections)

        # Tính số loài khác nhau
        unique_species = set(d.result_species for d in image_detections)
        species_count = len(unique_species)

        # Tạo response với thông tin account
        history_data = {
            "id": str(h.id),
            "account_id": str(h.account_id),
            "image_id": str(h.image_id),
            "model_id": str(h.model_id),
            "result_species": h.result_species,
            "confidence": h.confidence,
            "detected_at": h.detected_at,
            "bounding_boxes": h.bounding_boxes,
            "object_count": object_count,
            "species_count": species_count,
            "account": {
                "username": h.account.username if h.account else "Unknown",
                "email": h.account.email if h.account else "No email"
            },
            "image": {
                "id": str(h.image.id),
                "file_path": h.image.file_path,
                "annotated_path": h.image.annotated_path,
                "uploaded_at": h.image.uploaded_at
            } if h.image else None
        }
        history_with_counts.append(history_data)

    return history_with_counts


@router.get("/count")
async def get_history_count(user_id: str = None, db: Session = Depends(get_db)):
    subq = (
        db.query(History.image_id, func.max(History.detected_at))
        .group_by(History.image_id)
    )
    if user_id:
        subq = subq.filter(History.account_id == user_id)
    total = subq.count()
    return {"total": total}


@router.get("/{history_id}", response_model=HistoryResponse)
async def get_history_detail(history_id: str, db: Session = Depends(get_db)):
    history = db.query(History).options(
        joinedload(History.image)
    ).filter(History.id == history_id).first()
    if not history:
        raise HTTPException(404, "History not found")
    return history


@router.delete("/{history_id}")
async def delete_history(history_id: str, db: Session = Depends(get_db)):
    # Tìm bản ghi History
    history = db.query(History).filter(History.id == history_id).first()
    if not history:
        raise HTTPException(404, "History not found")

    # Lấy image_id từ bản ghi History
    image_id = history.image_id

    # Xóa tất cả các bản ghi Feedback liên quan đến các History của image_id
    db.query(Feedback).filter(
        Feedback.history_id.in_(
            db.query(History.id).filter(History.image_id == image_id)
        )
    ).delete(synchronize_session=False)

    # Xóa tất cả các bản ghi History liên quan đến image_id
    db.query(History).filter(History.image_id ==
                             image_id).delete(synchronize_session=False)

    # (Tùy chọn) Xóa bản ghi ImageStorage nếu cần
    # db.query(ImageStorage).filter(ImageStorage.id == image_id).delete(synchronize_session=False)

    db.commit()
    return {"message": "Deleted successfully"}

# THÊM endpoint để lấy số lượng đối tượng


@router.post("/object-counts")
async def get_object_counts(
    image_ids: List[str],
    db: Session = Depends(get_db)
):
    if not image_ids:
        return {}

    counts = (
        db.query(History.image_id, func.count(History.id).label('count'))
        .filter(History.image_id.in_(image_ids))
        .group_by(History.image_id)
        .all()
    )

    return {str(c.image_id): c.count for c in counts}


# api/routers/history.py - THÊM endpoint này
@router.get("/image/{image_id}/detail")
async def get_image_detection_detail(image_id: str, db: Session = Depends(get_db)):
    try:
        UUID(image_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid image_id format. Must be a valid UUID.")

    histories = db.query(History).options(
        joinedload(History.image)
    ).filter(History.image_id == image_id).order_by(History.detected_at).all()

    if not histories:
        raise HTTPException(
            status_code=404, detail="No history found for this image_id")

    image_storage = histories[0].image
    if not image_storage:
        raise HTTPException(
            status_code=404, detail="Image storage not found for this history")

    annotated_path = image_storage.annotated_path.replace(
        "\\", "/") if image_storage.annotated_path else ""
    if annotated_path.startswith("public/"):
        annotated_path = annotated_path[7:]
    annotated_url = f"/public/{annotated_path}" if annotated_path else None

    original_path = image_storage.file_path.replace(
        "\\", "/") if image_storage.file_path else ""
    if original_path.startswith("public/"):
        original_path = original_path[7:]
    original_url = f"/public/{original_path}" if original_path else None

    unique_species = set(
        h.result_species for h in histories if h.result_species)

    detection_details = [
        {
            "species_name": h.result_species,
            "confidence": h.confidence,
            "bounding_box": h.bounding_boxes,
            "detected_at": h.detected_at.isoformat() if h.detected_at else None
        }
        for h in histories
    ]

    return {
        "image_id": str(image_id),
        "annotated_image_url": annotated_url,
        "original_image_url": original_url,
        "total_detections": len(detection_details),
        "unique_species_count": len(unique_species),
        "detections": detection_details,
        "created_at": image_storage.uploaded_at.isoformat() if image_storage.uploaded_at else None
    }

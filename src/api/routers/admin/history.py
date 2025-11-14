# src/api/routers/admin/history.py
from operator import and_
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import UUID, func, desc
from typing import List
import uuid
from datetime import datetime, timedelta
import json

from ....models.feedback import Feedback

from ....core.database import get_db
from ....models.history import History
from ....models.account import Account
from ....models.image_storage import ImageStorage
from ....schemas.history import HistoryResponse
from ....core.security import get_current_admin_user

router = APIRouter()


@router.get("/all", response_model=List[HistoryResponse])
async def get_all_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Lấy toàn bộ lịch sử nhận diện (admin only)"""
    # Lấy image_id mới nhất (duy nhất)
    latest_images = (
        db.query(
            History.image_id,
            func.max(History.detected_at).label('latest_detected_at')
        )
        .group_by(History.image_id)
        .subquery()
    )

    # Join để lấy bản ghi mới nhất cho mỗi ảnh
    histories = (
        db.query(History)
        .options(
            joinedload(History.image),
            joinedload(History.account)
        )
        .join(
            latest_images,
            and_(
                History.image_id == latest_images.c.image_id,
                History.detected_at == latest_images.c.latest_detected_at
            )
        )
        .order_by(desc(History.detected_at))
        .offset(skip)
        .limit(limit)
        .all()
    )

    # Tính số lượng đối tượng và loài cho mỗi ảnh
    history_responses = []
    for history in histories:
        # Lấy tất cả detections của ảnh này
        image_detections = db.query(History).filter(
            History.image_id == history.image_id).all()

        # Tính số đối tượng
        object_count = len(image_detections)

        # Tính số loài khác nhau
        unique_species = set(
            d.result_species for d in image_detections if d.result_species)
        species_count = len(unique_species)

        # Tạo response với thông tin account
        history_data = {
            "id": str(history.id),
            "account_id": str(history.account_id),
            "image_id": str(history.image_id),
            "model_id": str(history.model_id),
            "result_species": history.result_species,
            "confidence": history.confidence,
            "detected_at": history.detected_at,
            "bounding_boxes": history.bounding_boxes,
            "object_count": object_count,
            "species_count": species_count,
            "account": {
                "username": history.account.username if history.account else "Unknown",
                "email": history.account.email if history.account else "No email"
            },
            "image": {
                "id": str(history.image.id),
                "file_path": history.image.file_path,
                "annotated_path": history.image.annotated_path,
                "uploaded_at": history.image.uploaded_at
            } if history.image else None
        }
        history_responses.append(history_data)

    return history_responses


@router.get("/stats")
async def get_history_stats(
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Lấy thống kê lịch sử nhận diện (admin only)"""
    # Tổng số detections
    total_detections = db.query(History).count()

    # Tổng số users đã sử dụng detection
    total_users = db.query(History.account_id).distinct().count()

    # Số loài khác nhau
    unique_species = db.query(History.result_species).distinct().count()

    # Detections hôm nay
    today = datetime.utcnow().date()
    today_detections = db.query(History).filter(
        func.date(History.detected_at) == today
    ).count()

    # Detections 7 ngày qua
    week_ago = datetime.utcnow() - timedelta(days=7)
    weekly_detections = db.query(History).filter(
        History.detected_at >= week_ago
    ).count()

    return {
        "totalDetections": total_detections,
        "totalUsers": total_users,
        "uniqueSpecies": unique_species,
        "todayDetections": today_detections,
        "weeklyDetections": weekly_detections
    }


@router.delete("/image/{image_id}")
async def delete_image_history(
    image_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Xóa toàn bộ lịch sử của một ảnh (admin only)"""
    try:
        # Xóa tất cả các bản ghi Feedback liên quan đến các History của image_id
        db.query(Feedback).filter(
            Feedback.history_id.in_(
                db.query(History.id).filter(History.image_id == image_id)
            )
        ).delete(synchronize_session=False)

        # Xóa tất cả các bản ghi History liên quan đến image_id
        history_count = db.query(History).filter(
            History.image_id == image_id
        ).delete(synchronize_session=False)

        # Xóa bản ghi ImageStorage
        image_storage = db.query(ImageStorage).filter(
            ImageStorage.id == image_id
        ).first()
        if image_storage:
            db.delete(image_storage)

        db.commit()

        return {"message": f"Deleted {history_count} history records and image"}
    except Exception as e:
        db.rollback()
        print(f"Error deleting image history: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete image history: {str(e)}"
        )


@router.get("/export")
async def export_history_data(
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Xuất dữ liệu lịch sử (admin only)"""
    histories = db.query(History).options(
        joinedload(History.image),
        joinedload(History.account)
    ).order_by(desc(History.detected_at)).all()

    export_data = []
    for history in histories:
        export_data.append({
            "id": str(history.id),
            "account_id": str(history.account_id),
            "account_username": history.account.username if history.account else None,
            "image_id": str(history.image_id),
            "result_species": history.result_species,
            "confidence": history.confidence,
            "detected_at": history.detected_at.isoformat(),
            "model_id": str(history.model_id),
            "bounding_boxes": history.bounding_boxes
        })

    return export_data


@router.get("/image/{image_id}/detail")
async def get_image_detail(
    image_id: str,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    try:
        UUID(image_id)
    except ValueError:
        raise HTTPException(
            status_code=400, detail="Invalid image_id format. Must be a valid UUID.")

    history = db.query(History).options(
        joinedload(History.image),
        joinedload(History.account)
    ).filter(History.image_id == image_id).all()

    if not history:
        raise HTTPException(
            status_code=404, detail="No history found for this image_id")

    image_storage = history[0].image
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

    unique_species = set(h.result_species for h in history if h.result_species)

    detail = {
        "image_id": str(image_id),
        "original_image_url": original_url,
        "annotated_image_url": annotated_url,
        "created_at": image_storage.uploaded_at.isoformat() if image_storage.uploaded_at else None,
        "total_detections": len(history),
        "unique_species_count": len(unique_species),
        "detections": [
            {
                "species_name": h.result_species,
                "confidence": h.confidence,
                "detected_at": h.detected_at.isoformat() if h.detected_at else None,
                "account": {
                    "username": h.account.username if h.account else "Guest or Deleted User",
                    "email": h.account.email if h.account else "No email available",
                    "account_id": str(h.account_id) if h.account_id else None
                }
            }
            for h in history
        ]
    }
    return detail

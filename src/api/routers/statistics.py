# api/routers/statistics.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, desc, and_
from datetime import datetime, timedelta

from ...core.security import get_current_user
from ...core.database import get_db
from ...models.history import History
from ...models.feedback import Feedback
from ...models.account import Account
from ...models.model_registry import ModelRegistry  # Thêm import ModelRegistry

router = APIRouter()


@router.get("/dashboard")
async def get_dashboard_statistics(
    timeframe: str = "monthly",
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    user_id = current_user.id
    is_admin = current_user.role == "admin"

    # TOTAL DETECTIONS: Đếm số ảnh duy nhất
    total_images_query = db.query(func.count(func.distinct(History.image_id)))
    if not is_admin:
        total_images_query = total_images_query.filter(
            History.account_id == user_id)
    total_images = total_images_query.scalar() or 0

    # MONTHLY DETECTIONS: Đếm số ảnh duy nhất trong tháng
    current_month = datetime.now().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_images_query = db.query(func.count(func.distinct(History.image_id))).filter(
        History.detected_at >= current_month
    )
    if not is_admin:
        monthly_images_query = monthly_images_query.filter(
            History.account_id == user_id)
    monthly_images = monthly_images_query.scalar() or 0

    # TOTAL FEEDBACK: Đếm tổng số feedback
    total_feedback_query = db.query(func.count(Feedback.id)).join(
        History, Feedback.history_id == History.id
    )
    if not is_admin:
        total_feedback_query = total_feedback_query.filter(
            History.account_id == user_id)
    total_feedback = total_feedback_query.scalar() or 0

    # POSITIVE FEEDBACK: Đếm số feedback tích cực
    positive_feedback_query = db.query(func.count(Feedback.id)).join(
        History, Feedback.history_id == History.id
    ).filter(Feedback.is_correct == True)
    if not is_admin:
        positive_feedback_query = positive_feedback_query.filter(
            History.account_id == user_id)
    positive_feedback = positive_feedback_query.scalar() or 0

    # NEGATIVE FEEDBACK: Đếm số feedback tiêu cực
    negative_feedback_query = db.query(func.count(Feedback.id)).join(
        History, Feedback.history_id == History.id
    ).filter(Feedback.is_correct == False)
    if not is_admin:
        negative_feedback_query = negative_feedback_query.filter(
            History.account_id == user_id)
    negative_feedback = negative_feedback_query.scalar() or 0

    # TOTAL USERS: Chỉ admin mới thấy số liệu này
    total_users = 0
    if is_admin:
        total_users = db.query(func.count(Account.id)).scalar() or 0

    # MODEL COUNT: Đếm số model
    model_count = db.query(func.count(ModelRegistry.id)).scalar() or 0

    # Species data: Đếm theo số đối tượng
    species_data_query = db.query(
        History.result_species,
        func.count(History.id).label('count')
    )
    if not is_admin:
        species_data_query = species_data_query.filter(
            History.account_id == user_id)
    species_data = species_data_query.group_by(
        History.result_species).order_by(desc('count')).limit(10).all()

    # Time data based on timeframe
    time_data = []
    end_date = datetime.now()
    if timeframe == "daily":
        start_date = end_date - timedelta(days=1)
        time_data_query = db.query(
            func.date_trunc('hour', History.detected_at).label('date'),
            func.count(History.id).label('count')
        ).filter(History.detected_at >= start_date)
    elif timeframe == "weekly":
        start_date = end_date - timedelta(days=7)
        time_data_query = db.query(
            func.date_trunc('day', History.detected_at).label('date'),
            func.count(History.id).label('count')
        ).filter(History.detected_at >= start_date)
    else:  # monthly
        start_date = end_date - timedelta(days=30)
        time_data_query = db.query(
            func.date_trunc('day', History.detected_at).label('date'),
            func.count(History.id).label('count')
        ).filter(History.detected_at >= start_date)

    if not is_admin:
        time_data_query = time_data_query.filter(History.account_id == user_id)
    time_data = time_data_query.group_by('date').order_by('date').all()
    time_data = [{"date": str(t.date), "count": t.count} for t in time_data]

    # Unique species
    unique_species_query = db.query(func.count(
        func.distinct(History.result_species)))
    if not is_admin:
        unique_species_query = unique_species_query.filter(
            History.account_id == user_id)
    unique_species = unique_species_query.scalar() or 0

    # Average confidence
    avg_confidence_query = db.query(func.avg(History.confidence))
    if not is_admin:
        avg_confidence_query = avg_confidence_query.filter(
            History.account_id == user_id)
    avg_confidence = avg_confidence_query.scalar() or 0.0

    # Recent history
    recent_images_query = db.query(
        History.image_id,
        func.max(History.detected_at).label('latest_detected_at')
    )
    if not is_admin:
        recent_images_query = recent_images_query.filter(
            History.account_id == user_id)
    recent_images = recent_images_query.group_by(History.image_id).order_by(
        desc('latest_detected_at')).limit(6).subquery()

    recent_history = (
        db.query(History)
        .options(joinedload(History.image))
        .join(
            recent_images,
            and_(
                History.image_id == recent_images.c.image_id,
                History.detected_at == recent_images.c.latest_detected_at
            )
        )
    )
    if not is_admin:
        recent_history = recent_history.filter(History.account_id == user_id)
    recent_history = recent_history.all()

    # Format recent history
    formatted_recent_history = []
    seen_image_ids = set()
    for h in recent_history:
        if h.image_id in seen_image_ids:
            continue
        seen_image_ids.add(h.image_id)

        image_detections_query = db.query(History).filter(
            History.image_id == h.image_id)
        if not is_admin:
            image_detections_query = image_detections_query.filter(
                History.account_id == user_id)
        image_detections = image_detections_query.all()
        object_count = len(image_detections)
        unique_species_set = set(d.result_species for d in image_detections)
        species_count = len(unique_species_set)

        image_url = None
        if h.image and h.image.annotated_path:
            file_path = h.image.annotated_path.replace("\\", "/")
            if file_path.startswith("public/"):
                file_path = file_path[7:]
            image_url = f"/public/{file_path}"

        formatted_recent_history.append({
            "id": str(h.id),
            "imageId": str(h.image_id),
            "species": h.result_species,
            "confidence": h.confidence,
            "objectCount": object_count,
            "speciesCount": species_count,
            "createdAt": h.detected_at.isoformat(),
            "imageUrl": image_url,
            "username": h.account.username if h.account else "Unknown"  # Thêm thông tin người dùng
        })

    return {
        "totalDetections": total_images,
        "monthlyDetections": monthly_images,
        "totalFeedback": total_feedback,
        "positiveFeedback": positive_feedback,
        "negativeFeedback": negative_feedback,
        "totalUsers": total_users,
        "modelCount": model_count,
        "speciesData": [{"name": s.result_species, "count": s.count} for s in species_data],
        "recentHistory": formatted_recent_history,
        "timeData": time_data,
        "uniqueSpecies": unique_species,
        "averageConfidence": avg_confidence,
    }

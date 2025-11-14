# services/statistics_service.py
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from datetime import datetime
from ..models.history import History
from ..models.image_storage import ImageStorage


def get_dashboard_statistics(db: Session):
    """Lấy thống kê cho dashboard"""

    total_detections = db.query(func.count(History.id)).scalar() or 0

    current_month = datetime.now().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_detections = db.query(func.count(History.id)).filter(
        History.detected_at >= current_month
    ).scalar() or 0

    total_feedback = 0  # Tạm thời

    species_data = db.query(
        History.result_species,
        func.count(History.id).label('count')
    ).group_by(History.result_species).order_by(desc('count')).limit(10).all()

    recent_history = db.query(History).join(
        ImageStorage, History.image_id == ImageStorage.id
    ).order_by(History.detected_at.desc()).limit(6).all()

    return {
        "totalDetections": total_detections,
        "monthlyDetections": monthly_detections,
        "totalFeedback": total_feedback,
        "speciesData": [
            {"name": species.result_species, "count": species.count}
            for species in species_data
        ],
        "recentHistory": [
            {
                "id": str(history.id),
                "species": history.result_species,
                "confidence": history.confidence,
                "createdAt": history.detected_at.isoformat(),
                "imageUrl": f"/public/{history.image.file_path}" if history.image else None
            }
            for history in recent_history
        ]
    }


def get_user_statistics(db: Session, user_id: str):
    """Lấy thống kê cho user cụ thể"""

    total_detections = db.query(func.count(History.id)).filter(
        History.account_id == user_id
    ).scalar() or 0

    current_month = datetime.now().replace(
        day=1, hour=0, minute=0, second=0, microsecond=0)
    monthly_detections = db.query(func.count(History.id)).filter(
        History.account_id == user_id,
        History.detected_at >= current_month
    ).scalar() or 0

    user_species_data = db.query(
        History.result_species,
        func.count(History.id).label('count')
    ).filter(
        History.account_id == user_id
    ).group_by(History.result_species).order_by(desc('count')).limit(5).all()

    avg_confidence = db.query(func.avg(History.confidence)).filter(
        History.account_id == user_id
    ).scalar() or 0

    return {
        "totalDetections": total_detections,
        "monthlyDetections": monthly_detections,
        "avgConfidence": round(float(avg_confidence) * 100, 2) if avg_confidence else 0,
        "topSpecies": [
            {"name": species.result_species, "count": species.count}
            for species in user_species_data
        ]
    }

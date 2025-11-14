# src/api/routers/admin/feedback.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, desc
from typing import List
import uuid
from datetime import datetime, timedelta

from sympy import Integer

from ....models.history import History

from ....core.database import get_db
from ....models.feedback import Feedback
from ....models.account import Account
from ....core.security import get_current_admin_user

router = APIRouter()


@router.get("/export")
async def export_feedback_data(
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Xuất dữ liệu feedback (admin only)"""
    try:
        # Truy vấn feedback
        feedbacks = db.query(Feedback).options(
            joinedload(Feedback.account),
            joinedload(Feedback.history).joinedload(History.image)
        ).order_by(desc(Feedback.created_at)).all()

        # Log số lượng feedback
        print(f"Total feedbacks fetched: {len(feedbacks)}")

        if not feedbacks:
            print("No feedbacks found in database")
            return []

        export_data = []
        for feedback in feedbacks:
            try:
                feedback_data = {
                    "id": str(feedback.id),
                    "account_id": str(feedback.account_id) if feedback.account_id else None,
                    "account_username": feedback.account.username if feedback.account else "Unknown",
                    "history_id": str(feedback.history_id) if feedback.history_id else None,
                    "species_detected": feedback.history.result_species if feedback.history and feedback.history.result_species else None,
                    "detection_confidence": feedback.history.confidence if feedback.history and feedback.history.confidence else None,
                    "image_id": str(feedback.history.image_id) if feedback.history and feedback.history.image_id else None,
                    "image_file_path": feedback.history.image.file_path if feedback.history and feedback.history.image and feedback.history.image.file_path else None,
                    "image_annotated_path": feedback.history.image.annotated_path.replace("\\", "/") if feedback.history and feedback.history.image and feedback.history.image.annotated_path else None,
                    "is_correct": feedback.is_correct,
                    "comment": feedback.comment,
                    "created_at": feedback.created_at.isoformat() if feedback.created_at else None
                }
                export_data.append(feedback_data)
            except Exception as e:
                print(f"Error processing feedback {feedback.id}: {str(e)}")
                continue

        return export_data
    except Exception as e:
        print(f"Error in export_feedback_data: {str(e)}")
        raise HTTPException(
            status_code=500, detail=f"Failed to export feedback data: {str(e)}")


@router.get("/analytics")
async def get_feedback_analytics(
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Lấy analytics chi tiết về feedback (admin only)"""
    # Thống kê theo thời gian
    last_30_days = datetime.utcnow() - timedelta(days=30)

    # Feedback trong 30 ngày
    recent_feedback = db.query(Feedback).filter(
        Feedback.created_at >= last_30_days
    ).count()

    # Top users gửi feedback
    top_feedback_users = db.query(
        Account.username,
        func.count(Feedback.id).label('feedback_count')
    ).join(Feedback, Account.id == Feedback.account_id).group_by(
        Account.id, Account.username
    ).order_by(desc('feedback_count')).limit(10).all()

    # Phân phối theo loài
    species_feedback = db.query(
        History.result_species,
        func.count(Feedback.id).label('feedback_count'),
        func.avg(func.cast(Feedback.is_correct, Integer)
                 ).label('accuracy_rate')
    ).join(Feedback, History.id == Feedback.history_id).group_by(
        History.result_species
    ).order_by(desc('feedback_count')).limit(20).all()

    return {
        "recent_feedback_count": recent_feedback,
        "top_feedback_users": [
            {"username": user[0], "count": user[1]} for user in top_feedback_users
        ],
        "species_feedback_stats": [
            {
                "species": species[0],
                "feedback_count": species[1],
                "accuracy_rate": float(species[2]) if species[2] else 0.0
            } for species in species_feedback
        ]
    }

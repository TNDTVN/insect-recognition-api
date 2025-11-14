# api/routers/feedback.py
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc
from typing import List, Optional
from uuid import UUID

from ...models.account import Account
from ...models.feedback import Feedback
from ...models.history import History
from ...models.image_storage import ImageStorage
from ...core.database import get_db
from ...schemas.feedback import FeedbackResponse, FeedbackWithDetails, FeedbackCreate
from ...core.security import get_current_user

router = APIRouter()


@router.get("/")
async def get_feedback_stats(db: Session = Depends(get_db)):
    """Lấy thống kê feedback"""
    total_feedback = db.query(Feedback).count()
    positive_feedback = db.query(Feedback).filter(
        Feedback.is_correct == True).count()
    negative_feedback = db.query(Feedback).filter(
        Feedback.is_correct == False).count()

    average_rating = 0
    if total_feedback > 0:
        average_rating = (positive_feedback / total_feedback) * 5

    return {
        "totalFeedback": total_feedback,
        "positiveFeedback": positive_feedback,
        "negativeFeedback": negative_feedback,
        "averageRating": round(average_rating, 1)
    }


@router.get("/user/{user_id}")
async def get_user_feedback(user_id: str, db: Session = Depends(get_db)):
    """Lấy feedback của user"""
    try:
        user_feedback_count = db.query(Feedback).filter(
            Feedback.account_id == user_id).count()

        last_feedback = db.query(Feedback).filter(
            Feedback.account_id == user_id
        ).order_by(Feedback.created_at.desc()).first()

        last_feedback_date = last_feedback.created_at if last_feedback else None

        return {
            "userFeedbackCount": user_feedback_count,
            "lastFeedbackDate": last_feedback_date.isoformat() if last_feedback_date else None
        }
    except Exception:
        return {
            "userFeedbackCount": 0,
            "lastFeedbackDate": None
        }


@router.post("/", response_model=FeedbackResponse)
async def submit_feedback(
    feedback: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Gửi feedback mới - TÌM history_id TỪ image_id"""
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized")

    try:
        image_storage = db.query(ImageStorage).filter(
            ImageStorage.id == feedback.image_id).first()
        if not image_storage:
            raise HTTPException(
                status_code=404, detail="Image record not found")

        if image_storage.account_id != current_user.id:
            raise HTTPException(
                status_code=403, detail="Access denied to this image record")

        history_record = db.query(History).filter(
            History.image_id == feedback.image_id
        ).first()

        if not history_record:
            raise HTTPException(
                status_code=404, detail="No history record found for this image")

        existing_feedback = db.query(Feedback).filter(
            Feedback.history_id == history_record.id,
            Feedback.account_id == current_user.id
        ).first()

        if existing_feedback:
            raise HTTPException(
                status_code=400, detail="Feedback already submitted for this image")

        new_feedback = Feedback(
            account_id=current_user.id,
            history_id=history_record.id,
            comment=feedback.comment,
            is_correct=feedback.is_correct
        )

        db.add(new_feedback)
        db.commit()
        db.refresh(new_feedback)

        return new_feedback

    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        print(f"Error creating feedback: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/my-feedback", response_model=List[FeedbackWithDetails])
async def get_my_feedback(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    is_correct: Optional[str] = Query(None),  # ĐỔI THÀNH str
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Lấy lịch sử feedback của user hiện tại"""
    query = db.query(Feedback).options(
        joinedload(Feedback.history).joinedload(History.image)
    ).filter(
        Feedback.account_id == current_user.id
    )

    # XỬ LÝ is_correct TỪ STRING
    if is_correct is not None:
        if is_correct.lower() == 'true':
            query = query.filter(Feedback.is_correct == True)
        elif is_correct.lower() == 'false':
            query = query.filter(Feedback.is_correct == False)

    feedbacks = query.order_by(
        desc(Feedback.created_at)
    ).offset(skip).limit(limit).all()

    print(
        f"User feedback - Filter is_correct: {is_correct}, Feedback count: {len(feedbacks)}")

    for feedback in feedbacks:
        if feedback.history and feedback.history.image:
            annotated_path = feedback.history.image.annotated_path
            if annotated_path:
                annotated_path = annotated_path.replace("\\", "/")
                feedback.history.image.annotated_path = annotated_path

    return feedbacks


@router.get("/all", response_model=List[FeedbackWithDetails])
async def get_all_feedback(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    is_correct: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Lấy tất cả feedback (cho admin)"""
    if current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Admin access required")

    query = db.query(Feedback).options(
        joinedload(Feedback.history).joinedload(History.image),
        joinedload(Feedback.account)
    )

    if is_correct is not None and is_correct.lower() in ['true', 'false']:
        query = query.filter(Feedback.is_correct ==
                             (is_correct.lower() == 'true'))

    feedbacks = query.order_by(desc(Feedback.created_at)).offset(
        skip).limit(limit).all()

    print(f"Filter is_correct: {is_correct}, Feedback count: {len(feedbacks)}")

    # Tạo phản hồi chi tiết
    result = []
    for feedback in feedbacks:
        history_data = None
        if feedback.history:
            history_data = {
                "id": str(feedback.history.id),
                "result_species": feedback.history.result_species if feedback.history.result_species else None,
                "confidence": feedback.history.confidence if feedback.history.confidence else None,
                "detected_at": feedback.history.detected_at.isoformat() if feedback.history.detected_at else None,
                "image_id": str(feedback.history.image_id) if feedback.history.image_id else None,
                "image": {
                    "id": str(feedback.history.image.id) if feedback.history.image else None,
                    "file_path": feedback.history.image.file_path if feedback.history.image else None,
                    "annotated_path": feedback.history.image.annotated_path.replace("\\", "/") if feedback.history.image and feedback.history.image.annotated_path else None,
                    "uploaded_at": feedback.history.image.uploaded_at.isoformat() if feedback.history.image and feedback.history.image.uploaded_at else None
                } if feedback.history.image else None
            }

        account_data = {
            "id": str(feedback.account_id) if feedback.account_id else None,
            "username": feedback.account.username if feedback.account else "Unknown",
            "email": feedback.account.email if feedback.account else "No email"
        } if feedback.account else None

        feedback_data = {
            "id": str(feedback.id),
            "account_id": str(feedback.account_id) if feedback.account_id else None,
            "account": account_data,
            "history_id": str(feedback.history_id) if feedback.history_id else None,
            "history": history_data,
            "is_correct": feedback.is_correct,
            "comment": feedback.comment,
            "created_at": feedback.created_at.isoformat() if feedback.created_at else None
        }
        result.append(feedback_data)

    return result


@router.get("/stats/detailed")
async def get_detailed_feedback_stats(
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Lấy thống kê chi tiết feedback"""
    if current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Admin access required")

    total_feedback = db.query(Feedback).count()
    positive_feedback = db.query(Feedback).filter(
        Feedback.is_correct == True).count()
    negative_feedback = db.query(Feedback).filter(
        Feedback.is_correct == False).count()

    feedback_with_comments = db.query(Feedback).filter(
        Feedback.comment.isnot(None)).count()

    from datetime import datetime, timedelta
    one_week_ago = datetime.utcnow() - timedelta(days=7)
    recent_feedback = db.query(Feedback).filter(
        Feedback.created_at >= one_week_ago).count()

    return {
        "totalFeedback": total_feedback,
        "positiveFeedback": positive_feedback,
        "negativeFeedback": negative_feedback,
        "feedbackWithComments": feedback_with_comments,
        "recentFeedback": recent_feedback,
        "averageRating": round((positive_feedback / total_feedback * 5) if total_feedback > 0 else 0, 1)
    }


@router.delete("/{feedback_id}")
async def delete_feedback(
    feedback_id: UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_user)
):
    """Xóa feedback (admin only)"""
    if current_user.role != 'admin':
        raise HTTPException(status_code=403, detail="Admin access required")

    feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")

    db.delete(feedback)
    db.commit()

    return {"message": "Feedback deleted successfully"}

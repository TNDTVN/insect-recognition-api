# api/routers/species.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct, asc
from typing import List
from ...core.database import get_db
from ...models.species import Species
from ...models.model_registry import ModelRegistry  # Import ModelRegistry
from ...schemas.species import SpeciesResponse

router = APIRouter()


def get_active_model_id(db: Session):
    """Hàm phụ trợ để lấy ID của model đang hoạt động"""
    active_model = db.query(ModelRegistry).filter(
        ModelRegistry.is_active == True).first()
    return active_model.id if active_model else None


@router.get("/", response_model=List[SpeciesResponse])
async def get_all_species(
    skip: int = 0,
    limit: int = 20,
    # Giữ tham số này để tương thích, nhưng logic sẽ đơn giản hóa
    distinct_only: bool = True,
    db: Session = Depends(get_db)
):
    """Lấy danh sách loài thuộc Model đang hoạt động"""
    model_id = get_active_model_id(db)

    if not model_id:
        return []

    # Vì đã lọc theo 1 model cụ thể, thường class_id sẽ không trùng lặp trong phạm vi 1 model.
    # Tuy nhiên, ta vẫn sort theo class_id cho đẹp.
    species = db.query(Species).filter(
        Species.model_id == model_id
    ).order_by(
        asc(Species.class_id)
    ).offset(skip).limit(limit).all()

    return species


@router.get("/distinct", response_model=List[SpeciesResponse])
async def get_distinct_species(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """
    Lấy danh sách loài cho trang SpeciesList. 
    Bây giờ chỉ cần lấy theo Active Model là đã đảm bảo Distinct rồi.
    """
    model_id = get_active_model_id(db)

    if not model_id:
        return []

    species = db.query(Species).filter(
        Species.model_id == model_id
    ).order_by(
        asc(Species.class_id)
    ).offset(skip).limit(limit).all()

    return species


@router.get("/count")
async def get_species_count(
    distinct_only: bool = True,
    db: Session = Depends(get_db)
):
    """Đếm tổng số loài của Model đang hoạt động"""
    model_id = get_active_model_id(db)

    if not model_id:
        return {"total": 0}

    count = db.query(func.count(Species.id)).filter(
        Species.model_id == model_id
    ).scalar()

    return {"total": count}


@router.get("/{species_id}", response_model=SpeciesResponse)
async def get_species_by_id(
    species_id: str,
    db: Session = Depends(get_db)
):
    """Lấy thông tin chi tiết (Giữ nguyên)"""
    species = db.query(Species).filter(Species.id == species_id).first()
    if not species:
        raise HTTPException(status_code=404, detail="Species not found")
    return species


@router.get("/class/{class_id}", response_model=List[SpeciesResponse])
async def get_species_by_class(
    class_id: int,
    db: Session = Depends(get_db)
):
    """Lấy loài theo class_id của Model đang hoạt động"""
    model_id = get_active_model_id(db)

    if not model_id:
        return []

    species = db.query(Species).filter(
        Species.class_id == class_id,
        Species.model_id == model_id
    ).all()

    return species

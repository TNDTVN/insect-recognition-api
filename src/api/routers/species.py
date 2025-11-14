# api/routers/species.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, distinct
from typing import List
from ...core.database import get_db
from ...models.species import Species
from ...schemas.species import SpeciesResponse

router = APIRouter()


@router.get("/", response_model=List[SpeciesResponse])
async def get_all_species(
    skip: int = 0,
    limit: int = 20,
    distinct_only: bool = True,
    db: Session = Depends(get_db)
):
    """Lấy danh sách tất cả các loài côn trùng"""
    if distinct_only:
        # Cách 1: Sử dụng DISTINCT ON (PostgreSQL specific)
        try:
            species = db.query(Species).distinct(Species.class_id).order_by(
                Species.class_id, Species.id
            ).offset(skip).limit(limit).all()
        except:
            # Cách 2: Nếu DISTINCT ON không hoạt động, sử dụng subquery với row_number
            from sqlalchemy import select, text

            # Subquery để lấy các species duy nhất theo class_id
            subquery = db.query(
                Species.class_id,
                func.min(Species.id).label('min_id')
            ).group_by(Species.class_id).subquery()

            species = db.query(Species).join(
                subquery,
                Species.id == subquery.c.min_id
            ).offset(skip).limit(limit).all()
    else:
        # Lấy tất cả species (bao gồm trùng lặp)
        species = db.query(Species).offset(skip).limit(limit).all()

    return species


@router.get("/distinct", response_model=List[SpeciesResponse])
async def get_distinct_species(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Lấy danh sách các loài côn trùng duy nhất (không trùng class_id)"""
    try:
        # Thử DISTINCT ON trước
        species = db.query(Species).distinct(Species.class_id).order_by(
            Species.class_id, Species.id
        ).offset(skip).limit(limit).all()
    except:
        # Fallback: Lấy tất cả và filter ở application level
        all_species = db.query(Species).order_by(
            Species.class_id, Species.id).all()

        # Filter duplicates bằng Python
        seen_classes = set()
        distinct_species = []

        for sp in all_species:
            if sp.class_id not in seen_classes:
                distinct_species.append(sp)
                seen_classes.add(sp.class_id)

        # Apply pagination
        species = distinct_species[skip:skip + limit]

    return species


@router.get("/count")
async def get_species_count(
    distinct_only: bool = True,
    db: Session = Depends(get_db)
):
    """Lấy tổng số loài côn trùng"""
    if distinct_only:
        # Đếm số class_id duy nhất
        count = db.query(func.count(distinct(Species.class_id))).scalar()
    else:
        count = db.query(func.count(Species.id)).scalar()

    return {"total": count}


@router.get("/{species_id}", response_model=SpeciesResponse)
async def get_species_by_id(
    species_id: str,
    db: Session = Depends(get_db)
):
    """Lấy thông tin chi tiết của một loài côn trùng"""
    species = db.query(Species).filter(Species.id == species_id).first()
    if not species:
        raise HTTPException(status_code=404, detail="Species not found")
    return species


@router.get("/class/{class_id}", response_model=List[SpeciesResponse])
async def get_species_by_class(
    class_id: int,
    db: Session = Depends(get_db)
):
    """Lấy danh sách loài theo class_id"""
    species = db.query(Species).filter(Species.class_id == class_id).all()
    return species

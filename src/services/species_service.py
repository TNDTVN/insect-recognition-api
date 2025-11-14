# services/species_service.py
from sqlalchemy.orm import Session
from ..models.species import Species
from ..schemas.species import SpeciesResponse
from typing import List


def get_all_species(db: Session, skip: int = 0, limit: int = 20) -> List[Species]:
    return db.query(Species).offset(skip).limit(limit).all()


def get_species_by_id(db: Session, species_id: str) -> Species:
    return db.query(Species).filter(Species.id == species_id).first()


def get_species_by_class(db: Session, class_id: int) -> List[Species]:
    return db.query(Species).filter(Species.class_id == class_id).all()

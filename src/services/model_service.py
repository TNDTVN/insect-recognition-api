from sqlalchemy.orm import Session
from ..core.database import get_db
from ..models.model_registry import ModelRegistry
from ..models.species import Species
from ..schemas.species import SpeciesCreate
from uuid import UUID


async def add_model_and_species(model_path: str, species_data: list[SpeciesCreate]):
    db = next(get_db())
    # Thêm mô hình
    model = ModelRegistry(
        name=model_path.split("\\")[-2],
        version="v12",
        description="YOLOv12 model for insect detection",
        file_path=model_path,
        is_active=False
    )
    db.add(model)
    db.commit()
    db.refresh(model)

    # Thêm các loài
    for species in species_data:
        db_species = Species(**species.dict(), model_id=model.id)
        db.add(db_species)
    db.commit()
    return {"model_id": model.id, "species_added": len(species_data)}

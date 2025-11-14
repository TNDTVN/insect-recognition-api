from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from typing import List, Optional
import uuid
import json
from pathlib import Path
import shutil

from ...core.database import get_db
from ...models.model_registry import ModelRegistry
from ...models.species import Species
from ...models.account import Account
from ...schemas.model_registry import ModelRegistryCreate, ModelRegistryUpdate, ModelRegistryResponse
from ...schemas.species import SpeciesCreate, SpeciesResponse
from ...core.security import get_current_admin_user

router = APIRouter()


@router.get("/", response_model=List[ModelRegistryResponse])
async def get_models(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Lấy danh sách tất cả models (chỉ admin)"""
    models = db.query(ModelRegistry).order_by(
        ModelRegistry.uploaded_at.desc()).offset(skip).limit(limit).all()
    return models


@router.get("/{model_id}", response_model=ModelRegistryResponse)
async def get_model(
    model_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Lấy thông tin chi tiết model theo ID (chỉ admin)"""
    model = db.query(ModelRegistry).filter(
        ModelRegistry.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return model


@router.post("/", response_model=ModelRegistryResponse)
async def create_model(
    name: str = Form(...),
    version: str = Form(...),
    description: Optional[str] = Form(None),
    is_active: bool = Form(False),
    uploaded_file: UploadFile = File(...),  # File model .pt
    species_file: Optional[UploadFile] = File(None),  # File JSON cho species
    species_images: List[UploadFile] = File(None),  # Danh sách file ảnh
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Tạo model mới (chỉ admin)"""
    try:
        # Kiểm tra model name trùng
        existing_model = db.query(ModelRegistry).filter(
            ModelRegistry.name == name).first()
        if existing_model:
            raise HTTPException(
                status_code=400, detail="Model name already exists")

        # Kiểm tra file extension của model
        if not uploaded_file.filename.endswith('.pt'):
            raise HTTPException(
                status_code=400, detail="Only .pt files are allowed")

        # Tạo thư mục cho model
        base_dir = Path(__file__).parent.parent.parent
        models_dir = base_dir / "ml" / name / "weights"
        models_dir.mkdir(parents=True, exist_ok=True)

        # Lưu file model
        file_path = models_dir / "best.pt"
        with open(file_path, "wb") as buffer:
            content = await uploaded_file.read()
            buffer.write(content)

        # Tạo đường dẫn tương đối để lưu trong DB
        relative_path = f"ml/{name}/weights/best.pt"

        # Tạo model mới
        model = ModelRegistry(
            name=name,
            version=version,
            description=description,
            file_path=str(relative_path),
            is_active=is_active
        )

        db.add(model)
        db.commit()
        db.refresh(model)

        # Thêm species nếu có file JSON
        if species_file:
            try:
                # Đọc nội dung file JSON
                species_content = await species_file.read()
                species_list = json.loads(species_content.decode('utf-8'))

                # Tạo thư mục lưu ảnh
                images_dir = base_dir / "public" / "species_images"
                images_dir.mkdir(parents=True, exist_ok=True)

                # Kiểm tra số lượng file ảnh khớp với số lượng loài
                if len(species_images) != len(species_list):
                    raise HTTPException(
                        status_code=400,
                        detail="Number of image files must match number of species in JSON"
                    )

                for idx, (species_item, image_file) in enumerate(zip(species_list, species_images)):
                    # Kiểm tra định dạng file ảnh
                    if not image_file.filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                        raise HTTPException(
                            status_code=400,
                            detail=f"Image file {image_file.filename} must be .jpg, .jpeg, or .png"
                        )

                    # Tạo tên file ảnh với UUID
                    unique_id = str(uuid.uuid4()).replace('-', '')
                    image_filename = f"{species_item['name_en'].replace(' ', '_')}_{unique_id}.jpg"
                    image_path = images_dir / image_filename
                    with open(image_path, "wb") as buffer:
                        content = await image_file.read()
                        buffer.write(content)

                    # Chỉ lưu tên file ảnh vào DB
                    species = Species(
                        model_id=model.id,
                        name_en=species_item["name_en"],
                        name_vi=species_item["name_vi"],
                        description=species_item.get("description"),
                        harm=species_item.get("harm"),
                        benefit=species_item.get("benefit"),
                        prevention=species_item.get("prevention"),
                        class_id=species_item["class_id"],
                        image_path=image_filename
                    )
                    db.add(species)
                db.commit()
            except Exception as e:
                # Nếu lỗi khi thêm species, xóa model đã tạo và các file
                db.delete(model)
                db.commit()
                if file_path.exists():
                    file_path.unlink()
                raise HTTPException(
                    status_code=400, detail=f"Invalid species data: {str(e)}")

        # Nếu model được kích hoạt, tắt các model khác
        if is_active:
            db.query(ModelRegistry).filter(
                ModelRegistry.id != model.id,
                ModelRegistry.is_active == True
            ).update({"is_active": False})
            db.commit()

        return model

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error creating model: {str(e)}")


@router.put("/{model_id}", response_model=ModelRegistryResponse)
async def update_model(
    model_id: uuid.UUID,
    name: str = Form(None),
    version: str = Form(None),
    description: Optional[str] = Form(None),
    is_active: bool = Form(None),
    uploaded_file: Optional[UploadFile] = File(None),
    species_file: Optional[UploadFile] = File(None),
    species_data: Optional[str] = Form(None),
    species_images: List[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Cập nhật thông tin model (chỉ admin)"""
    model = db.query(ModelRegistry).filter(
        ModelRegistry.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    try:
        base_dir = Path(__file__).parent.parent.parent
        images_dir = base_dir / "public" / "species_images"
        images_dir.mkdir(parents=True, exist_ok=True)

        # Kiểm tra tên model trùng (nếu thay đổi tên)
        if name and name != model.name:
            existing_model = db.query(ModelRegistry).filter(
                ModelRegistry.name == name).first()
            if existing_model:
                raise HTTPException(
                    status_code=400, detail="Model name already exists")

        # Cập nhật các trường cơ bản nếu được cung cấp
        if name is not None:
            old_model_dir = base_dir / "ml" / model.name
            model.name = name
            if uploaded_file:
                new_model_dir = base_dir / "ml" / name / "weights"
                new_model_dir.mkdir(parents=True, exist_ok=True)
                new_file_path = new_model_dir / "best.pt"
                model.file_path = f"ml/{name}/weights/best.pt"
                if old_model_dir.exists():
                    shutil.rmtree(old_model_dir, ignore_errors=True)
        if version is not None:
            model.version = version
        if description is not None:
            model.description = description
        if is_active is not None:
            model.is_active = is_active
            if is_active:
                db.query(ModelRegistry).filter(
                    ModelRegistry.id != model.id,
                    ModelRegistry.is_active == True
                ).update({"is_active": False})

        # Cập nhật file model nếu được cung cấp
        if uploaded_file:
            if not uploaded_file.filename.endswith('.pt'):
                raise HTTPException(
                    status_code=400, detail="Only .pt files are allowed")
            models_dir = base_dir / "ml" / model.name / "weights"
            models_dir.mkdir(parents=True, exist_ok=True)
            file_path = models_dir / "best.pt"
            with open(file_path, "wb") as buffer:
                content = await uploaded_file.read()
                buffer.write(content)
            model.file_path = f"ml/{model.name}/weights/best.pt"

        # Xử lý species
        if species_file or species_data:
            # Xóa các species cũ và ảnh liên quan nếu có species_file
            if species_file:
                old_species = db.query(Species).filter(
                    Species.model_id == model_id).all()
                for specie in old_species:
                    image_path = images_dir / specie.image_path
                    if image_path.exists():
                        image_path.unlink()
                db.query(Species).filter(Species.model_id == model_id).delete()

            # Nếu có species_file, ưu tiên dùng nó
            if species_file:
                try:
                    species_content = await species_file.read()
                    species_list = json.loads(species_content.decode('utf-8'))

                    if len(species_images) != len(species_list):
                        raise HTTPException(
                            status_code=400,
                            detail="Number of image files must match number of species in JSON"
                        )

                    for idx, (species_item, image_file) in enumerate(zip(species_list, species_images)):
                        if not image_file or not image_file.filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                            raise HTTPException(
                                status_code=400,
                                detail=f"Image file {image_file.filename if image_file else 'missing'} must be .jpg, .jpeg, or .png"
                            )

                        unique_id = str(uuid.uuid4()).replace('-', '')
                        image_filename = f"{species_item['name_en'].replace(' ', '_')}_{unique_id}.jpg"
                        image_path = images_dir / image_filename
                        with open(image_path, "wb") as buffer:
                            content = await image_file.read()
                            buffer.write(content)

                        species = Species(
                            model_id=model.id,
                            name_en=species_item["name_en"],
                            name_vi=species_item["name_vi"],
                            description=species_item.get("description"),
                            harm=species_item.get("harm"),
                            benefit=species_item.get("benefit"),
                            prevention=species_item.get("prevention"),
                            class_id=species_item["class_id"],
                            image_path=image_filename
                        )
                        db.add(species)
                except Exception as e:
                    db.rollback()
                    raise HTTPException(
                        status_code=400, detail=f"Invalid species file data: {str(e)}")
            # Nếu không có species_file nhưng có species_data
            elif species_data:
                try:
                    species_list = json.loads(species_data)
                    if not species_images or len(species_images) != len(species_list):
                        raise HTTPException(
                            status_code=400,
                            detail="Number of image files must match number of species in species_data"
                        )

                    # Chỉ xóa ảnh cũ nếu có ảnh mới được cung cấp
                    old_species = db.query(Species).filter(
                        Species.model_id == model_id).all()
                    species_to_delete = []
                    for idx, (species_item, image_file) in enumerate(zip(species_list, species_images)):
                        if image_file and image_file.filename and not image_file.filename.startswith("placeholder_"):
                            # Nếu có ảnh mới, đánh dấu ảnh cũ để xóa
                            for specie in old_species:
                                if specie.class_id == species_item["class_id"]:
                                    species_to_delete.append(specie)
                                    break

                    # Xóa các ảnh và species cần thiết
                    for specie in species_to_delete:
                        image_path = images_dir / specie.image_path
                        if image_path.exists():
                            image_path.unlink()
                    db.query(Species).filter(Species.model_id == model_id, Species.class_id.in_(
                        [s["class_id"] for s in species_list])).delete()

                    for idx, (species_item, image_file) in enumerate(zip(species_list, species_images)):
                        image_filename = species_item.get("image_path", "")
                        if image_file and image_file.filename and not image_file.filename.startswith("placeholder_"):
                            if not image_file.filename.lower().endswith(('.jpg', '.jpeg', '.png')):
                                raise HTTPException(
                                    status_code=400,
                                    detail=f"Image file {image_file.filename} must be .jpg, .jpeg, or .png"
                                )
                            unique_id = str(uuid.uuid4()).replace('-', '')
                            image_filename = f"{species_item['name_en'].replace(' ', '_')}_{unique_id}.jpg"
                            image_path = images_dir / image_filename
                            with open(image_path, "wb") as buffer:
                                content = await image_file.read()
                                buffer.write(content)
                        # Không yêu cầu image_filename nếu giữ ảnh cũ
                        # image_filename sẽ được giữ từ species_item["image_path"]

                        species = Species(
                            model_id=model.id,
                            name_en=species_item["name_en"],
                            name_vi=species_item["name_vi"],
                            description=species_item.get("description"),
                            harm=species_item.get("harm"),
                            benefit=species_item.get("benefit"),
                            prevention=species_item.get("prevention"),
                            class_id=species_item["class_id"],
                            image_path=image_filename
                        )
                        db.add(species)
                except Exception as e:
                    db.rollback()
                    raise HTTPException(
                        status_code=400, detail=f"Invalid species data: {str(e)}")

        db.commit()
        db.refresh(model)
        return model

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500, detail=f"Error updating model: {str(e)}")


@router.delete("/{model_id}")
async def delete_model(
    model_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Xóa model (chỉ admin)"""
    model = db.query(ModelRegistry).filter(
        ModelRegistry.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    try:
        # Lấy danh sách species để xóa các file ảnh
        species = db.query(Species).filter(Species.model_id == model_id).all()
        base_dir = Path(__file__).parent.parent.parent
        images_dir = base_dir / "public" / "species_images"

        # Xóa các file ảnh liên quan
        for specie in species:
            image_path = images_dir / specie.image_path
            if image_path.exists():
                image_path.unlink()

        # Xóa các species liên quan
        db.query(Species).filter(Species.model_id == model_id).delete()

        # Xóa model
        db.delete(model)
        db.commit()

        # Xóa thư mục model nếu tồn tại
        model_dir = base_dir / "ml" / model.name
        if model_dir.exists():
            shutil.rmtree(model_dir, ignore_errors=True)

        return {"message": "Model deleted successfully"}

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500, detail=f"Error deleting model: {str(e)}")


@router.patch("/{model_id}/activate", response_model=ModelRegistryResponse)
async def activate_model(
    model_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Kích hoạt model (chỉ admin)"""
    model = db.query(ModelRegistry).filter(
        ModelRegistry.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    # Tắt tất cả model khác
    db.query(ModelRegistry).filter(
        ModelRegistry.is_active == True).update({"is_active": False})

    # Kích hoạt model này
    model.is_active = True
    db.commit()
    db.refresh(model)

    return model


@router.get("/{model_id}/species", response_model=List[SpeciesResponse])
async def get_model_species(
    model_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: Account = Depends(get_current_admin_user)
):
    """Lấy danh sách species của model (chỉ admin)"""
    species = db.query(Species).filter(Species.model_id ==
                                       model_id).order_by(Species.class_id).all()
    return species

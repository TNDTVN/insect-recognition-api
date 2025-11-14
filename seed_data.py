import os
from sqlalchemy.orm import Session
from src.core.database import get_db, Base, engine
from src.models.model_registry import ModelRegistry
from src.models.species import Species
from src.models.account import Account
from src.models.user_profile import UserProfile
from src.schemas.species import SpeciesCreate
from src.schemas.account import AccountCreate
from src.core.security import hash_password
from uuid import UUID
from pathlib import Path
from datetime import date

# Tạo tất cả các bảng
Base.metadata.create_all(bind=engine)

# Định nghĩa thư mục chứa ảnh
base_dir = Path(__file__).parent.parent  # Thư mục gốc của dự án
images_dir = base_dir / "public" / "species_images"
os.makedirs(images_dir, exist_ok=True)

# Dữ liệu loài với ảnh đại diện và mô tả mở rộng
species_data = [
    SpeciesCreate(
        name_en="Aedes aegypti",
        name_vi="Muỗi vằn",
        description="Loài muỗi Aedes aegypti là một trong những loài truyền bệnh nguy hiểm nhất, đặc biệt nổi tiếng với vai trò truyền bệnh sốt xuất huyết và Zika. Chúng thường xuất hiện ở khu vực nhiệt đới và cận nhiệt đới, ưa thích sinh sản trong nước đọng.",
        harm="Truyền các bệnh nguy hiểm như sốt xuất huyết, Zika, và đôi khi sốt rét, gây ảnh hưởng nghiêm trọng đến sức khỏe con người, đặc biệt ở trẻ em và người già.",
        benefit="Không có lợi ích đáng kể đối với con người, nhưng đóng vai trò trong chuỗi thức ăn tự nhiên.",
        prevention="Sử dụng màn chống muỗi, xịt thuốc diệt muỗi, loại bỏ nước đọng trong các dụng cụ chứa nước như lốp xe cũ hoặc chậu.",
        class_id=0,
        image_path="Aedes_aegypti_1.jpg"  # Đường dẫn tương đối
    ),
    SpeciesCreate(
        name_en="Butterflies",
        name_vi="Bướm",
        description="Bướm là một nhóm côn trùng thuộc bộ Lepidoptera, nổi bật với đôi cánh rực rỡ và đa dạng màu sắc. Chúng trải qua quá trình biến thái hoàn chỉnh từ sâu bướm thành bướm trưởng thành.",
        harm="Ít gây hại, nhưng một số loài sâu bướm có thể phá hoại lá cây hoặc cây trồng trong giai đoạn phát triển.",
        benefit="Thụ phấn cho hoa, góp phần duy trì đa dạng sinh học và cân bằng hệ sinh thái tự nhiên.",
        prevention="Không cần thiết trừ khi sâu bướm phá hoại nghiêm trọng, có thể dùng lưới che hoặc thuốc trừ sâu sinh học.",
        class_id=1,
        image_path="Butterflies_3.jpg"
    ),
    SpeciesCreate(
        name_en="Chrysina resplendens",
        name_vi="Bọ cánh cứng ngọc",
        description="Loài bọ cánh cứng ngọc nổi bật với lớp vỏ lấp lánh như ngọc, thường sống trong rừng nhiệt đới. Chúng có khả năng phản chiếu ánh sáng nhờ cấu trúc vi mô trên cánh.",
        harm="Không gây hại đáng kể cho con người hoặc cây trồng.",
        benefit="Tham gia phân hủy chất hữu cơ trong tự nhiên, hỗ trợ tái chế dinh dưỡng trong hệ sinh thái rừng.",
        prevention="Không cần thiết do không gây hại.",
        class_id=2,
        image_path="Chrysina_resplendens_1.jpg"
    ),
    SpeciesCreate(
        name_en="Cicindela aurulenta",
        name_vi="Bọ hổ",
        description="Bọ hổ là loài bọ săn mồi nhanh nhẹn, có khả năng chạy và bay để bắt mồi. Chúng thường sống ở khu vực cát hoặc đất trống, săn các côn trùng nhỏ.",
        harm="Không gây hại cho người, đôi khi chỉ cắn nhẹ khi bị đe dọa.",
        benefit="Kiểm soát quần thể côn trùng có hại khác trong tự nhiên.",
        prevention="Không cần thiết.",
        class_id=3,
        image_path="Cicindela_aurulenta_7.jpg"
    ),
    SpeciesCreate(
        name_en="Coccinella septempunctata",
        name_vi="Bọ rùa",
        description="Bọ rùa có 7 chấm là loài phổ biến, được yêu thích nhờ ngoại hình đáng yêu. Chúng là bạn của nông dân nhờ khả năng tiêu diệt sâu bọ.",
        harm="Không gây hại, hoàn toàn an toàn cho con người.",
        benefit="Ăn sâu hại cây như rệp, bảo vệ mùa màng và giảm nhu cầu sử dụng thuốc trừ sâu.",
        prevention="Không cần thiết.",
        class_id=4,
        image_path="Coccinella_septempunctata_2.jpg"
    ),
    SpeciesCreate(
        name_en="Cockroach",
        name_vi="Gián",
        description="Gián là loài côn trùng sống trong môi trường bẩn, thường xuất hiện ở nhà bếp hoặc nơi ẩm ướt, có khả năng thích nghi cao.",
        harm="Truyền bệnh như tiêu chảy, kiết lỵ, và gây ô nhiễm thực phẩm do mang vi khuẩn.",
        benefit="Không có lợi ích đáng kể đối với con người.",
        prevention="Giữ vệ sinh, bịt khe hở, sử dụng bẫy hoặc thuốc diệt gián.",
        class_id=5,
        image_path="Cockroach_8.jpg"
    ),
    SpeciesCreate(
        name_en="Dysdercus cingulatus",
        name_vi="Bọ xít đỏ",
        description="Bọ xít đỏ là loài côn trùng hút nhựa cây, thường gây hại cho cây trồng công nghiệp như bông vải, với màu sắc đỏ đặc trưng.",
        harm="Gây thiệt hại lớn cho cây trồng bằng cách hút nhựa và truyền bệnh.",
        benefit="Không đáng kể trong môi trường tự nhiên.",
        prevention="Dùng thuốc trừ sâu, loại bỏ cỏ dại nơi chúng sinh sản.",
        class_id=6,
        image_path="Dysdercus_cingulatus_10.jpg"
    ),
    SpeciesCreate(
        name_en="Forficula auricularia",
        name_vi="Bọ đuôi kìm",
        description="Bọ đuôi kìm có càng kìm đặc trưng, thường sống dưới đất hoặc trong các kẽ cây, hoạt động mạnh vào ban đêm.",
        harm="Ít gây hại, đôi khi cắn nhẹ khi bị quấy rầy.",
        benefit="Ăn sâu bọ nhỏ và ấu trùng, hỗ trợ bảo vệ cây trồng.",
        prevention="Không cần thiết.",
        class_id=7,
        image_path="Forficula_auricularia_1.jpg"
    ),
    SpeciesCreate(
        name_en="Formicidae",
        name_vi="Kiến",
        description="Kiến là loài côn trùng xã hội, sống thành đàn với tổ chức chặt chẽ, phân chia công việc rõ ràng giữa các cá thể.",
        harm="Hại mùa màng, cắn người, và đôi khi làm hỏng đồ vật.",
        benefit="Kiểm soát côn trùng khác, làm tơi đất trong tự nhiên.",
        prevention="Dùng bả kiến, bịt khe hở nơi chúng xâm nhập.",
        class_id=8,
        image_path="Formicidae_2.jpg"
    ),
    SpeciesCreate(
        name_en="Gryllotalpa africana",
        name_vi="Dế trũi",
        description="Dế trũi sống dưới đất, đào hang sâu để trú ẩn và săn mồi, thường xuất hiện ở cánh đồng hoặc vườn cây.",
        harm="Phá hoại rễ cây và cây con bằng cách đào hang.",
        benefit="Không đáng kể đối với con người.",
        prevention="Dùng bẫy, thuốc trừ sâu, hoặc làm đất để tiêu diệt.",
        class_id=9,
        image_path="Gryllotalpa_africana.jpeg"
    ),
    SpeciesCreate(
        name_en="Gryllus bimaculatus",
        name_vi="Dế mèn",
        description="Dế mèn là loài côn trùng kêu lớn vào ban đêm, thường được nuôi làm thức ăn hoặc tham gia các cuộc thi dế ở một số nơi.",
        harm="Ít gây hại, chỉ gây ồn ào vào ban đêm.",
        benefit="Cung cấp dinh dưỡng cao, được dùng trong chăn nuôi và làm thức ăn.",
        prevention="Không cần thiết.",
        class_id=10,
        image_path="Gryllus_bimaculatus_8.png"
    ),
    SpeciesCreate(
        name_en="Heterometrus spinifer",
        name_vi="Bọ cạp rừng",
        description="Bọ cạp rừng có nọc độc nhẹ, sống ở khu vực rừng hoặc nơi ẩm ướt, thường săn mồi vào ban đêm.",
        harm="Cắn gây đau, nhưng hiếm khi nguy hiểm đến tính mạng.",
        benefit="Kiểm soát quần thể côn trùng khác trong tự nhiên.",
        prevention="Tránh nơi ẩm ướt, dùng bẫy hoặc đèn bắt.",
        class_id=11,
        image_path="Heterometrus_spinifer_1.jpg"
    ),
    SpeciesCreate(
        name_en="Hierodula patellifera",
        name_vi="Bọ ngựa",
        description="Bọ ngựa là loài săn mồi bằng cách phục kích, có khả năng xoay đầu 180 độ để quan sát môi trường.",
        harm="Không gây hại cho con người.",
        benefit="Ăn sâu hại cây, hỗ trợ nông nghiệp tự nhiên.",
        prevention="Không cần thiết.",
        class_id=12,
        image_path="Hierodula_patellifera_1.jpg"
    ),
    SpeciesCreate(
        name_en="Leafhopper",
        name_vi="Rầy xanh lúa",
        description="Rầy xanh lúa là loài côn trùng nhỏ, hút nhựa cây lúa và truyền bệnh cho cây trồng, đặc biệt phổ biến ở châu Á.",
        harm="Truyền bệnh như vàng lùn, lùn xoăn lá cho lúa.",
        benefit="Không có.",
        prevention="Quản lý nước ruộng, dùng thuốc trừ sâu sinh học.",
        class_id=13,
        image_path="Leafhopper_20.jpg"
    ),
    SpeciesCreate(
        name_en="Lethocerus indicus",
        name_vi="Cà cuống",
        description="Cà cuống là loài côn trùng nước lớn, có mùi đặc trưng do tiết chất từ tuyến hậu môn, thường sống ở ao hồ.",
        harm="Không gây hại cho con người.",
        benefit="Cung cấp dinh dưỡng, kiểm soát côn trùng nước.",
        prevention="Không cần thiết.",
        class_id=14,
        image_path="Lethocerus_indicus_2.png"
    ),
    SpeciesCreate(
        name_en="Libellulidae",
        name_vi="Chuồn chuồn",
        description="Chuồn chuồn là loài côn trùng bay nhanh, săn mồi trên không, thường xuất hiện ở gần nước vào mùa hè.",
        harm="Không gây hại.",
        benefit="Ăn muỗi và côn trùng nhỏ, hỗ trợ kiểm soát dịch bệnh.",
        prevention="Không cần thiết.",
        class_id=15,
        image_path="Libellulidae_9.jpg"
    ),
    SpeciesCreate(
        name_en="Parapoynx stagnalis",
        name_vi="Bướm đêm",
        description="Bướm đêm sống gần nước, ấu trùng gây hại cho cây trồng ven sông bằng cách ăn lá và thân cây.",
        harm="Phá hoại cây trồng ven sông và kênh rạch.",
        benefit="Không đáng kể.",
        prevention="Dùng bẫy ánh sáng, kiểm soát nước.",
        class_id=16,
        image_path="Parapoynx_stagnalis_1.jpg"
    ),
    SpeciesCreate(
        name_en="Scarabaeus sacer",
        name_vi="Bọ hung",
        description="Bọ hung là loài côn trùng lăn phân, có ý nghĩa văn hóa trong nhiều nền văn minh cổ đại như Ai Cập.",
        harm="Không gây hại.",
        benefit="Phân hủy chất thải động vật, tái tạo đất.",
        prevention="Không cần thiết.",
        class_id=17,
        image_path="Scarabaeus_sacer_10.jpg"
    ),
    SpeciesCreate(
        name_en="Scolopendra subspinipes",
        name_vi="Rết",
        description="Rết là loài săn mồi với nhiều chân, có nọc độc để hạ gục con mồi, thường sống ở nơi ẩm ướt.",
        harm="Cắn gây đau, hiếm khi nguy hiểm nếu được xử lý kịp thời.",
        benefit="Kiểm soát côn trùng nhỏ trong tự nhiên.",
        prevention="Tránh nơi ẩm ướt, dùng bẫy hoặc thuốc diệt.",
        class_id=18,
        image_path="Scolopendra_subspinipes_1.jpg"
    ),
    SpeciesCreate(
        name_en="Vespula vulgaris",
        name_vi="Ong bắp cày",
        description="Ong bắp cày sống thành đàn, có nọc độc mạnh, thường xây tổ ở nơi cao hoặc dưới đất.",
        harm="Cắn gây đau, nguy hiểm cho người dị ứng nếu bị đốt nhiều.",
        benefit="Kiểm soát sâu bọ và côn trùng khác.",
        prevention="Tránh gần tổ, dùng thuốc diệt hoặc gọi chuyên gia.",
        class_id=19,
        image_path="Vespula_vulgaris_2.jpg"
    ),
]

# === THÊM 2 TÀI KHOẢN: ADMIN & USER ===
db: Session = next(get_db())

# Kiểm tra xem đã có tài khoản chưa
existing_admin = db.query(Account).filter(
    Account.email == "admin@insect.com").first()
existing_user = db.query(Account).filter(
    Account.email == "user@insect.com").first()

if not existing_admin:
    # Tạo tài khoản Admin
    admin_account = Account(
        username="admin",
        email="admin@insect.com",
        hashed_password=hash_password("Admin@123"),
        is_active=True,
        is_verified=True,
        role="admin"
    )
    db.add(admin_account)
    db.commit()
    db.refresh(admin_account)

    # Tạo profile cho admin
    admin_profile = UserProfile(
        account_id=admin_account.id,
        full_name="Quản trị viên hệ thống",
        avatar_url="public/avatars/admin.jpg",
        phone_number="0901234567",
        date_of_birth=date(1990, 1, 1),
        address="Hà Nội, Việt Nam"
    )
    db.add(admin_profile)

if not existing_user:
    # Tạo tài khoản User
    user_account = Account(
        username="testuser",
        email="user@insect.com",
        hashed_password=hash_password("User@123"),
        is_active=True,
        is_verified=True,
        role="user"
    )
    db.add(user_account)
    db.commit()
    db.refresh(user_account)

    # Tạo profile cho user
    user_profile = UserProfile(
        account_id=user_account.id,
        full_name="Người dùng thử nghiệm",
        avatar_url="public/avatars/profile.jpg",
        phone_number="0987654321",
        date_of_birth=date(1995, 5, 15),
        address="TP. Hồ Chí Minh, Việt Nam"
    )
    db.add(user_profile)

db.commit()

# === THÊM MÔ HÌNH & LOÀI ===
# Trong seed_data.py - SỬA ĐƯỜNG DẪN MODEL
model_paths = [
    r"src\ml\insect_20_yolo12n\weights\best.pt",
    r"src\ml\insect_20_yolo12m\weights\best.pt"
]

for i, model_path in enumerate(model_paths):
    db: Session = next(get_db())

    # Lấy đúng tên thư mục chứa weights (insect_20_yolo12n, insect_20_yolo12m)
    model_name = Path(model_path).parent.parent.name
    print(f"[MODEL] Checking: {model_name}")

    # Kiểm tra model đã tồn tại chưa
    existing_model = db.query(ModelRegistry).filter(
        ModelRegistry.name == model_name).first()
    if existing_model:
        print(
            f"[SKIP] Model '{model_name}' already exists. ID: {existing_model.id}")
        continue

    # Thêm model mới
    print(f"[ADD] Adding model: {model_name}")
    model = ModelRegistry(
        name=model_name,
        version="v12",
        description="YOLOv12 model for 20 insect species",
        file_path=model_path,
        is_active=(model_name == "insect_20_yolo12m")
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    print(f"[OK] Model added: {model.id}")

    # Thêm 20 loài cho model này (luôn thêm, không kiểm tra i == 0)
    print(
        f"[SPECIES] Adding {len(species_data)} species for model {model.id}...")
    for species in species_data:
        species_dict = species.model_dump(exclude_unset=True)
        species_dict["model_id"] = model.id
        db_species = Species(**species_dict)
        db.add(db_species)
    db.commit()
    print(f"[OK] 20 species added for model {model.id}")

print("Seed data added successfully! (2 models + 40 species)")

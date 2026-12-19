"""
CẤU HÌNH CỦA BACKEND

- Thông tin bí mật (chuỗi kết nối database, khóa ký token) đọc từ file backend/.env
- Các quy định về thời gian điểm danh viết thẳng ở đây cho dễ đọc, dễ sửa.
"""
import os
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

# Thư mục backend/  (file này nằm ở backend/app/config.py nên phải lùi lên 2 cấp)
BACKEND_DIR = Path(__file__).resolve().parent.parent

# Thư mục gốc của project (hustattend/)
PROJECT_DIR = BACKEND_DIR.parent

# Đọc các biến trong file .env vào biến môi trường
load_dotenv(BACKEND_DIR / ".env")

# ---------------- Database ----------------
# Dạng: postgresql+psycopg2://<user>:<mật khẩu>@<máy chủ>:<cổng>/<tên database>
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/hustattend")

# ---------------- Đăng nhập ----------------
# Khóa bí mật dùng để ký token. Ai biết khóa này sẽ tự tạo được token giả, nên phải giữ kín.
SECRET_KEY = os.getenv("SECRET_KEY", "khoa-bi-mat-chi-dung-khi-chay-thu")
TOKEN_EXPIRE_MINUTES = 480  # token hết hạn sau 8 tiếng, phải đăng nhập lại

# Địa chỉ trang web frontend (để cho phép trình duyệt gọi API, xem CORS trong main.py)
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# ---------------- Thời gian ----------------
# Mọi giờ học đều tính theo giờ Việt Nam
VN_TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")

# Check-in: mở trước giờ vào học 10 phút, đóng sau giờ vào học 10 phút.
# Check-in sau giờ vào học (trong 10 phút kéo dài) thì tính là ĐI MUỘN.
CHECKIN_OPEN_BEFORE_START = 10  # phút
CHECKIN_CLOSE_AFTER_START = 10  # phút

# Check-out (và mã QR): mở trước giờ tan học 5 phút, đóng sau giờ tan học 5 phút.
CHECKOUT_OPEN_BEFORE_END = 5  # phút
CHECKOUT_CLOSE_AFTER_END = 5  # phút

# Mã QR chỉ hiện 20 giây sau khi giảng viên bấm mở, và mỗi buổi học chỉ được mở 1 lần.
QR_LIFETIME_SECONDS = 20

# ---------------- Ảnh ----------------
# Thư mục hustattend/image/ chứa ảnh sinh viên (image/students) và ảnh minh chứng xin nghỉ (image/evidence)
IMAGE_DIR = PROJECT_DIR / "image"

# Ảnh minh chứng xin nghỉ gửi từ app tối đa 5 MB
MAX_EVIDENCE_BYTES = 5 * 1024 * 1024

# ---------------- Nhận diện khuôn mặt (app Android) ----------------
# Mô hình MobileFaceNet (bản TFLite của Qualcomm). App Android dùng ĐÚNG file này (chép vào app/src/main/assets).
FACE_MODEL_FILE = PROJECT_DIR / "mobile_facenet-tflite-float" / "face_recognizer.tflite"

# Bộ dò khuôn mặt YuNet của OpenCV, chỉ dùng trong script build_face_vectors.py để tìm 5 điểm mốc khuôn mặt trên ảnh gốc
FACE_DETECTOR_FILE = BACKEND_DIR / "face_models" / "face_detection_yunet_2023mar.onnx"

# Độ giống tối thiểu (cosine similarity, từ -1 đến 1) giữa khuôn mặt chụp trên điện thoại và vector gốc
# để coi là cùng 1 người. Thử với ảnh thật: cùng 1 người khoảng 0.65 - 0.80, 2 người khác nhau dưới 0.30.
# App Android lấy con số này từ API /api/student/me, nên chỉ cần sửa ở đây.
FACE_MATCH_THRESHOLD = 0.6

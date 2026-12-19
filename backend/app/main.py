"""
ĐIỂM KHỞI ĐỘNG CỦA BACKEND

Chạy:  uvicorn app.main:app --reload
Xem tài liệu API tự sinh tại: http://localhost:8000/docs
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import FRONTEND_URL, IMAGE_DIR
from app.routers import auth, lessons, student_app, students, timetable

app = FastAPI(title="HUSTAttend - API cho trang web giảng viên và app Android của sinh viên")

# CORS: cho phép trang web ở địa chỉ FRONTEND_URL gọi API của backend.
# (Trình duyệt mặc định chặn 1 trang web gọi API sang địa chỉ khác.)
# App Android không phải trình duyệt nên không bị CORS chặn, không cần thêm gì ở đây.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_URL],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gắn các nhóm API (mỗi file trong thư mục routers là 1 nhóm)
app.include_router(auth.router)
app.include_router(timetable.router)
app.include_router(lessons.router)
app.include_router(students.router)
app.include_router(student_app.router)  # API cho app Android của sinh viên

# Phục vụ file ảnh: file image/students/20210001.jpg sẽ xem được ở http://localhost:8000/images/students/20210001.jpg
IMAGE_DIR.mkdir(exist_ok=True)
app.mount("/images", StaticFiles(directory=IMAGE_DIR), name="images")


@app.get("/api/health")
def health_check():
    """API kiểm tra backend còn sống không."""
    return {"status": "ok"}

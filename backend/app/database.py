"""
KẾT NỐI DATABASE (PostgreSQL) BẰNG SQLAlchemy
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import DATABASE_URL

# engine: "đường ống" nối chương trình Python với PostgreSQL
engine = create_engine(DATABASE_URL)

# SessionLocal: mỗi lần gọi SessionLocal() ta được 1 "phiên làm việc" với database.
# Mọi thao tác thêm / sửa / xóa đều đi qua phiên này, rồi db.commit() để lưu lại.
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# Base: lớp cha của tất cả các bảng trong models.py
Base = declarative_base()


def get_db():
    """Mở 1 phiên database cho mỗi request, xử lý xong request thì đóng lại.

    FastAPI gọi hàm này khi thấy tham số `db: Session = Depends(get_db)`.
    Từ khóa `yield` giúp chạy được đoạn `finally` (đóng phiên) SAU KHI request xử lý xong.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

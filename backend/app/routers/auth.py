"""
API ĐĂNG NHẬP

    POST /api/auth/login   đăng nhập, trả về token
    GET  /api/auth/me      thông tin người đang đăng nhập

Đăng xuất không cần API: frontend chỉ việc xóa token đã lưu là xong.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import LoginResponse, MeResponse
from app.security import WEB_ROLES, check_password, create_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Đăng nhập"])


@router.post("/login", response_model=LoginResponse)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Đăng nhập bằng mã cán bộ và mật khẩu (mặc định là số CCCD 12 chữ số).

    Frontend gửi lên dạng form có 2 trường `username` và `password`.
    """
    username = form.username.strip().upper()
    user = db.query(User).filter(User.username == username).first()

    if user is None or not check_password(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Sai mã cán bộ hoặc mật khẩu")
    if not user.is_active:
        raise HTTPException(status_code=401, detail="Tài khoản đã bị khóa")
    if user.role not in WEB_ROLES:
        raise HTTPException(status_code=403, detail="Trang web này chỉ dành cho giảng viên")

    return LoginResponse(access_token=create_token(user.id))


@router.get("/me", response_model=MeResponse)
def get_me(current_user: User = Depends(get_current_user)):
    instructor = current_user.instructor
    return MeResponse(
        username=current_user.username,
        full_name=instructor.full_name,
        academic_title=instructor.academic_title,
        gender=instructor.gender,
        date_of_birth=instructor.date_of_birth,
        phone=instructor.phone,
        email=instructor.email,
        department=instructor.department,
        is_admin=current_user.is_admin,
    )

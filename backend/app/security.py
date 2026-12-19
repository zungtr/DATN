"""
BẢO MẬT VÀ PHÂN QUYỀN

1. Băm mật khẩu bằng bcrypt (database chỉ lưu bản băm, không lưu mật khẩu gốc).
2. Tạo và đọc token JWT ("giấy thông hành" frontend nhận được sau khi đăng nhập).
3. get_current_user: lấy ra người đang đăng nhập từ token gửi kèm mỗi request.
4. get_schedule_for_user: lấy 1 lớp học và kiểm tra người dùng có quyền xem lớp đó không.
5. get_current_student: giống get_current_user nhưng dành cho app Android của sinh viên.
6. "Vé check-out": token nhỏ chứng minh sinh viên đã quét đúng mã QR trong 20 giây.

Quy tắc phân quyền của trang web:
    - Chỉ tài khoản INSTRUCTOR (giảng viên) và ADMIN được đăng nhập.
    - Giảng viên chỉ xem được các lớp mình dạy.
    - Admin xem được tất cả các lớp.
Quy tắc của app Android:
    - Chỉ tài khoản STUDENT được đăng nhập, và chỉ xem được các lớp mình học.
"""
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.config import SECRET_KEY, TOKEN_EXPIRE_MINUTES
from app.database import get_db
from app.models import ClassSchedule, User

# Các vai trò được phép dùng trang web
WEB_ROLES = ["INSTRUCTOR", "ADMIN"]


# ---------------- Mật khẩu ----------------
def hash_password(password):
    """Băm mật khẩu. Mỗi lần băm cho ra kết quả khác nhau vì bcrypt tự trộn thêm "muối" (salt) ngẫu nhiên."""
    hashed = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def check_password(password, password_hash):
    """So sánh mật khẩu người dùng nhập với bản băm trong database."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


# ---------------- Token ----------------
def create_token(user_id):
    """Tạo token chứa id người dùng và thời điểm hết hạn, được ký bằng SECRET_KEY."""
    expire_time = datetime.now(timezone.utc) + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
    data = {"sub": str(user_id), "exp": expire_time}
    return jwt.encode(data, SECRET_KEY, algorithm="HS256")


def read_token(token):
    """Đọc token. Trả về user_id nếu token đúng, trả về None nếu token sai chữ ký hoặc đã hết hạn."""
    try:
        data = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        # Vé check-out (có trường "purpose") cũng là JWT ký bằng cùng khóa, không được dùng thay token đăng nhập
        if "purpose" in data:
            return None
        return uuid.UUID(data["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None


# Cho FastAPI biết token được gửi trong header "Authorization: Bearer <token>"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """Lấy người đang đăng nhập. Các API cần đăng nhập chỉ việc thêm tham số:
        current_user: User = Depends(get_current_user)
    """
    user_id = read_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại")

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Tài khoản không tồn tại hoặc đã bị khóa")
    if user.role not in WEB_ROLES:
        raise HTTPException(status_code=403, detail="Trang web này chỉ dành cho giảng viên")
    return user


# ---------------- Phân quyền theo lớp học ----------------
def get_schedule_for_user(db, user, class_code):
    """Lấy lớp học theo mã lớp. Báo lỗi nếu không có lớp đó, hoặc giảng viên không dạy lớp đó."""
    schedule = db.get(ClassSchedule, class_code)
    if schedule is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học")

    if not user.is_admin:
        if user.instructor is None or schedule.instructor_id != user.instructor.id:
            raise HTTPException(status_code=403, detail="Bạn không phụ trách lớp học này")
    return schedule


# =====================================================================
# DÀNH CHO APP ANDROID CỦA SINH VIÊN
# =====================================================================
# App Android đăng nhập ở /api/student/login (dòng tokenUrl chỉ để trang /docs biết chỗ đăng nhập thử)
student_oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/student/login")


def get_current_student(token: str = Depends(student_oauth2_scheme), db: Session = Depends(get_db)):
    """Lấy hồ sơ SINH VIÊN đang đăng nhập (đối tượng Student, không phải User).
    Các API của app Android chỉ việc thêm tham số:
        student: Student = Depends(get_current_student)
    """
    user_id = read_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại")

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Tài khoản không tồn tại hoặc đã bị khóa")
    if user.role != "STUDENT" or user.student is None:
        raise HTTPException(status_code=403, detail="Chức năng này chỉ dành cho sinh viên")
    return user.student


def create_checkout_ticket(student_id, class_code, lesson_date, expire_time):
    """Tạo "vé check-out" sau khi sinh viên quét đúng mã QR.

    Vì sao cần vé? Mã QR chỉ sống 20 giây, nhưng sau khi quét sinh viên còn phải nhập MSSV, lấy vị trí,
    chụp khuôn mặt (có thể mất 1 phút). Vé này là bằng chứng "sinh viên này đã quét đúng mã khi mã còn hạn",
    có hạn dùng đến hết khung giờ check-out. Vé được ký bằng SECRET_KEY nên app không tự làm giả được,
    và vì thông tin nằm sẵn trong vé nên KHÔNG cần thêm cột nào vào database.
    """
    data = {
        "purpose": "checkout",
        "sub": str(student_id),
        "class_code": class_code,
        "lesson_date": lesson_date.isoformat(),
        "exp": expire_time,
    }
    return jwt.encode(data, SECRET_KEY, algorithm="HS256")


def is_valid_checkout_ticket(ticket, student_id, class_code, lesson_date):
    """Kiểm tra vé check-out: đúng chữ ký, chưa hết hạn, đúng sinh viên và đúng buổi học."""
    try:
        data = jwt.decode(ticket, SECRET_KEY, algorithms=["HS256"])
    except jwt.PyJWTError:
        return False

    if data.get("purpose") != "checkout":
        return False
    if data.get("sub") != str(student_id):
        return False
    if data.get("class_code") != class_code:
        return False
    if data.get("lesson_date") != lesson_date.isoformat():
        return False
    return True

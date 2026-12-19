"""
CHUẨN BỊ CHO TEST (pytest tự đọc file này trước khi chạy các file test_*.py)

Test chạy trên database RIÊNG (TEST_DATABASE_URL trong file .env), database này bị xóa sạch mỗi lần chạy.
Chạy test (trong thư mục backend):   pytest
"""
import os
from datetime import datetime, time, timedelta
from pathlib import Path

from dotenv import dotenv_values

# Phải đổi DATABASE_URL sang database test TRƯỚC KHI import app (vì app đọc DATABASE_URL lúc import)
env = dotenv_values(Path(__file__).resolve().parent.parent / ".env")
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or env["TEST_DATABASE_URL"]

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.config import VN_TIMEZONE  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import (  # noqa: E402
    Attendance, ClassSchedule, Classroom, Course, Enrollment, Instructor, Student, Term, User,
)
from app.security import hash_password  # noqa: E402

# Mật khẩu của các tài khoản dùng trong test
PASSWORDS = {"GV_A": "111111111111", "GV_B": "222222222222", "ADMIN": "999999999999", "SV1": "000000000001"}


@pytest.fixture()
def db():
    """Xóa sạch database test, tạo lại bảng, rồi đưa cho test 1 phiên làm việc."""
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    Base.metadata.create_all(engine)
    session = SessionLocal()
    yield session
    session.close()


@pytest.fixture()
def client():
    return TestClient(app)


def login(client, username):
    """Đăng nhập và trả về header chứa token để gửi kèm các request sau."""
    response = client.post("/api/auth/login", data={"username": username, "password": PASSWORDS[username]})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def make_instructor(db, code, role):
    user = User(username=code, password_hash=hash_password(PASSWORDS[code]), role=role)
    instructor = Instructor(
        user=user, instructor_code=code, full_name="Giảng viên " + code, gender="Nam",
        date_of_birth=datetime(1985, 1, 1).date(), citizen_id=PASSWORDS[code], phone="0900000000",
        email=code.lower() + "@example.edu.vn", department="Khoa Điện tử", academic_title="TS.",
    )
    db.add(instructor)
    return instructor


def make_student(db, number):
    code = "SV" + str(number)
    password = PASSWORDS.get(code, "00000000000" + str(number))
    user = User(username=code, password_hash=hash_password(password), role="STUDENT")
    student = Student(
        user=user, student_code="2021000" + str(number), full_name="Sinh viên " + str(number), gender="Nam",
        date_of_birth=datetime(2003, 1, 1).date(), citizen_id=password, phone="0911000000",
        school_email="sv" + str(number) + "@sis.example.edu.vn", personal_email=None,
        training_unit="Trường Điện - Điện tử", education_program="Kỹ sư chính quy", major="Điện tử",
        training_class="ĐTVT.01-K66", cohort="K66", photo_file=None,
    )
    db.add(student)
    return student


class TestData:
    """Chứa các đối tượng tạo sẵn để các test dùng chung."""


@pytest.fixture()
def data(db):
    """Dữ liệu mẫu cho test:

    - GV_A dạy lớp A (sinh viên 1, 2, 3). Lớp A học vào thứ của HÔM NAY,
      vào học cách đây 60 phút, tan học sau 3 phút nữa -> đang trong khung giờ mở QR.
    - GV_B dạy lớp B (sinh viên 3, 4) vào 1 thứ khác.
    - ADMIN thấy tất cả.
    """
    now_vn = datetime.now(VN_TIMEZONE)
    start = now_vn - timedelta(minutes=60)
    end = now_vn + timedelta(minutes=3)
    if start.date() != now_vn.date() or end.date() != now_vn.date():
        pytest.skip("Đang gần nửa đêm, giờ học bị vắt qua 2 ngày")

    today = now_vn.date()
    # Kỳ học bắt đầu từ thứ Hai cách đây 3 tuần -> hôm nay nằm ở tuần 4
    term_start = today - timedelta(days=today.isoweekday() - 1) - timedelta(weeks=3)
    term = Term(code="20261", name="Kỳ test", start_date=term_start, total_weeks=10)
    db.add(term)
    db.add(Course(course_code="ET3260", course_name="Kỹ thuật phần mềm ứng dụng", credits=3))
    db.add(Classroom(room_code="D9-301", building="D9", latitude=21.004, longitude=105.843, radius_m=300))

    gv_a = make_instructor(db, "GV_A", "INSTRUCTOR")
    gv_b = make_instructor(db, "GV_B", "INSTRUCTOR")
    make_instructor(db, "ADMIN", "ADMIN")
    students = [make_student(db, 1), make_student(db, 2), make_student(db, 3), make_student(db, 4)]
    db.flush()

    class_a = ClassSchedule(
        term_code="20261", class_code="100001", course_code="ET3260", instructor_id=gv_a.id, room_code="D9-301",
        class_type="LT", weekday=today.isoweekday(), start_time=start.time().replace(second=0, microsecond=0),
        end_time=end.time().replace(second=0, microsecond=0),
    )
    other_weekday = today.isoweekday() % 7 + 1
    class_b = ClassSchedule(
        term_code="20261", class_code="100002", course_code="ET3260", instructor_id=gv_b.id, room_code="D9-301",
        class_type="BT", weekday=other_weekday, start_time=time(6, 45), end_time=time(10, 5),
    )
    db.add_all([class_a, class_b])
    db.flush()

    for student in students[0:3]:
        db.add(Enrollment(class_code=class_a.class_code, student_id=student.id))
    for student in students[2:4]:
        db.add(Enrollment(class_code=class_b.class_code, student_id=student.id))

    # Buổi tuần trước của lớp A: sinh viên 1 có mặt (check-in và check-out đầy đủ),
    # sinh viên 2 và 3 không có bản ghi (-> vắng)
    last_week = today - timedelta(weeks=1)
    db.add(Attendance(
        class_code=class_a.class_code, student_id=students[0].id, lesson_date=last_week, status="PRESENT",
        check_in_time=datetime.combine(last_week, time(6, 40), tzinfo=VN_TIMEZONE),
        check_out_time=datetime.combine(last_week, class_a.end_time, tzinfo=VN_TIMEZONE),
        recorded_at=datetime.combine(last_week, time(6, 40), tzinfo=VN_TIMEZONE),
    ))
    db.commit()

    result = TestData()
    result.term = term
    result.class_a = class_a
    result.class_b = class_b
    result.students = students
    result.today = today
    result.last_week = last_week
    result.next_week = today + timedelta(weeks=1)
    return result

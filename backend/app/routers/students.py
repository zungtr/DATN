"""
API SINH VIÊN

    GET /api/students/{student_id}   hồ sơ đầy đủ của 1 sinh viên

Giảng viên chỉ xem được sinh viên đang học ít nhất 1 lớp của mình. Admin xem được tất cả.
Trang web chỉ XEM hồ sơ sinh viên, không sửa, vì đây là dữ liệu gốc của trường.
"""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import IMAGE_DIR
from app.database import get_db
from app.models import ClassSchedule, Enrollment, Student, User
from app.schemas import StudentResponse
from app.security import get_current_user

router = APIRouter(prefix="/api/students", tags=["Sinh viên"])


@router.get("/{student_id}", response_model=StudentResponse)
def get_student(student_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    student = db.get(Student, student_id)
    if student is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy sinh viên")

    # Giảng viên: kiểm tra sinh viên này có học lớp nào của mình không
    if not current_user.is_admin:
        number_of_my_classes = (
            db.query(Enrollment)
            .join(ClassSchedule)
            .filter(Enrollment.student_id == student.id, ClassSchedule.instructor_id == current_user.instructor.id)
            .count()
        )
        if number_of_my_classes == 0:
            raise HTTPException(status_code=403, detail="Sinh viên này không học lớp nào của bạn")

    return build_student_response(student)


def get_photo_url(student):
    """Đường dẫn ảnh sinh viên. Ảnh nằm ở thư mục image/students, được backend phục vụ ở /images/students/...
    Trả về None nếu chưa có file ảnh."""
    if student.photo_file and (IMAGE_DIR / "students" / student.photo_file).is_file():
        return "/images/students/" + student.photo_file
    return None


def build_student_response(student):
    """Hồ sơ sinh viên trả về cho trang web (và app Android, xem routers/student_app.py)."""
    return StudentResponse(
        id=student.id,
        student_code=student.student_code,
        full_name=student.full_name,
        gender=student.gender,
        date_of_birth=student.date_of_birth,
        phone=student.phone,
        school_email=student.school_email,
        personal_email=student.personal_email,
        training_unit=student.training_unit,
        education_program=student.education_program,
        major=student.major,
        training_class=student.training_class,
        cohort=student.cohort,
        photo_url=get_photo_url(student),
    )

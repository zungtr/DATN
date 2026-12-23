"""
API THỜI KHÓA BIỂU

    GET /api/terms                      danh sách kỳ học
    GET /api/timetable?term_code=20261  các lớp và tất cả buổi học của 1 kỳ

Giảng viên chỉ thấy lớp mình dạy, admin thấy tất cả các lớp.
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.lesson_utils import (
    build_class_response,
    build_lesson_response,
    get_display_status,
    get_lesson_date,
    get_now,
    get_term_end_date,
    get_today,
    get_week_number,
    is_checkin_finished,
    is_checkout_finished,
)
from app.models import Attendance, CheckoutQrCode, ClassSchedule, Term, User
from app.schemas import TermResponse, TimetableResponse
from app.security import get_current_user

router = APIRouter(prefix="/api", tags=["Thời khóa biểu"])


def get_visible_terms(db, user):
    """Các kỳ học người dùng được xem, kỳ mới nhất xếp trước.
    Admin: tất cả các kỳ. Giảng viên: những kỳ có lớp mình dạy."""
    query = db.query(Term)
    if not user.is_admin:
        rows = db.query(ClassSchedule.term_code).filter(ClassSchedule.instructor_id == user.instructor.id).all()
        my_term_codes = [row.term_code for row in rows]
        query = query.filter(Term.code.in_(my_term_codes))
    return query.order_by(Term.code.desc()).all()


def build_term_response(term):
    today = get_today()
    end_date = get_term_end_date(term)
    return TermResponse(
        code=term.code,
        name=term.name,
        start_date=term.start_date,
        end_date=end_date,
        total_weeks=term.total_weeks,
        is_current=term.start_date <= today <= end_date,
    )


@router.get("/terms", response_model=list[TermResponse])
def get_terms(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    terms = get_visible_terms(db, current_user)
    result = []
    for term in terms:
        result.append(build_term_response(term))
    return result


@router.get("/timetable", response_model=TimetableResponse)
def get_timetable(
    term_code: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Trả về các lớp và TẤT CẢ buổi học (mọi tuần) của 1 kỳ.
    Không truyền term_code thì lấy kỳ đang diễn ra (nếu không có thì lấy kỳ mới nhất)."""
    terms = get_visible_terms(db, current_user)
    if len(terms) == 0:
        return TimetableResponse(term=None, current_week=None, server_time=get_now(), classes=[], lessons=[])

    # 1. Chọn kỳ học
    term = None
    if term_code is None:
        today = get_today()
        for t in terms:
            if t.start_date <= today <= get_term_end_date(t):
                term = t
        if term is None:
            term = terms[0]
    else:
        for t in terms:
            if t.code == term_code:
                term = t
        if term is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy kỳ học " + term_code)

    # 2. Lấy các lớp của kỳ đó
    query = db.query(ClassSchedule).filter(ClassSchedule.term_code == term.code)
    if not current_user.is_admin:
        query = query.filter(ClassSchedule.instructor_id == current_user.instructor.id)
    schedules = query.order_by(ClassSchedule.class_code).all()
    class_codes = [schedule.class_code for schedule in schedules]

    # 3. Lấy điểm danh của các lớp đó, gom lại theo từng buổi học.
    #    Khóa của dict là (id lớp, ngày học), giá trị là danh sách bản ghi điểm danh.
    attendances_by_lesson = {}
    attendances = db.query(Attendance).filter(Attendance.class_code.in_(class_codes)).all()
    for attendance in attendances:
        key = (attendance.class_code, attendance.lesson_date)
        if key not in attendances_by_lesson:
            attendances_by_lesson[key] = []
        attendances_by_lesson[key].append(attendance)

    # 4. Lấy các mã QR đã mở, cũng gom theo từng buổi học
    qr_by_lesson = {}
    qr_codes = db.query(CheckoutQrCode).filter(CheckoutQrCode.class_code.in_(class_codes)).all()
    for qr_code in qr_codes:
        qr_by_lesson[(qr_code.class_code, qr_code.lesson_date)] = qr_code

    # 5. Tạo danh sách lớp và danh sách buổi học (mỗi lớp có total_weeks buổi)
    classes = []
    lessons = []
    for schedule in schedules:
        classes.append(build_class_response(schedule))
        for week in range(1, term.total_weeks + 1):
            lesson_date = get_lesson_date(term, schedule, week)
            key = (schedule.class_code, lesson_date)
            # Đổi từng bản ghi thành trạng thái hiển thị (đã check-in, vắng vì không check-out...)
            status_list = []
            qr_code = qr_by_lesson.get(key)
            checkout_finished = is_checkout_finished(schedule, lesson_date, qr_code)
            checkin_finished = is_checkin_finished(schedule, lesson_date)
            for attendance in attendances_by_lesson.get(key, []):
                status_list.append(get_display_status(attendance, checkout_finished, checkin_finished))
            lessons.append(build_lesson_response(term, schedule, week, status_list, qr_code))

    # Tuần hiện tại (None nếu hôm nay không nằm trong kỳ đang xem)
    term_response = build_term_response(term)
    current_week = None
    if term_response.is_current:
        current_week = get_week_number(term, get_today())

    return TimetableResponse(
        term=term_response,
        current_week=current_week,
        server_time=get_now(),
        classes=classes,
        lessons=lessons,
    )

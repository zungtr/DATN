"""
API BUỔI HỌC

Một buổi học được xác định bằng mã lớp (class_code) và ngày học (lesson_date), vd:
    /api/lessons/158201/2026-11-16

    GET  /api/lessons/{class_code}/{lesson_date}             chi tiết buổi học + danh sách sinh viên
    PUT  /api/lessons/{class_code}/{lesson_date}/attendance  sửa kết quả điểm danh
    POST /api/lessons/{class_code}/{lesson_date}/qr          mở mã QR check-out
"""
import secrets
from datetime import date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import QR_LIFETIME_SECONDS, VN_TIMEZONE
from app.database import get_db
from app.lesson_utils import (
    STATUS_NAMES,
    add_status_to_count,
    build_lesson_response,
    format_time_vn,
    get_checkout_window,
    get_display_status,
    get_lesson_date,
    get_now,
    get_week_number,
    is_checkin_finished,
    is_checkout_finished,
    is_real_lesson,
)
from app.models import Attendance, AttendanceHistory, CheckoutQrCode, User
from app.schemas import (
    AttendanceInfo,
    LessonDetailResponse,
    LessonStudentRow,
    QrResponse,
    StatusCount,
    StatusHistoryItem,
    UpdateAttendanceRequest,
)
from app.security import get_current_user, get_schedule_for_user

router = APIRouter(prefix="/api/lessons", tags=["Buổi học"])


def check_lesson_exists(schedule, lesson_date):
    """Báo lỗi 404 nếu ngày lesson_date không phải là 1 buổi học của lớp này."""
    if not is_real_lesson(schedule.term, schedule, lesson_date):
        raise HTTPException(status_code=404, detail="Lớp " + schedule.class_code + " không có buổi học vào ngày này")


def build_attendance_info(attendance):
    """Chi tiết 1 bản ghi điểm danh (hiện trong ô nhỏ khi bấm vào biểu tượng trạng thái)."""
    updated_by_name = None
    if attendance.updated_by is not None and attendance.updated_by.instructor is not None:
        updated_by_name = attendance.updated_by.instructor.full_name

    return AttendanceInfo(
        status=attendance.status,
        recorded_at=attendance.recorded_at,
        check_in_time=attendance.check_in_time,
        check_out_time=attendance.check_out_time,
        leave_reason=attendance.leave_reason,
        leave_evidence_url=attendance.leave_evidence,
        updated_by_name=updated_by_name,
    )


def build_lesson_detail(db, user, schedule, lesson_date):
    """Tạo dữ liệu cho popup chi tiết buổi học."""
    term = schedule.term
    week = get_week_number(term, lesson_date)

    # 1. Danh sách sinh viên của lớp, sắp xếp theo mã số sinh viên
    students = []
    for enrollment in schedule.enrollments:
        students.append(enrollment.student)
    students.sort(key=lambda student: student.student_code)

    # 2. Ngày học của các buổi từ tuần 1 đến buổi đang xem
    dates_so_far = []
    for w in range(1, week + 1):
        dates_so_far.append(get_lesson_date(term, schedule, w))

    # 3. Điểm danh của lớp từ đầu kỳ đến buổi đang xem.
    #    Cho vào dict với khóa (id sinh viên, ngày học) để tra cứu cho nhanh.
    attendance_rows = (
        db.query(Attendance)
        .filter(Attendance.class_code == schedule.class_code, Attendance.lesson_date <= lesson_date)
        .all()
    )
    attendance_dict = {}
    for attendance in attendance_rows:
        attendance_dict[(attendance.student_id, attendance.lesson_date)] = attendance

    #    Mã QR các buổi đã mở, khóa là ngày học (để biết buổi nào đã hết thời gian check-out)
    qr_rows = (
        db.query(CheckoutQrCode)
        .filter(CheckoutQrCode.class_code == schedule.class_code, CheckoutQrCode.lesson_date <= lesson_date)
        .all()
    )
    qr_dict = {}
    for qr_row in qr_rows:
        qr_dict[qr_row.lesson_date] = qr_row

    #    Mỗi buổi đã hết thời gian check-in / check-out chưa (True/False), khóa là ngày học
    finished_dict = {}
    checkin_finished_dict = {}
    for d in dates_so_far:
        finished_dict[d] = is_checkout_finished(schedule, d, qr_dict.get(d))
        checkin_finished_dict[d] = is_checkin_finished(schedule, d)

    # 4. Tạo từng dòng của bảng sinh viên
    rows = []
    status_list = []  # trạng thái đã có trong database của buổi đang xem (để đếm tổng)
    for student in students:
        attendance = attendance_dict.get((student.id, lesson_date))
        if attendance is not None:
            status_list.append(get_display_status(attendance, finished_dict[lesson_date], checkin_finished_dict[lesson_date]))

        # Cộng dồn số buổi theo từng trạng thái, từ tuần 1 đến buổi đang xem.
        # Đồng thời ghi lại kết quả của từng buổi vào history.
        totals = StatusCount()
        history = []
        for w, d in enumerate(dates_so_far, start=1):
            old_attendance = attendance_dict.get((student.id, d))
            old_status = get_display_status(old_attendance, finished_dict[d], checkin_finished_dict[d])
            if old_status is not None:
                add_status_to_count(totals, old_status)
                history.append(StatusHistoryItem(lesson_date=d, week=w, status=old_status))

        attendance_info = None
        if attendance is not None:
            attendance_info = build_attendance_info(attendance)

        rows.append(
            LessonStudentRow(
                student_id=student.id,
                student_code=student.student_code,
                full_name=student.full_name,
                status=get_display_status(attendance, finished_dict[lesson_date], checkin_finished_dict[lesson_date]),
                attendance=attendance_info,
                totals=totals,
                history=history,
            )
        )

    # 5. Thông tin chung của buổi học
    lesson = build_lesson_response(term, schedule, week, status_list, qr_dict.get(lesson_date))

    # 6. Chỉ sửa được điểm danh sau khi hết thời gian check-out
    can_edit = finished_dict[lesson_date]
    edit_message = None
    if not can_edit:
        edit_message = "Chưa hết thời gian check-out"

    return LessonDetailResponse(
        **lesson.model_dump(),  # chép toàn bộ các trường của LessonResponse sang
        lessons_so_far=len(dates_so_far),
        can_edit=can_edit,
        edit_message=edit_message,
        is_admin=user.is_admin,
        server_time=get_now(),
        students=rows,
    )


@router.get("/{class_code}/{lesson_date}", response_model=LessonDetailResponse)
def get_lesson_detail(
    class_code: str,
    lesson_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    schedule = get_schedule_for_user(db, current_user, class_code)
    check_lesson_exists(schedule, lesson_date)
    return build_lesson_detail(db, current_user, schedule, lesson_date)


def combine_with_lesson_date(lesson_date, time_value):
    """Ghép ngày học với giờ (vd 06:50) thành 1 thời điểm theo giờ Việt Nam. Không có giờ thì trả về None."""
    if time_value is None:
        return None
    return datetime.combine(lesson_date, time_value, tzinfo=VN_TIMEZONE)


@router.put("/{class_code}/{lesson_date}/attendance", response_model=LessonDetailResponse)
def update_attendance(
    class_code: str,
    lesson_date: date,
    request: UpdateAttendanceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Sửa kết quả điểm danh của 1 hoặc nhiều sinh viên trong buổi học.

    - Giảng viên (của lớp): chỉ sửa được trạng thái điểm danh.
    - Admin: sửa được trạng thái, giờ check-in, giờ check-out, lý do xin nghỉ.
    Mỗi thay đổi đều được ghi vào bảng attendance_histories.
    """
    schedule = get_schedule_for_user(db, current_user, class_code)
    check_lesson_exists(schedule, lesson_date)
    # Chỉ được sửa sau khi hết thời gian check-out (QR hết hiệu lực hoặc qua khung giờ check-out).
    # Trước đó sinh viên vẫn đang check-in/check-out, kết quả do backend tự tính.
    qr_code = (
        db.query(CheckoutQrCode)
        .filter(CheckoutQrCode.class_code == schedule.class_code, CheckoutQrCode.lesson_date == lesson_date)
        .first()
    )
    if not is_checkout_finished(schedule, lesson_date, qr_code):
        raise HTTPException(status_code=400, detail="Chỉ sửa được điểm danh sau khi hết thời gian check-out")

    # Id các sinh viên thuộc lớp này
    student_ids_in_class = []
    for enrollment in schedule.enrollments:
        student_ids_in_class.append(enrollment.student_id)

    now = get_now()

    for change in request.changes:
        if change.student_id not in student_ids_in_class:
            raise HTTPException(status_code=400, detail="Có sinh viên không thuộc lớp này")

        attendance = (
            db.query(Attendance)
            .filter(
                Attendance.class_code == schedule.class_code,
                Attendance.student_id == change.student_id,
                Attendance.lesson_date == lesson_date,
            )
            .first()
        )

        # old_status:   trạng thái đang lưu trong database (để ghi lịch sử). Chưa có bản ghi thì là None.
        # shown_status: trạng thái giảng viên đang nhìn thấy trên màn hình (vd đã check-in mà không
        #               check-out thì database vẫn là PRESENT nhưng màn hình hiện ABSENT).
        #               So sánh với cái này để biết giảng viên có đổi trạng thái hay không.
        old_status = None
        shown_status = None
        if attendance is not None:
            old_status = attendance.status
            shown_status = get_display_status(attendance, True, True)  # tới đây chắc chắn đã hết thời gian check-out

        # Chưa có bản ghi thì tạo mới
        if attendance is None:
            attendance = Attendance(
                class_code=schedule.class_code,
                student_id=change.student_id,
                lesson_date=lesson_date,
                status=change.status,
                recorded_at=now,
            )
            db.add(attendance)

        # Ghi lại từng thứ đã thay đổi, vd ["Trạng thái: Vắng không phép -> Có mặt"]
        descriptions = []

        # (a) Trạng thái: giảng viên và admin đều sửa được
        if shown_status != change.status:
            if shown_status is None:
                old_name = "Chưa có kết quả"
            else:
                old_name = STATUS_NAMES[shown_status]
            descriptions.append("Trạng thái: " + old_name + " -> " + STATUS_NAMES[change.status])
            attendance.status = change.status

        # (b) Giờ check-in, giờ check-out, lý do xin nghỉ: chỉ admin sửa được
        if current_user.is_admin:
            new_check_in = combine_with_lesson_date(lesson_date, change.check_in_time)
            if format_time_vn(attendance.check_in_time) != format_time_vn(new_check_in):
                descriptions.append(
                    "Giờ check-in: " + (format_time_vn(attendance.check_in_time) or "trống")
                    + " -> " + (format_time_vn(new_check_in) or "trống")
                )
                attendance.check_in_time = new_check_in

            new_check_out = combine_with_lesson_date(lesson_date, change.check_out_time)
            if format_time_vn(attendance.check_out_time) != format_time_vn(new_check_out):
                descriptions.append(
                    "Giờ check-out: " + (format_time_vn(attendance.check_out_time) or "trống")
                    + " -> " + (format_time_vn(new_check_out) or "trống")
                )
                attendance.check_out_time = new_check_out

            new_reason = (change.leave_reason or "").strip() or None
            if attendance.leave_reason != new_reason:
                descriptions.append("Lý do xin nghỉ: " + (new_reason or "trống"))
                attendance.leave_reason = new_reason

        # Không có gì thay đổi thì bỏ qua sinh viên này
        if len(descriptions) == 0:
            continue

        attendance.recorded_at = now
        attendance.updated_by_user_id = current_user.id
        db.flush()  # đẩy xuống database để bản ghi mới có id, dùng cho bảng lịch sử bên dưới

        history = AttendanceHistory(
            attendance_id=attendance.id,
            changed_by_user_id=current_user.id,
            changed_at=now,
            old_status=old_status,
            new_status=attendance.status,
            description="; ".join(descriptions),
        )
        db.add(history)

    db.commit()
    return build_lesson_detail(db, current_user, schedule, lesson_date)


@router.post("/{class_code}/{lesson_date}/qr", response_model=QrResponse)
def open_checkout_qr(
    class_code: str,
    lesson_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Giảng viên bấm "Mở QR" cuối buổi học.

    Quy định:
    - Chỉ mở được từ 5 phút trước đến 5 phút sau giờ tan học.
    - Mỗi buổi học chỉ có 1 mã QR, mã chỉ có hiệu lực 20 giây.
    - Nếu giảng viên lỡ đóng cửa sổ QR khi mã vẫn còn hạn thì được xem lại đúng mã đó.
    - Mã đã hết hạn thì không mở lại được. Sinh viên chưa quét kịp sẽ lên gặp giảng viên
      để giảng viên điểm danh trực tiếp (sửa tay trên web).
    """
    schedule = get_schedule_for_user(db, current_user, class_code)
    check_lesson_exists(schedule, lesson_date)

    now = get_now()
    open_time, close_time = get_checkout_window(schedule, lesson_date)
    if now < open_time or now > close_time:
        raise HTTPException(
            status_code=400,
            detail="Chỉ mở được QR từ " + format_time_vn(open_time) + " đến " + format_time_vn(close_time),
        )

    qr_code = (
        db.query(CheckoutQrCode)
        .filter(CheckoutQrCode.class_code == schedule.class_code, CheckoutQrCode.lesson_date == lesson_date)
        .first()
    )

    if qr_code is not None:
        if now < qr_code.expires_at:
            # Mã vẫn còn hạn: trả lại đúng mã cũ
            return QrResponse(
                code=qr_code.code,
                opened_at=qr_code.opened_at,
                expires_at=qr_code.expires_at,
                lifetime_seconds=QR_LIFETIME_SECONDS,
                server_time=now,
            )
        raise HTTPException(
            status_code=400,
            detail="Mã QR của buổi học này đã được mở lúc "
            + qr_code.opened_at.astimezone(VN_TIMEZONE).strftime("%H:%M:%S")
            + " và đã hết hạn. Mỗi buổi học chỉ được mở QR 1 lần, "
            + "sinh viên chưa quét kịp hãy gặp giảng viên để được điểm danh trực tiếp.",
        )

    # Tạo mã mới: 16 ký tự ngẫu nhiên. Mã chỉ sống 20 giây nên lưu thẳng vào database cho đơn giản.
    qr_code = CheckoutQrCode(
        class_code=schedule.class_code,
        lesson_date=lesson_date,
        code=secrets.token_hex(8),
        opened_by_user_id=current_user.id,
        opened_at=now,
        expires_at=now + timedelta(seconds=QR_LIFETIME_SECONDS),
    )
    db.add(qr_code)
    db.commit()

    return QrResponse(
        code=qr_code.code,
        opened_at=qr_code.opened_at,
        expires_at=qr_code.expires_at,
        lifetime_seconds=QR_LIFETIME_SECONDS,
        server_time=now,
    )

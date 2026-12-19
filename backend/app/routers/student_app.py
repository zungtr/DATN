"""
API CHO APP ANDROID CỦA SINH VIÊN

    POST /api/student/login                                      đăng nhập bằng MSSV + CCCD
    GET  /api/student/me                                         hồ sơ + vector khuôn mặt gốc
    GET  /api/student/terms                                      các kỳ học sinh viên có lớp
    GET  /api/student/timetable?term_code=20261                  các lớp và mọi buổi học trong kỳ
    GET  /api/student/lessons/{class_code}/{lesson_date}             1 buổi học
    POST /api/student/lessons/{class_code}/{lesson_date}/check-in    check-in
    POST /api/student/lessons/{class_code}/{lesson_date}/verify-qr   kiểm tra mã QR, nhận "vé check-out"
    POST /api/student/lessons/{class_code}/{lesson_date}/check-out   check-out
    POST   /api/student/lessons/{class_code}/{lesson_date}/leave     xin nghỉ có phép
    PUT    /api/student/lessons/{class_code}/{lesson_date}/leave     sửa lý do / ảnh minh chứng của đơn xin nghỉ
    DELETE /api/student/lessons/{class_code}/{lesson_date}/leave     hủy đơn xin nghỉ

Nguyên tắc: app Android chỉ là "giao diện". Mọi quy định (khung giờ, bán kính GPS, ngưỡng khuôn mặt,
mã QR...) đều được KIỂM TRA LẠI ở đây, vì app chạy trên điện thoại của sinh viên nên có thể bị sửa.

Quy tắc trạng thái (giống trang web, xem get_display_status trong lesson_utils.py):
    - Check-in: tạo bản ghi, status = PRESENT (trước giờ vào học) hoặc LATE (sau giờ vào học).
    - Check-out: CHỈ ghi thêm check_out_time, KHÔNG đổi status.
    - Xin nghỉ: tạo bản ghi status = EXCUSED. Sửa / hủy đơn: chỉ được trước giờ vào học và khi giảng viên,
      admin chưa sửa bản ghi đó. Hủy đơn = xóa bản ghi, buổi học trở lại "chưa điểm danh".
"""
import base64
import binascii
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.config import FACE_MATCH_THRESHOLD, IMAGE_DIR, MAX_EVIDENCE_BYTES
from app.database import get_db
from app.lesson_utils import (
    build_class_response,
    distance_in_meters,
    format_time_vn,
    get_checkin_status,
    get_checkin_window,
    get_checkout_window,
    get_display_status,
    get_instructor_name,
    get_lesson_date,
    get_lesson_end,
    get_lesson_start,
    get_now,
    get_term_end_date,
    get_today,
    get_week_number,
    is_checkout_finished,
)
from app.models import Attendance, CheckoutQrCode, ClassSchedule, Enrollment, Student, Term, User
from app.routers.lessons import check_lesson_exists
from app.routers.students import build_student_response
from app.routers.timetable import build_term_response
from app.schemas import (
    CheckInRequest,
    CheckOutRequest,
    LeaveRequest,
    LoginResponse,
    StudentLessonResponse,
    StudentMeResponse,
    StudentTimetableResponse,
    TermResponse,
    VerifyQrRequest,
    VerifyQrResponse,
)
from app.security import (
    check_password,
    create_checkout_ticket,
    create_token,
    get_current_student,
    is_valid_checkout_ticket,
)

router = APIRouter(prefix="/api/student", tags=["App Android của sinh viên"])


# =====================================================================
# CÁC HÀM DÙNG CHUNG
# =====================================================================
def get_my_schedule(db, student, class_code):
    """Lấy lớp học theo mã lớp. Báo lỗi nếu không có lớp đó, hoặc sinh viên không học lớp đó."""
    schedule = db.get(ClassSchedule, class_code)
    if schedule is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học")

    enrollment = (
        db.query(Enrollment)
        .filter(Enrollment.class_code == class_code, Enrollment.student_id == student.id)
        .first()
    )
    if enrollment is None:
        raise HTTPException(status_code=403, detail="Bạn không học lớp này")
    return schedule


def get_my_attendance(db, student, class_code, lesson_date):
    """Bản ghi điểm danh của sinh viên ở 1 buổi học (None nếu chưa có)."""
    return (
        db.query(Attendance)
        .filter(
            Attendance.class_code == class_code,
            Attendance.student_id == student.id,
            Attendance.lesson_date == lesson_date,
        )
        .first()
    )


def get_qr_code(db, class_code, lesson_date):
    """Mã QR check-out của 1 buổi học (None nếu giảng viên chưa mở)."""
    return (
        db.query(CheckoutQrCode)
        .filter(CheckoutQrCode.class_code == class_code, CheckoutQrCode.lesson_date == lesson_date)
        .first()
    )


def build_student_lesson(schedule, lesson_date, attendance, qr_code):
    """Tạo thông tin 1 buổi học kèm kết quả điểm danh của sinh viên.

    attendance: bản ghi điểm danh của sinh viên ở buổi này (None nếu chưa có)
    qr_code:    mã QR của buổi này (None nếu giảng viên chưa mở), dùng để biết đã hết giờ check-out chưa
    """
    checkin_open, checkin_close = get_checkin_window(schedule, lesson_date)
    checkout_open, checkout_close = get_checkout_window(schedule, lesson_date)

    # Trạng thái HIỂN THỊ (đã check-in chờ check-out, vắng vì không check-out...), giống hệt trang web
    status = get_display_status(attendance, is_checkout_finished(schedule, lesson_date, qr_code))

    check_in_time = None
    check_out_time = None
    leave_reason = None
    leave_evidence_url = None
    if attendance is not None:
        check_in_time = attendance.check_in_time
        check_out_time = attendance.check_out_time
        leave_reason = attendance.leave_reason
        if attendance.leave_evidence:
            leave_evidence_url = "/images/evidence/" + attendance.leave_evidence

    return StudentLessonResponse(
        class_code=schedule.class_code,
        class_type=schedule.class_type,
        course_code=schedule.course_code,
        course_name=schedule.course.course_name,
        instructor_name=get_instructor_name(schedule.instructor),
        room_code=schedule.room_code,
        room_latitude=schedule.classroom.latitude,
        room_longitude=schedule.classroom.longitude,
        room_radius_m=schedule.classroom.radius_m,
        week=get_week_number(schedule.term, lesson_date),
        lesson_date=lesson_date,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        start_at=get_lesson_start(schedule, lesson_date),
        end_at=get_lesson_end(schedule, lesson_date),
        checkin_open_at=checkin_open,
        checkin_close_at=checkin_close,
        checkout_open_at=checkout_open,
        checkout_close_at=checkout_close,
        status=status,
        check_in_time=check_in_time,
        check_out_time=check_out_time,
        leave_reason=leave_reason,
        leave_evidence_url=leave_evidence_url,
    )


def check_student_code(student, student_code):
    """Bước 1 của check-in/check-out: MSSV sinh viên nhập phải đúng MSSV của tài khoản đang đăng nhập."""
    if student_code.strip() != student.student_code:
        raise HTTPException(status_code=400, detail="Mã số sinh viên không đúng với tài khoản đang đăng nhập")


def check_location(schedule, latitude, longitude):
    """Bước 2: vị trí GPS phải nằm trong bán kính cho phép quanh phòng học."""
    room = schedule.classroom
    distance = distance_in_meters(latitude, longitude, room.latitude, room.longitude)
    if distance > room.radius_m:
        raise HTTPException(
            status_code=400,
            detail="Bạn đang cách phòng " + room.room_code + " khoảng " + str(round(distance))
            + " m, vượt quá " + str(room.radius_m) + " m cho phép",
        )


def check_face(student, face_score):
    """Bước 3: độ giống khuôn mặt (app tính trên điện thoại) phải đạt ngưỡng."""
    if student.main_vector_image is None:
        raise HTTPException(status_code=400, detail="Chưa có dữ liệu khuôn mặt gốc của bạn, hãy liên hệ phòng đào tạo")
    if face_score < FACE_MATCH_THRESHOLD:
        raise HTTPException(status_code=400, detail="Khuôn mặt không khớp với dữ liệu gốc")


# =====================================================================
# ĐĂNG NHẬP VÀ HỒ SƠ
# =====================================================================
@router.post("/login", response_model=LoginResponse)
def student_login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Đăng nhập bằng mã số sinh viên và mật khẩu (mặc định là số CCCD 12 chữ số).
    App gửi lên dạng form có 2 trường `username` và `password`, giống hệt trang web."""
    username = form.username.strip().upper()
    user = db.query(User).filter(User.username == username).first()

    if user is None or not check_password(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Sai mã số sinh viên hoặc mật khẩu")
    if not user.is_active:
        raise HTTPException(status_code=401, detail="Tài khoản đã bị khóa")
    if user.role != "STUDENT":
        raise HTTPException(status_code=403, detail="App này chỉ dành cho sinh viên")

    return LoginResponse(access_token=create_token(user.id))


@router.get("/me", response_model=StudentMeResponse)
def get_my_profile(student: Student = Depends(get_current_student)):
    """Hồ sơ sinh viên + vector khuôn mặt gốc + ngưỡng so khớp, để app tự so khuôn mặt trên điện thoại."""
    profile = build_student_response(student)
    return StudentMeResponse(
        **profile.model_dump(),  # chép toàn bộ các trường của StudentResponse sang
        main_vector_image=student.main_vector_image,
        face_threshold=FACE_MATCH_THRESHOLD,
    )


# =====================================================================
# THỜI KHÓA BIỂU
# =====================================================================
def get_my_terms(db, student):
    """Các kỳ học mà sinh viên có ít nhất 1 lớp, kỳ mới nhất xếp trước."""
    rows = (
        db.query(ClassSchedule.term_code)
        .join(Enrollment, Enrollment.class_code == ClassSchedule.class_code)
        .filter(Enrollment.student_id == student.id)
        .all()
    )
    my_term_codes = [row.term_code for row in rows]
    return db.query(Term).filter(Term.code.in_(my_term_codes)).order_by(Term.code.desc()).all()


@router.get("/terms", response_model=list[TermResponse])
def get_terms(db: Session = Depends(get_db), student: Student = Depends(get_current_student)):
    result = []
    for term in get_my_terms(db, student):
        result.append(build_term_response(term))
    return result


@router.get("/timetable", response_model=StudentTimetableResponse)
def get_timetable(
    term_code: Optional[str] = None,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    """Các lớp sinh viên học và TẤT CẢ buổi học (mọi tuần) của 1 kỳ, kèm kết quả điểm danh từng buổi.
    Không truyền term_code thì lấy kỳ đang diễn ra (nếu không có thì lấy kỳ mới nhất)."""
    terms = get_my_terms(db, student)
    if len(terms) == 0:
        return StudentTimetableResponse(term=None, current_week=None, server_time=get_now(), classes=[], lessons=[])

    # 1. Chọn kỳ học (giống hệt API thời khóa biểu của trang web)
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

    # 2. Các lớp sinh viên học trong kỳ đó
    schedules = (
        db.query(ClassSchedule)
        .join(Enrollment, Enrollment.class_code == ClassSchedule.class_code)
        .filter(Enrollment.student_id == student.id, ClassSchedule.term_code == term.code)
        .order_by(ClassSchedule.weekday, ClassSchedule.start_time)
        .all()
    )
    class_codes = [schedule.class_code for schedule in schedules]

    # 3. Điểm danh của sinh viên ở các lớp đó. Khóa của dict là (mã lớp, ngày học).
    attendance_dict = {}
    attendances = (
        db.query(Attendance)
        .filter(Attendance.student_id == student.id, Attendance.class_code.in_(class_codes))
        .all()
    )
    for attendance in attendances:
        attendance_dict[(attendance.class_code, attendance.lesson_date)] = attendance

    # 4. Các mã QR đã mở (để biết buổi nào đã hết giờ check-out)
    qr_dict = {}
    qr_codes = db.query(CheckoutQrCode).filter(CheckoutQrCode.class_code.in_(class_codes)).all()
    for qr_code in qr_codes:
        qr_dict[(qr_code.class_code, qr_code.lesson_date)] = qr_code

    # 5. Mỗi lớp có total_weeks buổi học
    classes = []
    lessons = []
    for schedule in schedules:
        classes.append(build_class_response(schedule))
        for week in range(1, term.total_weeks + 1):
            lesson_date = get_lesson_date(term, schedule, week)
            key = (schedule.class_code, lesson_date)
            lessons.append(build_student_lesson(schedule, lesson_date, attendance_dict.get(key), qr_dict.get(key)))

    # Sắp xếp các buổi học theo thời gian
    lessons.sort(key=lambda lesson: lesson.start_at)

    term_response = build_term_response(term)
    current_week = None
    if term_response.is_current:
        current_week = get_week_number(term, get_today())

    return StudentTimetableResponse(
        term=term_response,
        current_week=current_week,
        server_time=get_now(),
        classes=classes,
        lessons=lessons,
    )


@router.get("/lessons/{class_code}/{lesson_date}", response_model=StudentLessonResponse)
def get_lesson(
    class_code: str,
    lesson_date: date,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    schedule = get_my_schedule(db, student, class_code)
    check_lesson_exists(schedule, lesson_date)
    attendance = get_my_attendance(db, student, class_code, lesson_date)
    return build_student_lesson(schedule, lesson_date, attendance, get_qr_code(db, class_code, lesson_date))


# =====================================================================
# CHECK-IN
# =====================================================================
@router.post("/lessons/{class_code}/{lesson_date}/check-in", response_model=StudentLessonResponse)
def check_in(
    class_code: str,
    lesson_date: date,
    request: CheckInRequest,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    """Check-in đầu buổi. Kiểm tra lần lượt: lớp, buổi học, khung giờ, đã điểm danh chưa,
    MSSV, vị trí, khuôn mặt. Đúng hết thì tạo bản ghi điểm danh."""
    schedule = get_my_schedule(db, student, class_code)
    check_lesson_exists(schedule, lesson_date)

    # 1. Khung giờ check-in: 10 phút trước -> 10 phút sau giờ vào học
    now = get_now()
    open_time, close_time = get_checkin_window(schedule, lesson_date)
    if now < open_time or now > close_time:
        raise HTTPException(
            status_code=400,
            detail="Chỉ check-in được từ " + format_time_vn(open_time) + " đến " + format_time_vn(close_time),
        )

    # 2. Mỗi buổi chỉ có 1 bản ghi điểm danh cho mỗi sinh viên
    attendance = get_my_attendance(db, student, class_code, lesson_date)
    if attendance is not None:
        if attendance.check_in_time is not None:
            raise HTTPException(status_code=400, detail="Bạn đã check-in buổi này lúc " + format_time_vn(attendance.check_in_time))
        raise HTTPException(status_code=400, detail="Bạn đã xin nghỉ buổi này nên không check-in được")

    # 3. MSSV, vị trí, khuôn mặt
    check_student_code(student, request.student_code)
    check_location(schedule, request.latitude, request.longitude)
    check_face(student, request.face_score)

    # 4. Tạo bản ghi: trước hoặc đúng giờ vào học -> PRESENT, sau giờ vào học -> LATE
    attendance = Attendance(
        class_code=class_code,
        student_id=student.id,
        lesson_date=lesson_date,
        status=get_checkin_status(schedule, lesson_date, now),
        check_in_time=now,
        check_in_latitude=request.latitude,
        check_in_longitude=request.longitude,
        recorded_at=now,
    )
    db.add(attendance)
    db.commit()

    return build_student_lesson(schedule, lesson_date, attendance, get_qr_code(db, class_code, lesson_date))


# =====================================================================
# CHECK-OUT (2 bước: kiểm tra mã QR -> check-out)
# =====================================================================
def check_checkout_allowed(db, student, schedule, lesson_date):
    """Các điều kiện chung của verify-qr và check-out. Trả về bản ghi điểm danh của sinh viên."""
    # Khung giờ check-out: 5 phút trước -> 5 phút sau giờ tan học
    now = get_now()
    open_time, close_time = get_checkout_window(schedule, lesson_date)
    if now < open_time or now > close_time:
        raise HTTPException(
            status_code=400,
            detail="Chỉ check-out được từ " + format_time_vn(open_time) + " đến " + format_time_vn(close_time),
        )

    # Phải check-in rồi mới check-out được
    attendance = get_my_attendance(db, student, schedule.class_code, lesson_date)
    if attendance is None or attendance.check_in_time is None:
        raise HTTPException(status_code=400, detail="Bạn chưa check-in buổi này nên không check-out được")
    if attendance.check_out_time is not None:
        raise HTTPException(status_code=400, detail="Bạn đã check-out buổi này lúc " + format_time_vn(attendance.check_out_time))
    return attendance


@router.post("/lessons/{class_code}/{lesson_date}/verify-qr", response_model=VerifyQrResponse)
def verify_qr(
    class_code: str,
    lesson_date: date,
    request: VerifyQrRequest,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    """Sinh viên quét mã QR giảng viên chiếu trên lớp, app gửi chuỗi đọc được lên đây.
    Mã đúng và còn hạn (20 giây) -> trả về "vé check-out" để dùng ở bước check-out."""
    schedule = get_my_schedule(db, student, class_code)
    check_lesson_exists(schedule, lesson_date)
    check_checkout_allowed(db, student, schedule, lesson_date)

    qr_code = get_qr_code(db, class_code, lesson_date)
    if qr_code is None:
        raise HTTPException(status_code=400, detail="Giảng viên chưa mở mã QR check-out")
    if request.code.strip() != qr_code.code:
        raise HTTPException(status_code=400, detail="Mã QR không đúng")
    if get_now() > qr_code.expires_at:
        raise HTTPException(
            status_code=400,
            detail="Mã QR đã hết hạn. Hãy gặp giảng viên để được điểm danh trực tiếp",
        )

    # Vé có hạn đến hết khung giờ check-out
    open_time, close_time = get_checkout_window(schedule, lesson_date)
    ticket = create_checkout_ticket(student.id, class_code, lesson_date, close_time)
    return VerifyQrResponse(ticket=ticket, message="Mã QR hợp lệ, hãy làm tiếp các bước xác thực")


@router.post("/lessons/{class_code}/{lesson_date}/check-out", response_model=StudentLessonResponse)
def check_out(
    class_code: str,
    lesson_date: date,
    request: CheckOutRequest,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    """Check-out cuối buổi: giống check-in, thêm kiểm tra vé check-out. Chỉ ghi giờ check-out, không đổi status."""
    schedule = get_my_schedule(db, student, class_code)
    check_lesson_exists(schedule, lesson_date)
    attendance = check_checkout_allowed(db, student, schedule, lesson_date)

    if not is_valid_checkout_ticket(request.ticket, student.id, class_code, lesson_date):
        raise HTTPException(status_code=400, detail="Bạn chưa quét mã QR check-out hợp lệ")

    check_student_code(student, request.student_code)
    check_location(schedule, request.latitude, request.longitude)
    check_face(student, request.face_score)

    attendance.check_out_time = get_now()
    attendance.check_out_latitude = request.latitude
    attendance.check_out_longitude = request.longitude
    db.commit()

    return build_student_lesson(schedule, lesson_date, attendance, get_qr_code(db, class_code, lesson_date))


# =====================================================================
# XIN NGHỈ CÓ PHÉP
# =====================================================================
def check_before_lesson_start(schedule, lesson_date):
    """Xin nghỉ, sửa đơn, hủy đơn đều chỉ làm được TRƯỚC giờ vào học."""
    if get_now() >= get_lesson_start(schedule, lesson_date):
        raise HTTPException(status_code=400, detail="Chỉ xin nghỉ, sửa hoặc hủy đơn được trước giờ vào học")


def check_reason(reason):
    """Lý do xin nghỉ không được để trống. Trả về lý do đã bỏ khoảng trắng 2 đầu."""
    reason = reason.strip()
    if reason == "":
        raise HTTPException(status_code=400, detail="Hãy nhập lý do xin nghỉ")
    return reason


def save_evidence(evidence_base64, class_code, lesson_date, student):
    """Lưu ảnh minh chứng vào thư mục image/evidence, trả về tên file.
    Ảnh gửi lên dạng chuỗi base64 -> đổi về các byte của file ảnh JPG -> ghi ra file."""
    try:
        image_bytes = base64.b64decode(evidence_base64)
    except binascii.Error:
        raise HTTPException(status_code=400, detail="Ảnh minh chứng không hợp lệ")
    if len(image_bytes) > MAX_EVIDENCE_BYTES:
        raise HTTPException(status_code=400, detail="Ảnh minh chứng quá lớn (tối đa 5 MB)")

    # Tên file: <mã lớp>_<ngày học>_<MSSV>.jpg, vd 158201_2026-12-14_20210012.jpg
    # (gửi ảnh mới khi sửa đơn thì ghi đè lên file cũ vì cùng tên)
    evidence_file = class_code + "_" + lesson_date.isoformat() + "_" + student.student_code + ".jpg"
    evidence_dir = IMAGE_DIR / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence_dir / evidence_file).write_bytes(image_bytes)
    return evidence_file


def get_my_leave(db, student, schedule, lesson_date):
    """Đơn xin nghỉ của sinh viên ở 1 buổi học, dùng khi sửa hoặc hủy đơn.
    Báo lỗi nếu chưa xin nghỉ, hoặc giảng viên / admin đã sửa bản ghi này (khi đó sinh viên không được đụng vào nữa)."""
    attendance = get_my_attendance(db, student, schedule.class_code, lesson_date)
    if attendance is None or attendance.status != "EXCUSED":
        raise HTTPException(status_code=400, detail="Bạn chưa xin nghỉ buổi học này")
    if attendance.updated_by_user_id is not None:
        raise HTTPException(status_code=400, detail="Giảng viên đã xử lý đơn này nên bạn không sửa hoặc hủy được nữa")
    return attendance


@router.post("/lessons/{class_code}/{lesson_date}/leave", response_model=StudentLessonResponse)
def request_leave(
    class_code: str,
    lesson_date: date,
    request: LeaveRequest,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    """Xin nghỉ có phép 1 buổi học. Chỉ xin được TRƯỚC giờ vào học và khi buổi đó chưa có kết quả điểm danh.
    Ảnh minh chứng (nếu có) được lưu vào thư mục image/evidence, tên file lưu ở cột leave_evidence."""
    schedule = get_my_schedule(db, student, class_code)
    check_lesson_exists(schedule, lesson_date)
    check_before_lesson_start(schedule, lesson_date)

    if get_my_attendance(db, student, class_code, lesson_date) is not None:
        raise HTTPException(status_code=400, detail="Bạn đã gửi đơn xin nghỉ buổi này rồi")

    reason = check_reason(request.reason)

    evidence_file = None
    if request.evidence_base64:
        evidence_file = save_evidence(request.evidence_base64, class_code, lesson_date, student)

    attendance = Attendance(
        class_code=class_code,
        student_id=student.id,
        lesson_date=lesson_date,
        status="EXCUSED",
        leave_reason=reason,
        leave_evidence=evidence_file,
        recorded_at=get_now(),
    )
    db.add(attendance)
    db.commit()

    return build_student_lesson(schedule, lesson_date, attendance, get_qr_code(db, class_code, lesson_date))


@router.put("/lessons/{class_code}/{lesson_date}/leave", response_model=StudentLessonResponse)
def update_leave(
    class_code: str,
    lesson_date: date,
    request: LeaveRequest,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    """Sửa đơn xin nghỉ: đổi lý do. Có gửi ảnh mới thì thay ảnh cũ, không gửi thì giữ ảnh cũ."""
    schedule = get_my_schedule(db, student, class_code)
    check_lesson_exists(schedule, lesson_date)
    check_before_lesson_start(schedule, lesson_date)
    attendance = get_my_leave(db, student, schedule, lesson_date)

    attendance.leave_reason = check_reason(request.reason)
    if request.evidence_base64:
        attendance.leave_evidence = save_evidence(request.evidence_base64, class_code, lesson_date, student)
    attendance.recorded_at = get_now()
    db.commit()

    return build_student_lesson(schedule, lesson_date, attendance, get_qr_code(db, class_code, lesson_date))


@router.delete("/lessons/{class_code}/{lesson_date}/leave", response_model=StudentLessonResponse)
def cancel_leave(
    class_code: str,
    lesson_date: date,
    db: Session = Depends(get_db),
    student: Student = Depends(get_current_student),
):
    """Hủy đơn xin nghỉ: xóa bản ghi điểm danh và ảnh minh chứng.
    Buổi học trở lại "chưa điểm danh", sinh viên đi học thì check-in bình thường."""
    schedule = get_my_schedule(db, student, class_code)
    check_lesson_exists(schedule, lesson_date)
    check_before_lesson_start(schedule, lesson_date)
    attendance = get_my_leave(db, student, schedule, lesson_date)

    if attendance.leave_evidence:
        evidence_path = IMAGE_DIR / "evidence" / attendance.leave_evidence
        if evidence_path.exists():
            evidence_path.unlink()

    db.delete(attendance)
    db.commit()

    return build_student_lesson(schedule, lesson_date, None, get_qr_code(db, class_code, lesson_date))

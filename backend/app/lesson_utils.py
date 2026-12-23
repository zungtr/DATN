"""
CÁC HÀM XỬ LÝ BUỔI HỌC

Project KHÔNG có bảng "buổi học" riêng. Vì lịch học cố định lặp lại đều đặn mọi tuần,
một buổi học được xác định bằng 2 thông tin:
    - lịch học (ClassSchedule): lớp nào, học thứ mấy, từ mấy giờ đến mấy giờ
    - ngày học (lesson_date):   ngày cụ thể

Công thức tính ngày học của tuần thứ k:
    ngày học = ngày bắt đầu kỳ + (k - 1) tuần + (thứ - 1) ngày

Ví dụ: kỳ 20261 bắt đầu thứ Hai 07/09/2026, lớp học thứ Tư (weekday = 3):
    tuần 1 -> 07/09 + 0 tuần + 2 ngày = 09/09/2026
    tuần 2 -> 07/09 + 1 tuần + 2 ngày = 16/09/2026
"""
import math
from datetime import datetime, timedelta, timezone

from app.config import (
    CHECKIN_CLOSE_AFTER_START,
    CHECKIN_OPEN_BEFORE_START,
    CHECKOUT_CLOSE_AFTER_END,
    CHECKOUT_OPEN_BEFORE_END,
    VN_TIMEZONE,
)
from app.schemas import ClassResponse, LessonResponse, StatusCount

# Tên tiếng Việt của các trạng thái (dùng khi ghi lịch sử thay đổi)
STATUS_NAMES = {
    "PRESENT": "Có mặt",
    "LATE": "Đi muộn",
    "ABSENT": "Vắng không phép",
    "EXCUSED": "Vắng có phép",
    "CHECKED_IN": "Đã check-in",
}


# ---------------- Ngày giờ hiện tại ----------------
def get_now():
    """Thời điểm hiện tại, có kèm múi giờ (để so sánh được với giờ lưu trong database)."""
    return datetime.now(timezone.utc)


def get_today():
    """Ngày hôm nay theo giờ Việt Nam."""
    return datetime.now(VN_TIMEZONE).date()


def format_time_vn(moment):
    """Đổi 1 thời điểm sang chuỗi giờ:phút theo giờ Việt Nam, vd '06:45'. Trả về '' nếu không có."""
    if moment is None:
        return ""
    return moment.astimezone(VN_TIMEZONE).strftime("%H:%M")


# ---------------- Tuần học và ngày học ----------------
def get_term_end_date(term):
    """Ngày cuối cùng của kỳ học (Chủ nhật của tuần cuối)."""
    return term.start_date + timedelta(weeks=term.total_weeks, days=-1)


def get_week_number(term, any_date):
    """Ngày any_date thuộc tuần học thứ mấy của kỳ (tuần 1 bắt đầu từ term.start_date)."""
    return (any_date - term.start_date).days // 7 + 1


def get_lesson_date(term, schedule, week):
    """Ngày học của lớp `schedule` ở tuần thứ `week`."""
    return term.start_date + timedelta(weeks=week - 1, days=schedule.weekday - 1)


def is_real_lesson(term, schedule, lesson_date):
    """Kiểm tra lesson_date có đúng là 1 buổi học của lớp này không (đúng thứ và nằm trong kỳ)."""
    if lesson_date.isoweekday() != schedule.weekday:
        return False
    week = get_week_number(term, lesson_date)
    return 1 <= week <= term.total_weeks


# ---------------- Giờ học và các khung giờ ----------------
def get_lesson_start(schedule, lesson_date):
    """Thời điểm vào học = ngày học + giờ vào học (giờ Việt Nam)."""
    return datetime.combine(lesson_date, schedule.start_time, tzinfo=VN_TIMEZONE)


def get_lesson_end(schedule, lesson_date):
    """Thời điểm tan học = ngày học + giờ tan học (giờ Việt Nam)."""
    return datetime.combine(lesson_date, schedule.end_time, tzinfo=VN_TIMEZONE)


def get_checkin_window(schedule, lesson_date):
    """Khung giờ check-in: từ 10 phút TRƯỚC giờ vào học đến 10 phút SAU giờ vào học."""
    start = get_lesson_start(schedule, lesson_date)
    open_time = start - timedelta(minutes=CHECKIN_OPEN_BEFORE_START)
    close_time = start + timedelta(minutes=CHECKIN_CLOSE_AFTER_START)
    return open_time, close_time


def get_checkin_status(schedule, lesson_date, check_in_time):
    """Check-in trước hoặc đúng giờ vào học -> PRESENT, sau giờ vào học -> LATE."""
    if check_in_time <= get_lesson_start(schedule, lesson_date):
        return "PRESENT"
    return "LATE"


def get_checkout_window(schedule, lesson_date):
    """Khung giờ check-out (cũng là khung giờ được mở QR):
    từ 5 phút TRƯỚC giờ tan học đến 5 phút SAU giờ tan học."""
    end = get_lesson_end(schedule, lesson_date)
    open_time = end - timedelta(minutes=CHECKOUT_OPEN_BEFORE_END)
    close_time = end + timedelta(minutes=CHECKOUT_CLOSE_AFTER_END)
    return open_time, close_time


def is_checkin_finished(schedule, lesson_date):
    """Buổi học đã hết khung giờ check-in chưa (10 phút sau giờ vào học)."""
    open_time, close_time = get_checkin_window(schedule, lesson_date)
    return get_now() > close_time


def is_checkout_finished(schedule, lesson_date, qr_code=None):
    """Buổi học đã HẾT THỜI GIAN CHECK-OUT chưa. Đây là mốc "chốt" kết quả điểm danh:
    trước mốc này backend tự tính kết quả, sau mốc này giảng viên mới được sửa tay.

    Mã QR chỉ sống 20 giây để quét, nhưng sinh viên đã quét kịp vẫn có thời gian hoàn tất các bước
    còn lại cho đến hết khung giờ check-out (5 phút sau giờ tan học). Vì vậy chỉ coi là hết giờ
    khi đã qua mốc close_time (không chốt vội khi QR vừa hết 20 giây).
    """
    open_time, close_time = get_checkout_window(schedule, lesson_date)
    return get_now() > close_time


# ---------------- Trạng thái điểm danh ----------------
def get_display_status(attendance, checkout_finished, checkin_finished=False):
    """Trạng thái hiển thị của 1 sinh viên trong 1 buổi học.
    checkout_finished: kết quả của is_checkout_finished cho buổi học này.
    checkin_finished:  kết quả của is_checkin_finished cho buổi học này.

    - Không có bản ghi: đã hết giờ check-in (hoặc check-out) -> ABSENT, chưa hết -> None (chưa điểm danh)
    - Giảng viên/admin đã sửa tay -> giữ nguyên trạng thái đã sửa
    - Sinh viên đã check-in (đúng giờ hoặc muộn) nhưng chưa check-out:
        + hết thời gian check-out -> ABSENT (vì không check-out)
        + chưa hết check-out    -> CHECKED_IN (chờ check-out mới chốt PRESENT hay LATE)
    - Còn lại (đã check-out, xin nghỉ...) -> lấy trạng thái trong bản ghi
    """
    if attendance is None:
        if checkin_finished or checkout_finished:
            return "ABSENT"
        return None

    if attendance.updated_by_user_id is not None:
        return attendance.status

    if attendance.check_in_time is not None and attendance.check_out_time is None:
        if checkout_finished:
            return "ABSENT"
        return "CHECKED_IN"

    return attendance.status


def add_status_to_count(count, status):
    """Cộng thêm 1 vào ô đếm tương ứng với trạng thái."""
    if status == "PRESENT":
        count.present += 1
    elif status == "LATE":
        count.late += 1
    elif status == "ABSENT":
        count.absent += 1
    elif status == "EXCUSED":
        count.excused += 1
    elif status == "CHECKED_IN":
        count.checked_in += 1
    else:
        count.not_yet += 1


def count_lesson_statuses(status_list, student_count, checkout_finished, checkin_finished=False):
    """Đếm kết quả điểm danh của 1 buổi học.

    status_list: trạng thái hiển thị (get_display_status) của những sinh viên ĐÃ có bản ghi trong database.
    Những sinh viên còn lại (chưa có bản ghi) được tính là vắng nếu đã hết giờ check-in (hoặc check-out),
    còn nếu chưa hết thì tính là chưa điểm danh.
    """
    count = StatusCount()
    for status in status_list:
        add_status_to_count(count, status)

    missing = student_count - len(status_list)
    if checkin_finished or checkout_finished:
        count.absent += missing
    else:
        count.not_yet += missing
    return count


# ---------------- Vị trí GPS ----------------
def distance_in_meters(latitude1, longitude1, latitude2, longitude2):
    """Khoảng cách (mét) giữa 2 tọa độ GPS, tính theo công thức Haversine (coi Trái Đất là quả cầu)."""
    earth_radius = 6371000  # bán kính Trái Đất (mét)
    phi1 = math.radians(latitude1)
    phi2 = math.radians(latitude2)
    delta_phi = math.radians(latitude2 - latitude1)
    delta_lambda = math.radians(longitude2 - longitude1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    return 2 * earth_radius * math.asin(math.sqrt(a))


# ---------------- Tạo dữ liệu trả về cho frontend ----------------
def get_instructor_name(instructor):
    """Tên giảng viên kèm học vị, vd 'TS. Trần Quang Minh'."""
    if instructor.academic_title:
        return instructor.academic_title + " " + instructor.full_name
    return instructor.full_name


def build_class_response(schedule):
    return ClassResponse(
        class_code=schedule.class_code,
        class_type=schedule.class_type,
        course_code=schedule.course_code,
        course_name=schedule.course.course_name,
        credits=schedule.course.credits,
        room_code=schedule.room_code,
        weekday=schedule.weekday,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        instructor_name=get_instructor_name(schedule.instructor),
        student_count=len(schedule.enrollments),
    )


def build_lesson_response(term, schedule, week, status_list, qr_code):
    """Tạo thông tin 1 buổi học.

    status_list: trạng thái điểm danh đã có trong database của buổi này
    qr_code: mã QR check-out của buổi này (None nếu giảng viên chưa mở)
    """
    lesson_date = get_lesson_date(term, schedule, week)
    student_count = len(schedule.enrollments)
    qr_open_at, qr_close_at = get_checkout_window(schedule, lesson_date)

    qr_opened_at = None
    qr_expires_at = None
    if qr_code is not None:
        qr_opened_at = qr_code.opened_at
        qr_expires_at = qr_code.expires_at

    return LessonResponse(
        class_code=schedule.class_code,
        class_type=schedule.class_type,
        course_code=schedule.course_code,
        course_name=schedule.course.course_name,
        room_code=schedule.room_code,
        instructor_name=get_instructor_name(schedule.instructor),
        week=week,
        lesson_date=lesson_date,
        start_time=schedule.start_time,
        end_time=schedule.end_time,
        start_at=get_lesson_start(schedule, lesson_date),
        end_at=get_lesson_end(schedule, lesson_date),
        student_count=student_count,
        counts=count_lesson_statuses(
            status_list,
            student_count,
            is_checkout_finished(schedule, lesson_date, qr_code),
            is_checkin_finished(schedule, lesson_date),
        ),
        qr_open_at=qr_open_at,
        qr_close_at=qr_close_at,
        qr_opened_at=qr_opened_at,
        qr_expires_at=qr_expires_at,
    )

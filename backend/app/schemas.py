"""
DỮ LIỆU VÀO / RA CỦA API (dùng thư viện Pydantic)

- Các class tên ...Response: dữ liệu backend TRẢ VỀ cho frontend (FastAPI tự chuyển thành JSON).
- Các class tên ...Request:  dữ liệu frontend GỬI LÊN, Pydantic tự kiểm tra kiểu dữ liệu,
  sai kiểu thì FastAPI tự trả lỗi 422 mà ta không phải viết code kiểm tra.
"""
import uuid
from datetime import date, datetime, time
from typing import Literal, Optional

from pydantic import BaseModel

# 4 trạng thái điểm danh hợp lệ
AttendanceStatus = Literal["PRESENT", "LATE", "ABSENT", "EXCUSED"]

# Trạng thái HIỂN THỊ: thêm CHECKED_IN = đã check-in (đúng giờ hoặc muộn), đang chờ check-out.
# Không lưu vào database, chỉ tính ra lúc trả về cho frontend (xem get_display_status).
DisplayStatus = Literal["PRESENT", "LATE", "ABSENT", "EXCUSED", "CHECKED_IN"]


# ---------------- Đăng nhập ----------------
class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class MeResponse(BaseModel):
    """Thông tin người đang đăng nhập."""

    username: str
    full_name: str
    academic_title: Optional[str]
    gender: str
    date_of_birth: date
    phone: str
    email: str
    department: str
    is_admin: bool


# ---------------- Thời khóa biểu ----------------
class TermResponse(BaseModel):
    code: str
    name: str
    start_date: date
    end_date: date
    total_weeks: int
    is_current: bool  # hôm nay có nằm trong kỳ này không


class ClassResponse(BaseModel):
    """1 lớp học (1 dòng của bảng class_schedules)."""

    class_code: str  # mã lớp, cũng là khóa chính của lớp
    class_type: str
    course_code: str
    course_name: str
    credits: int
    room_code: str
    weekday: int
    start_time: time
    end_time: time
    instructor_name: str
    student_count: int


class StatusCount(BaseModel):
    """Đếm số lượng theo từng trạng thái điểm danh."""

    present: int = 0  # có mặt đúng giờ
    late: int = 0  # đi muộn
    absent: int = 0  # vắng không phép
    excused: int = 0  # vắng có phép
    checked_in: int = 0  # đã check-in đúng giờ, đang chờ check-out
    not_yet: int = 0  # chưa điểm danh (chỉ có khi buổi học chưa kết thúc)


class LessonResponse(BaseModel):
    """1 buổi học = 1 lớp học ở 1 tuần cụ thể."""

    class_code: str  # mã lớp + ngày học = 1 buổi học
    class_type: str
    course_code: str
    course_name: str
    room_code: str
    instructor_name: str
    week: int  # tuần học thứ mấy trong kỳ
    lesson_date: date
    start_time: time
    end_time: time
    start_at: datetime  # ngày + giờ vào học
    end_at: datetime  # ngày + giờ tan học
    student_count: int
    counts: StatusCount
    qr_open_at: datetime  # từ lúc này mới được mở QR
    qr_close_at: datetime  # sau lúc này không mở QR được nữa
    qr_opened_at: Optional[datetime]  # thời điểm giảng viên đã mở QR (None = chưa mở)
    qr_expires_at: Optional[datetime]


class TimetableResponse(BaseModel):
    term: Optional[TermResponse]
    current_week: Optional[int]
    server_time: datetime  # giờ của máy chủ, frontend dùng để chỉnh đồng hồ cho khớp
    classes: list[ClassResponse]
    lessons: list[LessonResponse]


# ---------------- Chi tiết 1 buổi học ----------------
class AttendanceInfo(BaseModel):
    """Chi tiết điểm danh của 1 sinh viên trong 1 buổi (hiện khi bấm vào biểu tượng trạng thái)."""

    status: AttendanceStatus
    recorded_at: datetime
    check_in_time: Optional[datetime]
    check_out_time: Optional[datetime]
    leave_reason: Optional[str]
    leave_evidence_url: Optional[str]
    updated_by_name: Optional[str]  # None = sinh viên tự điểm danh / tự xin nghỉ


class StatusHistoryItem(BaseModel):
    """Kết quả điểm danh của 1 sinh viên ở 1 buổi học đã qua (dùng cho ô thống kê)."""

    lesson_date: date
    week: int
    status: DisplayStatus


class LessonStudentRow(BaseModel):
    """1 dòng trong bảng sinh viên của popup buổi học."""

    student_id: uuid.UUID
    student_code: str
    full_name: str
    status: Optional[DisplayStatus]  # None = chưa điểm danh
    attendance: Optional[AttendanceInfo]  # None = chưa có bản ghi trong database
    totals: StatusCount  # tổng số buổi theo từng trạng thái, tính từ đầu kỳ đến buổi này
    history: list[StatusHistoryItem]  # từng buổi đã có kết quả (để xem đúng giờ / muộn / vắng vào ngày nào)


class LessonDetailResponse(LessonResponse):
    """Kế thừa LessonResponse, thêm danh sách sinh viên và quyền chỉnh sửa."""

    lessons_so_far: int  # số buổi học từ đầu kỳ đến buổi này
    can_edit: bool  # có được sửa điểm danh không
    edit_message: Optional[str]  # lý do không được sửa
    is_admin: bool  # admin được sửa thêm giờ check-in, check-out, lý do xin nghỉ
    server_time: datetime
    students: list[LessonStudentRow]


class AttendanceChange(BaseModel):
    """Thay đổi điểm danh của 1 sinh viên.

    - Giảng viên chỉ được đổi `status`.
    - Admin được đổi thêm 3 trường còn lại (giảng viên gửi lên thì server bỏ qua).
    """

    student_id: uuid.UUID
    status: AttendanceStatus
    check_in_time: Optional[time] = None
    check_out_time: Optional[time] = None
    leave_reason: Optional[str] = None


class UpdateAttendanceRequest(BaseModel):
    changes: list[AttendanceChange]


# ---------------- Sinh viên ----------------
class StudentResponse(BaseModel):
    id: uuid.UUID
    student_code: str
    full_name: str
    gender: str
    date_of_birth: date
    phone: str
    school_email: str
    personal_email: Optional[str]
    training_unit: str
    education_program: str
    major: str
    training_class: str
    cohort: str
    photo_url: Optional[str]  # None = chưa có file ảnh trong thư mục image/students


# ---------------- QR check-out ----------------
class QrResponse(BaseModel):
    code: str  # chuỗi ký tự ngẫu nhiên, frontend vẽ chuỗi này thành hình QR
    opened_at: datetime
    expires_at: datetime
    lifetime_seconds: int
    server_time: datetime


# =====================================================================
# APP ANDROID CỦA SINH VIÊN
# =====================================================================
class StudentMeResponse(StudentResponse):
    """Hồ sơ của sinh viên đang đăng nhập (kế thừa StudentResponse), thêm dữ liệu để xác thực khuôn mặt."""

    main_vector_image: Optional[list[float]]  # vector khuôn mặt gốc 128 số (None = chưa có)
    face_threshold: float  # độ giống tối thiểu để coi là cùng 1 người (FACE_MATCH_THRESHOLD)


class StudentLessonResponse(BaseModel):
    """1 buổi học trong thời khóa biểu của sinh viên, kèm kết quả điểm danh của CHÍNH sinh viên đó."""

    class_code: str
    class_type: str
    course_code: str
    course_name: str
    instructor_name: str
    room_code: str
    room_latitude: float  # tọa độ phòng học, app dùng để báo "bạn đang cách phòng học bao xa"
    room_longitude: float
    room_radius_m: int
    week: int
    lesson_date: date
    start_time: time
    end_time: time
    start_at: datetime
    end_at: datetime
    checkin_open_at: datetime  # khung giờ check-in
    checkin_close_at: datetime
    checkout_open_at: datetime  # khung giờ check-out
    checkout_close_at: datetime
    status: Optional[DisplayStatus]  # None = chưa có kết quả điểm danh
    check_in_time: Optional[datetime]
    check_out_time: Optional[datetime]
    leave_reason: Optional[str]
    leave_evidence_url: Optional[str]


class StudentTimetableResponse(BaseModel):
    term: Optional[TermResponse]
    current_week: Optional[int]
    server_time: datetime  # app dùng để chỉnh đồng hồ cho khớp với máy chủ
    classes: list[ClassResponse]
    lessons: list[StudentLessonResponse]


class CheckInRequest(BaseModel):
    """Dữ liệu app gửi lên khi check-in. Ảnh khuôn mặt KHÔNG gửi lên, chỉ gửi độ giống đã tính trên điện thoại."""

    student_code: str  # MSSV sinh viên nhập ở bước 1
    latitude: float  # vị trí GPS ở bước 2
    longitude: float
    face_score: float  # độ giống khuôn mặt ở bước 3


class CheckOutRequest(CheckInRequest):
    """Check-out giống check-in, thêm "vé" nhận được sau khi quét đúng mã QR."""

    ticket: str


class VerifyQrRequest(BaseModel):
    code: str  # chuỗi ký tự đọc được từ mã QR


class VerifyQrResponse(BaseModel):
    ticket: str  # vé check-out, gửi kèm khi check-out
    message: str


class LeaveRequest(BaseModel):
    """Đơn xin nghỉ có phép. Minh chứng (nếu có) là đường link http/https (Google Drive, OneDrive...)."""

    reason: str
    evidence_url: Optional[str] = None

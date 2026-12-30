"""
CÁC BẢNG TRONG DATABASE

Mỗi class Python dưới đây tương ứng với 1 bảng trong PostgreSQL.
Mỗi thuộc tính Column(...) tương ứng với 1 cột của bảng.

Sơ đồ quan hệ giữa các bảng (1-n nghĩa là "một - nhiều"):

    users 1───1 students                (mỗi sinh viên có 1 tài khoản)
    users 1───1 instructors             (mỗi giảng viên có 1 tài khoản)

    terms       1───n class_schedules   (1 kỳ học có nhiều lớp)
    courses     1───n class_schedules   (1 học phần mở nhiều lớp)
    instructors 1───n class_schedules   (1 giảng viên dạy nhiều lớp)
    classrooms  1───n class_schedules   (1 phòng có nhiều lớp học)

    class_schedules 1───n enrollments n───1 students   (lớp nào có sinh viên nào)
    class_schedules 1───n attendances n───1 students   (kết quả điểm danh từng buổi)
    attendances     1───n attendance_histories          (lịch sử sửa điểm danh)
    class_schedules 1───n checkout_qr_codes             (mã QR check-out, mỗi buổi 1 mã)

Quy ước khóa chính (primary key):
    - users, students, instructors: dùng UUID (chuỗi ngẫu nhiên, khó đoán)
    - terms, courses, classrooms, class_schedules: dùng luôn mã có sẵn
      (mã kỳ 20261, mã học phần ET3260, mã phòng D9-301, mã lớp 158201)
    - các bảng còn lại: dùng số nguyên tự tăng 1, 2, 3, ...

Lưu ý: KHÔNG có bảng "buổi học". Vì lịch học cố định lặp lại mọi tuần trong kỳ,
một buổi học được xác định bằng (class_code, lesson_date). Xem lesson_utils.py.
"""
import uuid

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database import Base


# =====================================================================
# 1. TÀI KHOẢN VÀ HỒ SƠ NGƯỜI DÙNG
# =====================================================================
class User(Base):
    """Tài khoản đăng nhập.

    Bảng này KHÔNG lưu họ tên. Họ tên và thông tin cá nhân nằm ở bảng students / instructors,
    hai bảng đó có cột user_id trỏ về đây.
    """

    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(20), unique=True, nullable=False)  # mã sinh viên hoặc mã cán bộ
    password_hash = Column(String(100), nullable=False)  # mật khẩu đã băm, không lưu mật khẩu gốc
    role = Column(String(10), nullable=False)  # STUDENT, INSTRUCTOR hoặc ADMIN
    is_active = Column(Boolean, nullable=False, default=True)  # False = tài khoản bị khóa
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    # uselist=False: quan hệ 1-1, nên user.student là 1 đối tượng chứ không phải danh sách
    student = relationship("Student", back_populates="user", uselist=False)
    instructor = relationship("Instructor", back_populates="user", uselist=False)

    __table_args__ = (
        CheckConstraint("role IN ('STUDENT', 'INSTRUCTOR', 'ADMIN')", name="ck_users_role"),
    )

    @property
    def is_admin(self):
        return self.role == "ADMIN"


class Student(Base):
    """Hồ sơ sinh viên. Đây là dữ liệu gốc của trường nên phải có đầy đủ thông tin."""

    __tablename__ = "students"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    student_code = Column(String(20), unique=True, nullable=False)  # mã số sinh viên, vd 20210001
    full_name = Column(String(100), nullable=False)
    gender = Column(String(10), nullable=False)  # Nam / Nữ
    date_of_birth = Column(Date, nullable=False)
    citizen_id = Column(String(12), unique=True, nullable=False)  # số căn cước công dân (12 chữ số)
    phone = Column(String(15), nullable=False)
    school_email = Column(String(100), unique=True, nullable=False)  # email trường cấp
    personal_email = Column(String(100))  # email cá nhân (có thể để trống)
    training_unit = Column(String(150), nullable=False)  # đơn vị đào tạo, vd Trường Điện - Điện tử
    education_program = Column(String(100), nullable=False)  # hệ đào tạo, vd Kỹ sư chính quy
    major = Column(String(150), nullable=False)  # ngành học
    training_class = Column(String(50), nullable=False)  # lớp đào tạo (lớp sinh hoạt), vd ĐTVT.01-K66
    cohort = Column(String(10), nullable=False)  # khóa đào tạo, vd K66
    photo_file = Column(String(100))  # tên file ảnh trong thư mục image/students, vd 20210001.jpg
    # Vector đặc trưng khuôn mặt gốc (do mô hình MobileFaceNet trích xuất từ ảnh gốc).
    # App Android tải vector này về và so khớp với khuôn mặt chụp được NGAY TRÊN ĐIỆN THOẠI.
    main_vector_image = Column(ARRAY(Float))

    user = relationship("User", back_populates="student")


class Instructor(Base):
    """Hồ sơ giảng viên. Cũng là dữ liệu gốc nên phải có đầy đủ thông tin."""

    __tablename__ = "instructors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    instructor_code = Column(String(20), unique=True, nullable=False)  # mã cán bộ, vd GV1001
    full_name = Column(String(100), nullable=False)
    gender = Column(String(10), nullable=False)
    date_of_birth = Column(Date, nullable=False)
    citizen_id = Column(String(12), unique=True, nullable=False)
    phone = Column(String(15), nullable=False)
    email = Column(String(100), unique=True, nullable=False)
    department = Column(String(150), nullable=False)  # đơn vị công tác
    academic_title = Column(String(20))  # học hàm, học vị: TS., ThS., PGS.TS. ...

    user = relationship("User", back_populates="instructor")


# =====================================================================
# 2. KỲ HỌC, HỌC PHẦN, PHÒNG HỌC, LỊCH HỌC
# =====================================================================
class Term(Base):
    """Kỳ học. Mã kỳ theo quy ước của trường: 20261 = kỳ 1 năm học 2026-2027."""

    __tablename__ = "terms"

    code = Column(String(5), primary_key=True)
    name = Column(String(100), nullable=False)
    start_date = Column(Date, nullable=False)  # ngày thứ Hai của tuần học đầu tiên
    total_weeks = Column(SmallInteger, nullable=False)  # số tuần học trong kỳ


class Course(Base):
    """Học phần (môn học), vd ET3260 - Kỹ thuật phần mềm ứng dụng."""

    __tablename__ = "courses"

    course_code = Column(String(20), primary_key=True)
    course_name = Column(String(150), nullable=False)
    credits = Column(SmallInteger, nullable=False)  # số tín chỉ


class Classroom(Base):
    """Phòng học, kèm tọa độ GPS để kiểm tra sinh viên có ở trường khi điểm danh không."""

    __tablename__ = "classrooms"

    room_code = Column(String(20), primary_key=True)  # vd D9-301
    building = Column(String(50), nullable=False)  # tòa nhà, vd D9
    latitude = Column(Float, nullable=False)  # vĩ độ
    longitude = Column(Float, nullable=False)  # kinh độ
    radius_m = Column(Integer, nullable=False)  # bán kính cho phép (mét)


class ClassSchedule(Base):
    """Lịch học của 1 lớp = lớp học + học phần + phòng học + thời gian học.

    Mỗi dòng là 1 lớp học phần với lịch cố định hằng tuần, vd:
        lớp 158201, học phần ET3260, phòng D9-301, thứ Hai, 06:45 - 10:05
    Lịch này được coi là diễn ra đều đặn mọi tuần, từ tuần 1 đến hết kỳ.
    """

    __tablename__ = "class_schedules"

    # Mã lớp (vd 158201) là duy nhất trong toàn trường nên dùng luôn làm khóa chính
    class_code = Column(String(10), primary_key=True)
    term_code = Column(String(5), ForeignKey("terms.code"), nullable=False)
    course_code = Column(String(20), ForeignKey("courses.course_code"), nullable=False)
    instructor_id = Column(UUID(as_uuid=True), ForeignKey("instructors.id"), nullable=False)
    room_code = Column(String(20), ForeignKey("classrooms.room_code"), nullable=False)
    class_type = Column(String(10), nullable=False)  # loại lớp: LT, BT, LT+BT, TN
    weekday = Column(SmallInteger, nullable=False)  # 1 = thứ Hai, 2 = thứ Ba, ..., 7 = Chủ nhật
    start_time = Column(Time, nullable=False)  # giờ vào học, vd 06:45
    end_time = Column(Time, nullable=False)  # giờ tan học, vd 10:05

    term = relationship("Term")
    course = relationship("Course")
    instructor = relationship("Instructor")
    classroom = relationship("Classroom")
    enrollments = relationship("Enrollment", back_populates="class_schedule")

    __table_args__ = (
        CheckConstraint("weekday BETWEEN 1 AND 7", name="ck_class_schedules_weekday"),
        CheckConstraint("end_time > start_time", name="ck_class_schedules_time"),
    )


class Enrollment(Base):
    """Danh sách sinh viên của từng lớp."""

    __tablename__ = "enrollments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    class_code = Column(String(10), ForeignKey("class_schedules.class_code"), nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)

    class_schedule = relationship("ClassSchedule", back_populates="enrollments")
    student = relationship("Student")

    __table_args__ = (
        UniqueConstraint("class_code", "student_id", name="uq_enrollments_class_student"),
        # Tăng tốc tra cứu danh sách lớp theo sinh viên (WHERE student_id = ?)
        Index("idx_enrollments_student", "student_id"),
    )


# =====================================================================
# 3. ĐIỂM DANH
# =====================================================================
class Attendance(Base):
    """Kết quả điểm danh của 1 sinh viên trong 1 buổi học.

    Trạng thái (status):
        PRESENT = có mặt đúng giờ     LATE    = đi muộn
        ABSENT  = vắng không phép     EXCUSED = vắng có phép

    Nếu 1 sinh viên KHÔNG có dòng nào cho 1 buổi học:
        - buổi học chưa kết thúc -> "chưa điểm danh"
        - buổi học đã kết thúc   -> coi như vắng không phép
    """

    __tablename__ = "attendances"

    id = Column(Integer, primary_key=True, autoincrement=True)
    class_code = Column(String(10), ForeignKey("class_schedules.class_code"), nullable=False)
    student_id = Column(UUID(as_uuid=True), ForeignKey("students.id"), nullable=False)
    lesson_date = Column(Date, nullable=False)  # ngày học
    status = Column(String(10), nullable=False)

    # Check-in: thời điểm và tọa độ GPS lúc sinh viên check-in trên app
    check_in_time = Column(DateTime(timezone=True))
    check_in_latitude = Column(Float)
    check_in_longitude = Column(Float)

    # Check-out: thời điểm và tọa độ GPS lúc sinh viên check-out (sau khi quét QR)
    check_out_time = Column(DateTime(timezone=True))
    check_out_latitude = Column(Float)
    check_out_longitude = Column(Float)

    # Xin nghỉ có phép: lý do và đường link minh chứng (nếu có, vd Google Drive / OneDrive)
    leave_reason = Column(Text)
    leave_evidence = Column(Text)

    recorded_at = Column(DateTime(timezone=True), nullable=False)  # thời gian ghi nhận trạng thái hiện tại
    # Người sửa gần nhất (giảng viên / admin). Để trống nghĩa là sinh viên tự điểm danh hoặc tự xin nghỉ.
    updated_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))

    student = relationship("Student")
    updated_by = relationship("User")

    __table_args__ = (
        UniqueConstraint("class_code", "student_id", "lesson_date", name="uq_attendances_lesson_student"),
        CheckConstraint("status IN ('PRESENT', 'LATE', 'ABSENT', 'EXCUSED')", name="ck_attendances_status"),
        # Tăng tốc lấy điểm danh của cả buổi học (WHERE class_code = ? AND lesson_date = ?)
        Index("idx_attendances_class_date", "class_code", "lesson_date"),
    )


class AttendanceHistory(Base):
    """Lịch sử thay đổi điểm danh: mỗi lần giảng viên / admin sửa thì thêm 1 dòng."""

    __tablename__ = "attendance_histories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    attendance_id = Column(Integer, ForeignKey("attendances.id"), nullable=False)
    changed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    changed_at = Column(DateTime(timezone=True), nullable=False)
    old_status = Column(String(10))  # để trống = trước đó chưa có kết quả điểm danh
    new_status = Column(String(10), nullable=False)
    description = Column(Text, nullable=False)  # mô tả thay đổi, vd "Trạng thái: Vắng không phép -> Có mặt"


class CheckoutQrCode(Base):
    """Mã QR check-out cuối buổi học.

    - Mỗi buổi học chỉ có DUY NHẤT 1 mã (ràng buộc unique ở dưới).
    - Mã là 1 chuỗi ký tự ngẫu nhiên do server tạo khi giảng viên bấm "Mở QR".
    - Mã chỉ có hiệu lực 20 giây kể từ lúc mở (expires_at = opened_at + 20 giây).
    - App Android quét QR, đọc ra chuỗi này rồi gửi lên server để mở khóa bước check-out.
    """

    __tablename__ = "checkout_qr_codes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    class_code = Column(String(10), ForeignKey("class_schedules.class_code"), nullable=False)
    lesson_date = Column(Date, nullable=False)
    code = Column(String(50), nullable=False)  # chuỗi ký tự ngẫu nhiên nằm trong QR
    opened_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    opened_at = Column(DateTime(timezone=True), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)

    __table_args__ = (
        UniqueConstraint("class_code", "lesson_date", name="uq_checkout_qr_codes_lesson"),
    )

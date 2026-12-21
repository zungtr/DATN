"""
TẠO DỮ LIỆU MẪU

Chạy (đứng trong thư mục backend):   python -m app.seed

Lệnh này sẽ:
    1. XÓA SẠCH database (toàn bộ bảng và dữ liệu cũ)
    2. Tạo lại các bảng theo models.py
    3. Thêm dữ liệu mẫu: 3 giảng viên, 10 sinh viên, 9 lớp học
       và kết quả điểm danh giả lập cho các buổi học đã diễn ra

Mật khẩu mặc định của mọi tài khoản = số căn cước công dân (CCCD) của người đó.
"""
import random
import sys
from datetime import date, time, timedelta

from sqlalchemy import text

from app.config import IMAGE_DIR
from app.database import Base, SessionLocal, engine
from app.lesson_utils import get_checkin_status, get_lesson_date, get_lesson_end, get_lesson_start, get_now
from app.models import Attendance, ClassSchedule, Classroom, Course, Enrollment, Instructor, Student, Term, User
from app.security import hash_password
from app.build_face_vectors import main as build_face_vectors

# Cố định "hạt giống" ngẫu nhiên để mỗi lần chạy đều ra cùng 1 bộ dữ liệu
random.seed(2026)

# =====================================================================
# DỮ LIỆU CỐ ĐỊNH
# =====================================================================
INSTRUCTORS = [
    {
        "instructor_code": "GV1001",
        "role": "INSTRUCTOR",
        "full_name": "Trần Quang Minh",
        "gender": "Nam",
        "date_of_birth": date(1985, 3, 12),
        "citizen_id": "001085012345",
        "phone": "0912345678",
        "email": "minh.tranquang@example.edu.vn",
        "department": "Khoa Điện tử - Trường Điện - Điện tử",
        "academic_title": "TS.",
    },
    {
        "instructor_code": "GV1002",
        "role": "INSTRUCTOR",
        "full_name": "Lê Thu Hà",
        "gender": "Nữ",
        "date_of_birth": date(1988, 8, 20),
        "citizen_id": "001188067890",
        "phone": "0987654321",
        "email": "ha.lethu@example.edu.vn",
        "department": "Khoa Điện tử - Trường Điện - Điện tử",
        "academic_title": "ThS.",
    },
    {
        "instructor_code": "AD0001",
        "role": "ADMIN",
        "full_name": "Hoàng Văn Quân",
        "gender": "Nam",
        "date_of_birth": date(1980, 1, 5),
        "citizen_id": "001080011111",
        "phone": "0904111222",
        "email": "quan.hoangvan@example.edu.vn",
        "department": "Phòng Đào tạo",
        "academic_title": None,
    },
]

UNIT_SEEE = "Trường Điện - Điện tử"
UNIT_SOICT = "Trường Công nghệ thông tin và Truyền thông"
PROGRAM = "Kỹ sư chính quy"
MAJOR_DTVT = "Kỹ thuật Điện tử - Viễn thông"
MAJOR_KTMT = "Kỹ thuật Máy tính"

# Ánh xạ ngành học -> đơn vị đào tạo (thêm ngành mới chỉ cần thêm 1 dòng ở đây)
MAJOR_TO_UNIT = {
    MAJOR_DTVT: UNIT_SEEE,
    MAJOR_KTMT: UNIT_SOICT,
}

STUDENTS = [
    {
        "student_code": "20210012", "full_name": "Nguyễn Văn An", "gender": "Nam",
        "date_of_birth": date(2003, 3, 15), "citizen_id": "001203001234", "phone": "0912000001",
        "school_email": "an.nv210012@sis.hust.edu.vn", "personal_email": "nguyenvanan2003@example.com",
        "major": MAJOR_DTVT, "training_class": "ĐTVT.01-K66", "cohort": "K66",
    },
    {
        "student_code": "20210087", "full_name": "Trần Thị Bình", "gender": "Nữ",
        "date_of_birth": date(2003, 7, 22), "citizen_id": "001303005678", "phone": "0912000002",
        "school_email": "binh.tt210087@sis.hust.edu.vn", "personal_email": "tranthibinh@example.com",
        "major": MAJOR_DTVT, "training_class": "ĐTVT.01-K66", "cohort": "K66",
    },
    {
        "student_code": "20210145", "full_name": "Lê Hoàng Cường", "gender": "Nam",
        "date_of_birth": date(2003, 11, 2), "citizen_id": "001203009012", "phone": "0912000003",
        "school_email": "cuong.lh210145@sis.hust.edu.vn", "personal_email": None,
        "major": MAJOR_KTMT, "training_class": "KTMT.01-K66", "cohort": "K66",
    },
    {
        "student_code": "20220031", "full_name": "Phạm Thu Dung", "gender": "Nữ",
        "date_of_birth": date(2004, 1, 19), "citizen_id": "001304003456", "phone": "0912000004",
        "school_email": "dung.pt220031@sis.hust.edu.vn", "personal_email": "phamthudung@example.com",
        "major": MAJOR_DTVT, "training_class": "ĐTVT.02-K67", "cohort": "K67",
    },
    {
        "student_code": "20220056", "full_name": "Hoàng Minh Đức", "gender": "Nam",
        "date_of_birth": date(2004, 5, 8), "citizen_id": "001204007890", "phone": "0912000005",
        "school_email": "duc.hm220056@sis.hust.edu.vn", "personal_email": "hoangminhduc@example.com",
        "major": MAJOR_DTVT, "training_class": "ĐTVT.02-K67", "cohort": "K67",
    },
    {
        "student_code": "20220103", "full_name": "Vũ Ngọc Hà", "gender": "Nữ",
        "date_of_birth": date(2004, 9, 30), "citizen_id": "001304002468", "phone": "0912000006",
        "school_email": "ha.vn220103@sis.hust.edu.vn", "personal_email": None,
        "major": MAJOR_KTMT, "training_class": "KTMT.02-K67", "cohort": "K67",
    },
    {
        "student_code": "20220178", "full_name": "Đặng Quang Huy", "gender": "Nam",
        "date_of_birth": date(2004, 12, 11), "citizen_id": "001204001357", "phone": "0912000007",
        "school_email": "huy.dq220178@sis.hust.edu.vn", "personal_email": "dangquanghuy@example.com",
        "major": MAJOR_DTVT, "training_class": "ĐTVT.05-K67", "cohort": "K67",
    },
    {
        "student_code": "20230024", "full_name": "Bùi Thanh Lan", "gender": "Nữ",
        "date_of_birth": date(2005, 2, 27), "citizen_id": "001305008642", "phone": "0912000008",
        "school_email": "lan.bt230024@sis.hust.edu.vn", "personal_email": "buithanhlan@example.com",
        "major": MAJOR_DTVT, "training_class": "ĐTVT.03-K68", "cohort": "K68",
    },
    {
        "student_code": "20230091", "full_name": "Đỗ Tuấn Minh", "gender": "Nam",
        "date_of_birth": date(2005, 6, 14), "citizen_id": "001205009753", "phone": "0912000009",
        "school_email": "minh.dt230091@sis.hust.edu.vn", "personal_email": None,
        "major": MAJOR_DTVT, "training_class": "ĐTVT.03-K68", "cohort": "K68",
    },
    {
        "student_code": "20230150", "full_name": "Ngô Phương Thảo", "gender": "Nữ",
        "date_of_birth": date(2005, 10, 5), "citizen_id": "001305006420", "phone": "0912000010",
        "school_email": "thao.np230150@sis.hust.edu.vn", "personal_email": "ngophuongthao@example.com",
        "major": MAJOR_KTMT, "training_class": "KTMT.03-K68", "cohort": "K68",
    },
]

# (mã kỳ, tên kỳ, ngày thứ Hai của tuần 1, số tuần)
TERMS = [
    ("20252", "Học kỳ 2 năm học 2025-2026", date(2026, 2, 23), 18),
    ("20261", "Học kỳ 1 năm học 2026-2027", date(2026, 9, 7), 18),
]

# (mã học phần, tên học phần, số tín chỉ)
COURSES = [
    ("ET3260", "Kỹ thuật phần mềm ứng dụng", 3),
    ("ET2060", "Tín hiệu và hệ thống", 3),
    ("ET4020", "Xử lý số tín hiệu", 3),
    ("ET3290", "Thí nghiệm xử lý tín hiệu", 1),
    ("ET2031", "Kỹ thuật lập trình C/C++", 2),
    ("ET3220", "Điện tử số", 3),
]

# (mã phòng, tòa nhà, vĩ độ, kinh độ). Bán kính 300 m: đủ để xác nhận sinh viên đang ở trong trường.
ROOMS = [
    ("D9-301", "D9", 21.0040300, 105.8437500),
    ("D9-405", "D9", 21.0040300, 105.8437500),
    ("TC-205", "TC", 21.0028100, 105.8476200),
    ("D3-5-401", "D3-5", 21.0049900, 105.8452800),
    ("C9-101", "C9", 21.0063500, 105.8433800),
]
ROOM_RADIUS_M = 300

# (mã kỳ, mã lớp, mã học phần, mã giảng viên, phòng, loại lớp, thứ, giờ vào, giờ tan)
# Thứ: 1 = thứ Hai, 2 = thứ Ba, ..., 7 = Chủ nhật.  Giờ học khớp khung tiết của trường.
CLASSES = [
    ("20261", "158201", "ET3260", "GV1001", "D9-301", "LT+BT", 1, time(6, 45), time(10, 5)),
    ("20261", "158203", "ET3260", "GV1001", "D9-405", "BT", 3, time(10, 15), time(11, 45)),
    ("20261", "158202", "ET2060", "GV1001", "TC-205", "LT", 2, time(9, 20), time(11, 45)),
    ("20261", "158305", "ET4020", "GV1001", "D3-5-401", "LT+BT", 4, time(15, 5), time(17, 30)),
    ("20261", "158520", "ET3290", "GV1001", "C9-101", "TN", 5, time(12, 30), time(14, 55)),
    ("20261", "158601", "ET2031", "GV1002", "D9-405", "LT+BT", 1, time(9, 20), time(11, 45)),
    ("20261", "158602", "ET3220", "GV1002", "D9-405", "LT", 4, time(6, 45), time(10, 5)),
    ("20252", "147105", "ET2060", "GV1001", "TC-205", "LT", 1, time(9, 20), time(11, 45)),
    ("20252", "147230", "ET3260", "GV1001", "D9-301", "LT+BT", 3, time(6, 45), time(10, 5)),
]

LEAVE_REASONS = [
    "Ốm, có giấy xác nhận của trạm y tế",
    "Tham gia thi đấu thể thao cấp trường",
    "Gia đình có việc hiếu",
    "Tham gia hoạt động tình nguyện do Đoàn trường cử",
    "Tham dự hội nghị khoa học sinh viên",
]


# =====================================================================
# CÁC BƯỚC TẠO DỮ LIỆU
# =====================================================================
def reset_database():
    """Xóa sạch schema public (mọi bảng, mọi dữ liệu) rồi tạo lại các bảng từ models.py."""
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    Base.metadata.create_all(engine)


def add_instructors(db):
    """Thêm giảng viên (kèm tài khoản). Trả về dict: mã cán bộ -> Instructor."""
    instructors = {}
    for info in INSTRUCTORS:
        user = User(
            username=info["instructor_code"],
            password_hash=hash_password(info["citizen_id"]),
            role=info["role"],
        )
        instructor = Instructor(
            user=user,
            instructor_code=info["instructor_code"],
            full_name=info["full_name"],
            gender=info["gender"],
            date_of_birth=info["date_of_birth"],
            citizen_id=info["citizen_id"],
            phone=info["phone"],
            email=info["email"],
            department=info["department"],
            academic_title=info["academic_title"],
        )
        db.add(instructor)
        instructors[info["instructor_code"]] = instructor
    return instructors


def add_students(db):
    """Thêm sinh viên (kèm tài khoản). Ảnh của sinh viên đặt tên theo MSSV: image/students/<MSSV>.jpg"""
    students = []
    for info in STUDENTS:
        user = User(
            username=info["student_code"],
            password_hash=hash_password(info["citizen_id"]),
            role="STUDENT",
        )
        student = Student(
            user=user,
            student_code=info["student_code"],
            full_name=info["full_name"],
            gender=info["gender"],
            date_of_birth=info["date_of_birth"],
            citizen_id=info["citizen_id"],
            phone=info["phone"],
            school_email=info["school_email"],
            personal_email=info["personal_email"],
            training_unit=MAJOR_TO_UNIT[info["major"]],
            education_program=PROGRAM,
            major=info["major"],
            training_class=info["training_class"],
            cohort=info["cohort"],
            photo_file=info["student_code"] + ".jpg",
            main_vector_image=None,  # tính sau từ ảnh gốc bằng lệnh: python -m app.build_face_vectors
        )
        db.add(student)
        students.append(student)
    return students


def add_attendances(db, term, schedule, students, room):
    """Giả lập kết quả điểm danh cho các buổi học đã diễn ra (hoặc đang diễn ra) của 1 lớp."""
    now = get_now()
    count = 0
    for week in range(1, term.total_weeks + 1):
        lesson_date = get_lesson_date(term, schedule, week)
        start = get_lesson_start(schedule, lesson_date)
        end = get_lesson_end(schedule, lesson_date)

        # Buổi học còn xa trong tương lai: chưa có dữ liệu gì
        if start - timedelta(days=7) > now:
            continue

        for student in students:
            luck = random.random()

            # Buổi học chưa bắt đầu (trong 7 ngày tới): thỉnh thoảng có sinh viên xin nghỉ trước
            if start > now:
                if luck < 0.05:
                    db.add(Attendance(
                        class_code=schedule.class_code, student_id=student.id, lesson_date=lesson_date,
                        status="EXCUSED", leave_reason=random.choice(LEAVE_REASONS),
                        recorded_at=now - timedelta(hours=random.randint(1, 24)),
                    ))
                    count += 1
                continue

            if luck < 0.05:
                # 5%: xin nghỉ có phép (gửi đơn trước buổi học)
                db.add(Attendance(
                    class_code=schedule.class_code, student_id=student.id, lesson_date=lesson_date,
                    status="EXCUSED", leave_reason=random.choice(LEAVE_REASONS),
                    recorded_at=start - timedelta(hours=random.randint(3, 48)),
                ))
                count += 1
            elif luck < 0.12:
                # 7%: vắng không phép -> KHÔNG có bản ghi nào
                continue
            else:
                # Còn lại: có check-in. Khoảng 15% đến muộn 1-9 phút, số còn lại đến sớm 0-10 phút.
                if random.random() < 0.15:
                    check_in = start + timedelta(minutes=random.randint(1, 9), seconds=random.randint(0, 59))
                else:
                    check_in = start - timedelta(minutes=random.randint(0, 9), seconds=random.randint(0, 59))
                if check_in > now:
                    continue  # buổi đang diễn ra mà sinh viên này chưa tới lúc check-in

                attendance = Attendance(
                    class_code=schedule.class_code, student_id=student.id, lesson_date=lesson_date,
                    status=get_checkin_status(schedule, lesson_date, check_in),
                    check_in_time=check_in,
                    check_in_latitude=room.latitude + random.uniform(-0.0003, 0.0003),
                    check_in_longitude=room.longitude + random.uniform(-0.0003, 0.0003),
                    recorded_at=check_in,
                )
                # Check-out trong khoảng 5 phút trước đến 5 phút sau giờ tan học (thỉnh thoảng quên check-out)
                check_out = end + timedelta(minutes=random.randint(-5, 4), seconds=random.randint(0, 59))
                if check_out <= now and random.random() < 0.95:
                    attendance.check_out_time = check_out
                    attendance.check_out_latitude = room.latitude + random.uniform(-0.0003, 0.0003)
                    attendance.check_out_longitude = room.longitude + random.uniform(-0.0003, 0.0003)
                db.add(attendance)
                count += 1
    return count


def main():
    # Cửa sổ lệnh Windows có thể không in được tiếng Việt có dấu, nên ép in ra theo bảng mã UTF-8
    sys.stdout.reconfigure(encoding="utf-8")

    print("Đang xóa database cũ và tạo lại các bảng...")
    reset_database()

    db = SessionLocal()
    try:
        instructors = add_instructors(db)
        students = add_students(db)

        terms = {}
        for code, name, start_date, total_weeks in TERMS:
            terms[code] = Term(code=code, name=name, start_date=start_date, total_weeks=total_weeks)
            db.add(terms[code])

        for code, name, credits in COURSES:
            db.add(Course(course_code=code, course_name=name, credits=credits))

        rooms = {}
        for code, building, latitude, longitude in ROOMS:
            rooms[code] = Classroom(room_code=code, building=building, latitude=latitude, longitude=longitude,
                                    radius_m=ROOM_RADIUS_M)
            db.add(rooms[code])

        db.flush()  # ghi tạm xuống database để các khóa ngoại phía dưới tham chiếu được

        total_attendances = 0
        for term_code, class_code, course_code, instructor_code, room_code, class_type, weekday, start, end in CLASSES:
            schedule = ClassSchedule(
                term_code=term_code,
                class_code=class_code,
                course_code=course_code,
                instructor_id=instructors[instructor_code].id,
                room_code=room_code,
                class_type=class_type,
                weekday=weekday,
                start_time=start,
                end_time=end,
            )
            db.add(schedule)
            db.flush()

            # Mỗi lớp có ngẫu nhiên 7 đến 10 sinh viên
            class_students = random.sample(students, random.randint(7, 10))
            class_students.sort(key=lambda student: student.student_code)
            for student in class_students:
                db.add(Enrollment(class_code=schedule.class_code, student_id=student.id))

            total_attendances += add_attendances(db, terms[term_code], schedule, class_students, rooms[room_code])

        db.commit()
        
    finally:
        db.close()

    (IMAGE_DIR / "students").mkdir(parents=True, exist_ok=True)
    (IMAGE_DIR / "evidence").mkdir(parents=True, exist_ok=True)

    print(f"Xong! Đã tạo {len(INSTRUCTORS)} giảng viên, {len(STUDENTS)} sinh viên, {len(CLASSES)} lớp, "
          f"{total_attendances} bản ghi điểm danh.")
    print("\nTài khoản đăng nhập trang web (mật khẩu = số CCCD):")
    for info in INSTRUCTORS:
        print(f"  {info['instructor_code']}  /  {info['citizen_id']}   {info['full_name']} ({info['role']})")
    print("\nTài khoản app Android: tên đăng nhập = MSSV, mật khẩu = số CCCD, vd 20210012 / 001203001234")
    print("\nẢnh sinh viên: đặt vào thư mục", IMAGE_DIR / "students", "với tên <MSSV>.jpg, vd 20210012.jpg")
    print("Sau đó chạy:  python -m app.build_face_vectors   để tính vector khuôn mặt gốc cho app Android")
    build_face_vectors()

if __name__ == "__main__":
    main()

"""
TẠO BUỔI HỌC THỬ NGHIỆM ĐỂ THỬ APP ANDROID (check-in, QR, check-out)

Check-in chỉ mở quanh giờ vào học, check-out chỉ mở quanh giờ tan học, nên rất khó thử nếu phải chờ
đúng giờ của các lớp thật. Script này tạo (hoặc cập nhật) lớp "999998" của giảng viên GV1001,
có ĐỦ 10 sinh viên, học vào HÔM NAY, vào học sau vài phút nữa.

Chạy (trong thư mục backend):
    python -m app.demo_lesson          vào học sau 5 phút, buổi học dài 15 phút
    python -m app.demo_lesson 2 10     vào học sau 2 phút, buổi học dài 10 phút

Phòng học của lớp thử là "PHONG-THU", đặt ở giữa Bách khoa nhưng bán kính cho phép rất lớn (50 km),
để bạn ngồi ở nhà (trong Hà Nội) vẫn check-in được. Muốn thử chặn GPS thật thì sửa DEMO_RADIUS_M = 300.

Lớp thử lặp lại mọi tuần nên các tuần trước sẽ hiện "vắng" cả lớp. Chạy python -m app.seed để xóa nó.
"""
import sys
from datetime import datetime, timedelta

from app.config import VN_TIMEZONE
from app.database import SessionLocal
from app.lesson_utils import get_term_end_date, get_today
from app.models import Attendance, AttendanceHistory, CheckoutQrCode, ClassSchedule, Classroom, Course, Enrollment, Instructor, Student, Term

DEMO_CLASS_CODE = "999998"
DEMO_COURSE_CODE = "DEMO02"
DEMO_ROOM_CODE = "PHONG-THU"
DEMO_LATITUDE = 21.0050  # giữa khuôn viên Đại học Bách khoa Hà Nội
DEMO_LONGITUDE = 105.8432
DEMO_RADIUS_M = 50000  # 50 km


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # để cửa sổ lệnh Windows in được tiếng Việt có dấu

    minutes_until_start = 5
    lesson_minutes = 15
    if len(sys.argv) > 1:
        minutes_until_start = int(sys.argv[1])
    if len(sys.argv) > 2:
        lesson_minutes = int(sys.argv[2])

    now_vn = datetime.now(VN_TIMEZONE).replace(second=0, microsecond=0)
    start_time = now_vn + timedelta(minutes=minutes_until_start)
    end_time = start_time + timedelta(minutes=lesson_minutes)
    if end_time.date() != now_vn.date():
        print("Giờ học bị vắt qua 2 ngày (đang gần nửa đêm), hãy thử lại vào ban ngày.")
        return

    db = SessionLocal()
    try:
        # 1. Tìm kỳ học đang diễn ra
        today = get_today()
        term = None
        for t in db.query(Term).all():
            if t.start_date <= today <= get_term_end_date(t):
                term = t
        if term is None:
            print("Hôm nay không nằm trong kỳ học nào, không tạo được lớp thử.")
            return

        # 2. Tạo học phần và phòng học thử nghiệm nếu chưa có
        if db.get(Course, DEMO_COURSE_CODE) is None:
            db.add(Course(course_code=DEMO_COURSE_CODE, course_name="Lớp thử app Android", credits=1))
        room = db.get(Classroom, DEMO_ROOM_CODE)
        if room is None:
            room = Classroom(room_code=DEMO_ROOM_CODE, building="Thử")
            db.add(room)
        room.latitude = DEMO_LATITUDE
        room.longitude = DEMO_LONGITUDE
        room.radius_m = DEMO_RADIUS_M

        # 3. Tạo hoặc cập nhật lớp thử: học vào thứ của hôm nay
        instructor = db.query(Instructor).filter(Instructor.instructor_code == "GV1001").first()
        schedule = db.get(ClassSchedule, DEMO_CLASS_CODE)
        if schedule is None:
            schedule = ClassSchedule(class_code=DEMO_CLASS_CODE, course_code=DEMO_COURSE_CODE,
                                     instructor_id=instructor.id, room_code=DEMO_ROOM_CODE, class_type="LT")
            db.add(schedule)
        schedule.term_code = term.code
        schedule.weekday = today.isoweekday()
        schedule.start_time = start_time.time()
        schedule.end_time = end_time.time()
        db.flush()

        # 4. Cho cả 10 sinh viên vào lớp
        for student in db.query(Student).all():
            enrolled = (
                db.query(Enrollment)
                .filter(Enrollment.class_code == DEMO_CLASS_CODE, Enrollment.student_id == student.id)
                .first()
            )
            if enrolled is None:
                db.add(Enrollment(class_code=DEMO_CLASS_CODE, student_id=student.id))

        # 5. Xóa điểm danh và mã QR cũ của buổi hôm nay để thử lại từ đầu
        # Xóa lịch sử sửa điểm danh trước vì bảng attendance_histories có khóa ngoại trỏ tới attendances
        old_attendances = db.query(Attendance.id).filter(
            Attendance.class_code == DEMO_CLASS_CODE, Attendance.lesson_date == today
        ).all()
        attendance_ids = [row[0] for row in old_attendances]
        if attendance_ids:
            db.query(AttendanceHistory).filter(
                AttendanceHistory.attendance_id.in_(attendance_ids)
            ).delete(synchronize_session=False)

        db.query(Attendance).filter(
            Attendance.class_code == DEMO_CLASS_CODE, Attendance.lesson_date == today
        ).delete(synchronize_session=False)
        db.query(CheckoutQrCode).filter(
            CheckoutQrCode.class_code == DEMO_CLASS_CODE, CheckoutQrCode.lesson_date == today
        ).delete(synchronize_session=False)
        db.commit()

        print(f"Đã tạo lớp {DEMO_CLASS_CODE} hôm nay {start_time:%H:%M} - {end_time:%H:%M}, đủ 10 sinh viên.")
        print(f"  Check-in trên app:      {start_time - timedelta(minutes=10):%H:%M} - {start_time + timedelta(minutes=10):%H:%M}"
              f"  (sau {start_time:%H:%M} là đi muộn)")
        print(f"  Mở QR trên web (GV1001) và check-out trên app: "
              f"{end_time - timedelta(minutes=5):%H:%M} - {end_time + timedelta(minutes=5):%H:%M}")
    finally:
        db.close()


if __name__ == "__main__":
    main()

"""
TẠO LỚP THỬ NGHIỆM ĐỂ THỬ CHỨC NĂNG QR CHECK-OUT

QR chỉ mở được trong khoảng 5 phút trước đến 5 phút sau giờ tan học, nên rất khó thử nếu phải chờ
đúng giờ của các lớp thật. Script này tạo (hoặc cập nhật) lớp "999999" của giảng viên GV1001,
học vào thứ của HÔM NAY, giờ tan học là vài phút nữa.

Chạy (trong thư mục backend):   python -m app.demo_qr
                                python -m app.demo_qr 3     (tan học sau 3 phút)
Sau đó tải lại trang web, vào lớp 999999 để bấm "Mở QR".
"""
import random
import sys
from datetime import datetime, timedelta

from app.config import VN_TIMEZONE
from app.database import SessionLocal
from app.lesson_utils import get_checkin_status, get_lesson_start, get_term_end_date, get_today
from app.models import Attendance, CheckoutQrCode, ClassSchedule, Course, Enrollment, Instructor, Student, Term

DEMO_CLASS_CODE = "999999"
DEMO_COURSE_CODE = "DEMO01"


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # để cửa sổ lệnh Windows in được tiếng Việt có dấu

    minutes_until_end = 4
    if len(sys.argv) > 1:
        minutes_until_end = int(sys.argv[1])

    now_vn = datetime.now(VN_TIMEZONE).replace(second=0, microsecond=0)
    end_time = now_vn + timedelta(minutes=minutes_until_end)
    start_time = end_time - timedelta(minutes=90)  # buổi học dài 90 phút
    if start_time.date() != now_vn.date() or end_time.date() != now_vn.date():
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

        # 2. Tạo học phần thử nghiệm nếu chưa có
        if db.get(Course, DEMO_COURSE_CODE) is None:
            db.add(Course(course_code=DEMO_COURSE_CODE, course_name="Lớp thử chức năng QR check-out", credits=1))

        # 3. Tạo hoặc cập nhật lớp thử nghiệm: học vào thứ của hôm nay, tan học sau vài phút
        instructor = db.query(Instructor).filter(Instructor.instructor_code == "GV1001").first()
        schedule = (
            db.query(ClassSchedule)
            .filter(ClassSchedule.term_code == term.code, ClassSchedule.class_code == DEMO_CLASS_CODE)
            .first()
        )
        if schedule is None:
            schedule = ClassSchedule(term_code=term.code, class_code=DEMO_CLASS_CODE, course_code=DEMO_COURSE_CODE,
                                     instructor_id=instructor.id, room_code="D9-301", class_type="LT")
            db.add(schedule)
        schedule.weekday = today.isoweekday()
        schedule.start_time = start_time.time()
        schedule.end_time = end_time.time()
        db.flush()

        # 4. Cho cả 10 sinh viên vào lớp, xóa điểm danh cũ của hôm nay rồi giả lập check-in mới
        for student in db.query(Student).all():
            enrolled = (
                db.query(Enrollment)
                .filter(Enrollment.class_code == schedule.class_code, Enrollment.student_id == student.id)
                .first()
            )
            if enrolled is None:
                db.add(Enrollment(class_code=schedule.class_code, student_id=student.id))

        # Xóa điểm danh và mã QR cũ của buổi hôm nay để thử lại từ đầu
        db.query(Attendance).filter(
            Attendance.class_code == schedule.class_code, Attendance.lesson_date == today
        ).delete()
        db.query(CheckoutQrCode).filter(
            CheckoutQrCode.class_code == schedule.class_code, CheckoutQrCode.lesson_date == today
        ).delete()

        lesson_start = get_lesson_start(schedule, today)
        for student in db.query(Student).all():
            if random.random() < 0.8:  # 80% sinh viên đã check-in
                check_in = lesson_start + timedelta(minutes=random.randint(-8, 6))
                db.add(Attendance(
                    class_code=schedule.class_code, student_id=student.id, lesson_date=today,
                    status=get_checkin_status(schedule, today, check_in),
                    check_in_time=check_in, recorded_at=check_in,
                ))
        db.commit()

        open_qr = end_time - timedelta(minutes=5)
        print(f"Đã tạo lớp {DEMO_CLASS_CODE} (GV1001) hôm nay {start_time:%H:%M} - {end_time:%H:%M}.")
        print(f"Nút 'Mở QR' bấm được từ {open_qr:%H:%M} đến {end_time + timedelta(minutes=5):%H:%M}.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

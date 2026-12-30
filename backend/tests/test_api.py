"""
TEST CÁC API CỦA BACKEND

Mỗi hàm test_... là 1 kịch bản kiểm thử. Dữ liệu mẫu (fixture `data`) được tạo trong conftest.py.
Chạy:  pytest  (hoặc  pytest -v  để xem tên từng test)
"""
from datetime import datetime, timedelta

from app.config import VN_TIMEZONE

from app.lesson_utils import get_now
from app.models import Attendance, AttendanceHistory, CheckoutQrCode
from tests.conftest import PASSWORDS, login


def lesson_url(schedule, lesson_date):
    return "/api/lessons/" + schedule.class_code + "/" + lesson_date.isoformat()


def find_row(lesson_detail, student):
    """Tìm dòng của 1 sinh viên trong bảng sinh viên của popup buổi học."""
    for row in lesson_detail["students"]:
        if row["student_id"] == str(student.id):
            return row
    return None


# ---------------- Đăng nhập ----------------
def test_login(client, data):
    # Đúng mã cán bộ + mật khẩu (không phân biệt hoa thường ở mã cán bộ)
    response = client.post("/api/auth/login", data={"username": "gv_a", "password": PASSWORDS["GV_A"]})
    assert response.status_code == 200

    # Sai mật khẩu
    response = client.post("/api/auth/login", data={"username": "GV_A", "password": "sai-mat-khau"})
    assert response.status_code == 401

    # Tài khoản sinh viên không được vào trang web giảng viên
    response = client.post("/api/auth/login", data={"username": "SV1", "password": PASSWORDS["SV1"]})
    assert response.status_code == 403

    # Không có token thì không gọi được API cần đăng nhập
    assert client.get("/api/auth/me").status_code == 401

    me = client.get("/api/auth/me", headers=login(client, "ADMIN")).json()
    assert me["is_admin"] is True and me["full_name"] == "Giảng viên ADMIN"
    assert me["gender"] == "Nam"
    assert me["date_of_birth"] == "1985-01-01"
    assert me["phone"] == "0900000000"
    assert me["email"] == "admin@example.edu.vn"


# ---------------- Thời khóa biểu ----------------
def test_timetable_shows_only_my_classes(client, data):
    timetable = client.get("/api/timetable", headers=login(client, "GV_A")).json()
    assert [c["class_code"] for c in timetable["classes"]] == ["100001"]
    assert len(timetable["lessons"]) == 10  # kỳ test có 10 tuần -> lớp A có 10 buổi
    assert timetable["current_week"] == 4

    timetable = client.get("/api/timetable", headers=login(client, "ADMIN")).json()
    assert [c["class_code"] for c in timetable["classes"]] == ["100001", "100002"]


def test_timetable_counts(client, data):
    timetable = client.get("/api/timetable", headers=login(client, "GV_A")).json()
    lessons = {lesson["lesson_date"]: lesson for lesson in timetable["lessons"]}

    # Buổi tuần trước đã kết thúc: 1 có mặt, 2 sinh viên không có bản ghi -> tính là vắng
    last_week = lessons[data.last_week.isoformat()]
    assert last_week["counts"]["present"] == 1 and last_week["counts"]["absent"] == 2

    # Buổi hôm nay đã qua giờ check-in: chưa ai check-in -> 3 sinh viên "vắng không phép"
    assert lessons[data.today.isoformat()]["counts"]["absent"] == 3
    assert lessons[data.today.isoformat()]["counts"]["not_yet"] == 0


# ---------------- Chi tiết buổi học ----------------
def test_checkin_and_checkout_status(client, data, db):
    """Kịch bản check-in / check-out:
    - Không check-in (sau khi hết giờ check-in)                  -> ABSENT ngay
    - Check-in đúng giờ HOẶC muộn, chưa check-out (trong giờ)   -> CHECKED_IN (chưa hiện LATE/PRESENT)
    - Check-in muộn và check-out hợp lệ                         -> LATE
    - Check-in nhưng hết giờ check-out vẫn không check-out      -> ABSENT
    - Giảng viên sửa tay                                        -> giữ nguyên trạng thái đã sửa
    """
    headers = login(client, "GV_A")
    student_1, student_2, student_3 = data.students[0], data.students[1], data.students[2]
    start_today = datetime.combine(data.today, data.class_a.start_time, tzinfo=VN_TIMEZONE)

    # Buổi hôm nay (đã qua giờ check-in, đang trong khung giờ check-out)
    db.add(Attendance(
        class_code=data.class_a.class_code, student_id=student_1.id, lesson_date=data.today, status="PRESENT",
        check_in_time=start_today - timedelta(minutes=5), recorded_at=start_today - timedelta(minutes=5),
    ))
    late_attendance = Attendance(
        class_code=data.class_a.class_code, student_id=student_2.id, lesson_date=data.today, status="LATE",
        check_in_time=start_today + timedelta(minutes=5), recorded_at=start_today + timedelta(minutes=5),
    )
    db.add(late_attendance)
    # Buổi tuần trước (đã hết giờ check-out): sinh viên 2 check-in nhưng không check-out
    start_last_week = datetime.combine(data.last_week, data.class_a.start_time, tzinfo=VN_TIMEZONE)
    db.add(Attendance(
        class_code=data.class_a.class_code, student_id=student_2.id, lesson_date=data.last_week, status="PRESENT",
        check_in_time=start_last_week, recorded_at=start_last_week,
    ))
    db.commit()

    today_detail = client.get(lesson_url(data.class_a, data.today), headers=headers).json()
    assert find_row(today_detail, student_1)["status"] == "CHECKED_IN"
    assert find_row(today_detail, student_2)["status"] == "CHECKED_IN"
    assert find_row(today_detail, student_3)["status"] == "ABSENT"
    assert today_detail["counts"]["checked_in"] == 2
    assert today_detail["counts"]["late"] == 0
    assert today_detail["counts"]["absent"] == 1

    # Sinh viên 2 check-out hợp lệ -> chốt trạng thái LATE
    late_attendance.check_out_time = get_now()
    db.commit()
    today_detail = client.get(lesson_url(data.class_a, data.today), headers=headers).json()
    assert find_row(today_detail, student_2)["status"] == "LATE"
    assert today_detail["counts"]["checked_in"] == 1 and today_detail["counts"]["late"] == 1

    last_week_detail = client.get(lesson_url(data.class_a, data.last_week), headers=headers).json()
    assert find_row(last_week_detail, student_2)["status"] == "ABSENT"

    # Giảng viên sửa tay thành có mặt -> giữ nguyên có mặt dù không có giờ check-out
    change = {"changes": [{"student_id": str(student_2.id), "status": "PRESENT"}]}
    response = client.put(lesson_url(data.class_a, data.last_week) + "/attendance", json=change, headers=headers)
    assert find_row(response.json(), student_2)["status"] == "PRESENT"


def test_lesson_detail(client, data):
    detail = client.get(lesson_url(data.class_a, data.last_week), headers=login(client, "GV_A")).json()
    assert detail["week"] == 3 and detail["lessons_so_far"] == 3 and detail["can_edit"] is True

    student_1 = find_row(detail, data.students[0])
    assert student_1["status"] == "PRESENT" and student_1["totals"]["present"] == 1
    # Tuần 1, 2, 3 đều đã kết thúc mà sinh viên 2 không có bản ghi nào -> 3 buổi vắng
    student_2 = find_row(detail, data.students[1])
    assert student_2["status"] == "ABSENT" and student_2["attendance"] is None
    assert student_2["totals"]["absent"] == 3
    # history: ghi lại từng buổi vắng theo tuần 1, 2, 3
    assert [item["week"] for item in student_2["history"]] == [1, 2, 3]
    assert all(item["status"] == "ABSENT" for item in student_2["history"])


def test_lesson_permissions(client, data):
    # Giảng viên B không xem được lớp của giảng viên A
    response = client.get(lesson_url(data.class_a, data.today), headers=login(client, "GV_B"))
    assert response.status_code == 403
    # Admin thì xem được
    response = client.get(lesson_url(data.class_a, data.today), headers=login(client, "ADMIN"))
    assert response.status_code == 200
    # Ngày không phải buổi học của lớp (ngày mai) -> 404
    response = client.get(lesson_url(data.class_a, data.today + timedelta(days=1)), headers=login(client, "GV_A"))
    assert response.status_code == 404


# ---------------- Sửa điểm danh ----------------
def test_lecturer_updates_status(client, data, db):
    headers = login(client, "GV_A")
    student_2 = data.students[1]

    # Buổi học tuần sau chưa bắt đầu -> chưa được sửa
    change = {"changes": [{"student_id": str(student_2.id), "status": "PRESENT"}]}
    response = client.put(lesson_url(data.class_a, data.next_week) + "/attendance", json=change, headers=headers)
    assert response.status_code == 400

    # Buổi tuần trước: đổi sinh viên 2 thành vắng có phép.
    # Giảng viên gửi kèm giờ check-in thì server bỏ qua (chỉ admin mới được sửa giờ).
    change = {"changes": [{"student_id": str(student_2.id), "status": "EXCUSED", "check_in_time": "06:50"}]}
    response = client.put(lesson_url(data.class_a, data.last_week) + "/attendance", json=change, headers=headers)
    assert response.status_code == 200
    row = find_row(response.json(), student_2)
    assert row["status"] == "EXCUSED"
    assert row["attendance"]["check_in_time"] is None
    assert row["attendance"]["updated_by_name"] == "Giảng viên GV_A"

    histories = db.query(AttendanceHistory).all()
    assert len(histories) == 1
    assert histories[0].old_status is None and histories[0].new_status == "EXCUSED"

    # Gửi lại đúng trạng thái cũ -> không có gì thay đổi -> không ghi thêm lịch sử
    client.put(lesson_url(data.class_a, data.last_week) + "/attendance", json=change, headers=headers)
    assert db.query(AttendanceHistory).count() == 1

    # Sinh viên 4 không thuộc lớp A
    change = {"changes": [{"student_id": str(data.students[3].id), "status": "PRESENT"}]}
    response = client.put(lesson_url(data.class_a, data.last_week) + "/attendance", json=change, headers=headers)
    assert response.status_code == 400


def test_admin_updates_details(client, data, db):
    student_1 = data.students[0]
    change = {"changes": [{
        "student_id": str(student_1.id), "status": "LATE",
        "check_in_time": "06:52", "check_out_time": "10:03", "leave_reason": None,
    }]}
    response = client.put(lesson_url(data.class_a, data.last_week) + "/attendance", json=change,
                          headers=login(client, "ADMIN"))
    assert response.status_code == 200
    info = find_row(response.json(), student_1)["attendance"]
    assert info["status"] == "LATE"
    assert "06:52" in info["check_in_time"] and "10:03" in info["check_out_time"]

    history = db.query(AttendanceHistory).one()
    assert "Có mặt -> Đi muộn" in history.description
    assert "Giờ check-in: 06:40 -> 06:52" in history.description


# ---------------- QR check-out ----------------
def test_qr_opens_only_once(client, data, db):
    headers = login(client, "GV_A")
    url = lesson_url(data.class_a, data.today) + "/qr"

    # Lần đầu: tạo mã mới, sống 20 giây
    first = client.post(url, headers=headers)
    assert first.status_code == 200
    assert first.json()["lifetime_seconds"] == 20

    # Mở lại khi mã còn hạn -> trả lại đúng mã cũ
    second = client.post(url, headers=headers)
    assert second.json()["code"] == first.json()["code"]

    # Cho mã hết hạn -> không mở lại được nữa
    qr_code = db.query(CheckoutQrCode).one()
    qr_code.expires_at = get_now() - timedelta(seconds=1)
    db.commit()
    third = client.post(url, headers=headers)
    assert third.status_code == 400

    # Buổi tuần trước đã quá giờ mở QR
    response = client.post(lesson_url(data.class_a, data.last_week) + "/qr", headers=headers)
    assert response.status_code == 400


def test_edit_only_after_checkout_finished(client, data, db):
    """Giảng viên chỉ sửa được điểm danh sau khi hết khung giờ check-out hợp lệ."""
    headers = login(client, "GV_A")
    change = {"changes": [{"student_id": str(data.students[0].id), "status": "PRESENT"}]}
    edit_url = lesson_url(data.class_a, data.today) + "/attendance"

    # Sinh viên 1 đã check-in đúng giờ, đang chờ check-out
    db.add(Attendance(
        class_code=data.class_a.class_code, lesson_date=data.today, student_id=data.students[0].id,
        status="PRESENT", check_in_time=get_now() - timedelta(minutes=60), recorded_at=get_now() - timedelta(minutes=60),
    ))
    db.commit()

    # Buổi hôm nay đang trong khung giờ check-out, chưa mở QR -> chưa được sửa
    detail = client.get(lesson_url(data.class_a, data.today), headers=headers).json()
    assert detail["can_edit"] is False
    assert client.put(edit_url, json=change, headers=headers).status_code == 400

    # Mở QR rồi cho QR hết 20 giây, nhưng VẪN trong khung giờ check-out -> vẫn chưa được sửa
    # và sinh viên đã check-in giữ nguyên trạng thái CHECKED_IN (không bị đổi thành vắng)
    client.post(lesson_url(data.class_a, data.today) + "/qr", headers=headers)
    qr_code = db.query(CheckoutQrCode).one()
    qr_code.expires_at = get_now() - timedelta(seconds=1)
    db.commit()

    detail = client.get(lesson_url(data.class_a, data.today), headers=headers).json()
    assert detail["can_edit"] is False
    assert find_row(detail, data.students[0])["status"] == "CHECKED_IN"
    # Sinh viên 2 và 3 đã quá giờ check-in mà không check-in -> tính ABSENT luôn (không còn not_yet)
    assert detail["counts"]["checked_in"] == 1 and detail["counts"]["absent"] == 2 and detail["counts"]["not_yet"] == 0
    assert client.put(edit_url, json=change, headers=headers).status_code == 400

    # Buổi tuần trước đã quá khung giờ check-out -> hết thời gian check-out -> được sửa, sinh viên chưa đủ bước thành vắng
    past_url = lesson_url(data.class_a, data.last_week)
    past_detail = client.get(past_url, headers=headers).json()
    assert past_detail["can_edit"] is True
    assert past_detail["counts"]["absent"] == 2 and past_detail["counts"]["not_yet"] == 0
    assert client.put(past_url + "/attendance", json=change, headers=headers).status_code == 200


# ---------------- Hồ sơ sinh viên ----------------
def test_student_profile_permissions(client, data):
    headers = login(client, "GV_A")
    response = client.get("/api/students/" + str(data.students[0].id), headers=headers)
    assert response.status_code == 200
    assert response.json()["school_email"] == "sv1@sis.example.edu.vn"

    # Sinh viên 4 chỉ học lớp của giảng viên B
    response = client.get("/api/students/" + str(data.students[3].id), headers=headers)
    assert response.status_code == 403
    response = client.get("/api/students/" + str(data.students[3].id), headers=login(client, "ADMIN"))
    assert response.status_code == 200

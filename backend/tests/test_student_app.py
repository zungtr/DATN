"""
TEST CÁC API CỦA APP ANDROID (routers/student_app.py)

Dữ liệu mẫu (fixture `data`) giống test_api.py, xem conftest.py:
    - Lớp A (sinh viên 1, 2, 3) học HÔM NAY, vào học cách đây 60 phút, tan học sau 3 phút nữa
      -> đang trong khung giờ check-out / mở QR.
    - Sinh viên 1: tài khoản "SV1", MSSV "20210001".
Chạy:  pytest tests/test_student_app.py -v
"""
from datetime import datetime, timedelta

from app.config import FACE_MATCH_THRESHOLD, VN_TIMEZONE
from app.lesson_utils import get_now
from app.models import Attendance
from tests.conftest import PASSWORDS, login

# Tọa độ phòng D9-301 trong dữ liệu test và 1 tọa độ ở xa (Hồ Gươm, cách khoảng 2.5 km)
ROOM_LATITUDE = 21.004
ROOM_LONGITUDE = 105.843
FAR_LATITUDE = 21.0287
FAR_LONGITUDE = 105.8524

# 1 vector khuôn mặt giả (128 số) để sinh viên "có dữ liệu khuôn mặt gốc"
FAKE_VECTOR = [0.1] * 128


def student_login(client, number):
    """Sinh viên số `number` đăng nhập app, trả về header chứa token."""
    username = "SV" + str(number)
    password = PASSWORDS.get(username, "00000000000" + str(number))
    response = client.post("/api/student/login", data={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}


def lesson_url(schedule, lesson_date):
    return "/api/student/lessons/" + schedule.class_code + "/" + lesson_date.isoformat()


def good_request(student_code="20210001"):
    """Dữ liệu check-in hợp lệ: đúng MSSV, đứng trong phòng học, khuôn mặt khớp."""
    return {
        "student_code": student_code,
        "latitude": ROOM_LATITUDE,
        "longitude": ROOM_LONGITUDE,
        "face_score": FACE_MATCH_THRESHOLD + 0.2,
    }


def move_class_a_to_checkin_time(db, data, minutes_after_start):
    """Đổi giờ học của lớp A để lúc này đang trong khung check-in.
    minutes_after_start = 2 nghĩa là giờ vào học là 2 phút trước (check-in sẽ bị tính là muộn)."""
    now_vn = datetime.now(VN_TIMEZONE)
    start = now_vn - timedelta(minutes=minutes_after_start)
    data.class_a.start_time = start.time().replace(second=0, microsecond=0)
    data.class_a.end_time = (now_vn + timedelta(minutes=3)).time().replace(second=0, microsecond=0)
    db.commit()


def give_face_vector(db, student):
    student.main_vector_image = FAKE_VECTOR
    db.commit()


# ---------------- Đăng nhập, hồ sơ ----------------
def test_student_login_and_profile(client, data, db):
    headers = student_login(client, 1)

    # Giảng viên không đăng nhập được app sinh viên, và ngược lại
    response = client.post("/api/student/login", data={"username": "GV_A", "password": PASSWORDS["GV_A"]})
    assert response.status_code == 403
    assert client.get("/api/auth/me", headers=headers).status_code == 403
    assert client.get("/api/student/me", headers=login(client, "GV_A")).status_code == 403

    me = client.get("/api/student/me", headers=headers).json()
    assert me["student_code"] == "20210001"
    assert me["main_vector_image"] is None
    assert me["face_threshold"] == FACE_MATCH_THRESHOLD

    give_face_vector(db, data.students[0])
    me = client.get("/api/student/me", headers=headers).json()
    assert len(me["main_vector_image"]) == 128


# ---------------- Thời khóa biểu ----------------
def test_student_timetable(client, data):
    # Sinh viên 3 học cả lớp A và lớp B
    timetable = client.get("/api/student/timetable", headers=student_login(client, 3)).json()
    assert sorted([c["class_code"] for c in timetable["classes"]]) == ["100001", "100002"]
    assert len(timetable["lessons"]) == 20  # 2 lớp x 10 tuần
    assert timetable["current_week"] == 4

    # Sinh viên 1 chỉ học lớp A. Buổi tuần trước: có mặt. Sinh viên 2 buổi đó không có bản ghi -> vắng.
    timetable = client.get("/api/student/timetable", headers=student_login(client, 1)).json()
    assert [c["class_code"] for c in timetable["classes"]] == ["100001"]
    lessons = {lesson["lesson_date"]: lesson for lesson in timetable["lessons"]}
    assert lessons[data.last_week.isoformat()]["status"] == "PRESENT"
    assert lessons[data.today.isoformat()]["status"] == "ABSENT"  # đã quá giờ check-in mà không check-in
    assert lessons[data.next_week.isoformat()]["status"] is None  # buổi tuần sau chưa diễn ra

    timetable = client.get("/api/student/timetable", headers=student_login(client, 2)).json()
    lessons = {lesson["lesson_date"]: lesson for lesson in timetable["lessons"]}
    assert lessons[data.last_week.isoformat()]["status"] == "ABSENT"

    # Sinh viên 1 không xem được buổi học của lớp B (không học lớp đó)
    response = client.get(lesson_url(data.class_b, data.today), headers=student_login(client, 1))
    assert response.status_code == 403


# ---------------- Check-in ----------------
def test_check_in(client, data, db):
    headers = student_login(client, 1)
    url = lesson_url(data.class_a, data.today) + "/check-in"
    give_face_vector(db, data.students[0])

    # Lớp A vào học từ 60 phút trước -> đã hết giờ check-in
    response = client.post(url, json=good_request(), headers=headers)
    assert response.status_code == 400 and "Chỉ check-in được" in response.json()["detail"]

    # Đổi giờ học: vào học cách đây 2 phút -> đang trong khung check-in
    move_class_a_to_checkin_time(db, data, 2)

    # Sai MSSV
    response = client.post(url, json=good_request("20219999"), headers=headers)
    assert response.status_code == 400 and "Mã số sinh viên" in response.json()["detail"]

    # Ở xa phòng học
    request = good_request()
    request["latitude"] = FAR_LATITUDE
    request["longitude"] = FAR_LONGITUDE
    response = client.post(url, json=request, headers=headers)
    assert response.status_code == 400 and "vượt quá" in response.json()["detail"]

    # Khuôn mặt không đủ giống
    request = good_request()
    request["face_score"] = FACE_MATCH_THRESHOLD - 0.1
    response = client.post(url, json=request, headers=headers)
    assert response.status_code == 400 and "Khuôn mặt" in response.json()["detail"]

    # Hợp lệ: check-in sau giờ vào học 2 phút -> DB ghi LATE, nhưng chưa check-out nên hiển thị CHECKED_IN
    response = client.post(url, json=good_request(), headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "CHECKED_IN"
    assert response.json()["check_in_time"] is not None
    saved = db.query(Attendance).filter(
        Attendance.class_code == data.class_a.class_code,
        Attendance.lesson_date == data.today,
        Attendance.student_id == data.students[0].id,
    ).one()
    assert saved.status == "LATE"

    # Không check-in được lần 2
    response = client.post(url, json=good_request(), headers=headers)
    assert response.status_code == 400 and "đã check-in" in response.json()["detail"]


def test_check_in_without_face_vector(client, data, db):
    move_class_a_to_checkin_time(db, data, 2)
    url = lesson_url(data.class_a, data.today) + "/check-in"
    response = client.post(url, json=good_request(), headers=student_login(client, 1))
    assert response.status_code == 400 and "khuôn mặt gốc" in response.json()["detail"]


# ---------------- Check-out ----------------
def test_check_out_with_qr(client, data, db):
    headers = student_login(client, 1)
    url = lesson_url(data.class_a, data.today)
    give_face_vector(db, data.students[0])

    # Chưa check-in thì không check-out được
    response = client.post(url + "/verify-qr", json={"code": "abc"}, headers=headers)
    assert response.status_code == 400 and "chưa check-in" in response.json()["detail"]

    # Sinh viên 1 đã check-in đúng giờ (thêm thẳng vào database cho nhanh)
    check_in_time = get_now() - timedelta(minutes=65)
    db.add(Attendance(
        class_code=data.class_a.class_code, student_id=data.students[0].id, lesson_date=data.today,
        status="PRESENT", check_in_time=check_in_time, recorded_at=check_in_time,
    ))
    db.commit()

    # Giảng viên chưa mở QR
    response = client.post(url + "/verify-qr", json={"code": "abc"}, headers=headers)
    assert response.status_code == 400 and "chưa mở" in response.json()["detail"]

    # Giảng viên mở QR trên trang web
    qr = client.post("/api/lessons/100001/" + data.today.isoformat() + "/qr", headers=login(client, "GV_A")).json()

    # Sai mã
    response = client.post(url + "/verify-qr", json={"code": "sai-ma"}, headers=headers)
    assert response.status_code == 400 and "không đúng" in response.json()["detail"]

    # Đúng mã -> nhận vé check-out
    response = client.post(url + "/verify-qr", json={"code": qr["code"]}, headers=headers)
    assert response.status_code == 200, response.text
    ticket = response.json()["ticket"]

    # Vé check-out không dùng thay token đăng nhập được
    assert client.get("/api/student/me", headers={"Authorization": "Bearer " + ticket}).status_code == 401

    # Check-out với vé giả -> lỗi
    request = good_request()
    request["ticket"] = "ve-gia"
    response = client.post(url + "/check-out", json=request, headers=headers)
    assert response.status_code == 400 and "QR" in response.json()["detail"]

    # Check-out với vé thật -> thành công, trạng thái vẫn là có mặt (check-out không đổi status)
    request["ticket"] = ticket
    response = client.post(url + "/check-out", json=request, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "PRESENT"
    assert response.json()["check_out_time"] is not None

    # Không check-out được lần 2
    response = client.post(url + "/check-out", json=request, headers=headers)
    assert response.status_code == 400 and "đã check-out" in response.json()["detail"]


def test_ticket_belongs_to_one_student(client, data, db):
    """Vé check-out của sinh viên 1 không dùng được cho sinh viên 2."""
    url = lesson_url(data.class_a, data.today)
    check_in_time = get_now() - timedelta(minutes=65)
    for student in data.students[0:2]:
        student.main_vector_image = FAKE_VECTOR
        db.add(Attendance(
            class_code=data.class_a.class_code, student_id=student.id, lesson_date=data.today,
            status="PRESENT", check_in_time=check_in_time, recorded_at=check_in_time,
        ))
    db.commit()

    qr = client.post("/api/lessons/100001/" + data.today.isoformat() + "/qr", headers=login(client, "GV_A")).json()
    ticket = client.post(url + "/verify-qr", json={"code": qr["code"]}, headers=student_login(client, 1)).json()["ticket"]

    request = good_request("20210002")
    request["ticket"] = ticket
    response = client.post(url + "/check-out", json=request, headers=student_login(client, 2))
    assert response.status_code == 400


# ---------------- Xin nghỉ ----------------
def test_leave_request(client, data):
    headers = student_login(client, 1)

    # Buổi hôm nay đã bắt đầu -> không xin nghỉ được
    response = client.post(lesson_url(data.class_a, data.today) + "/leave", json={"reason": "Ốm"}, headers=headers)
    assert response.status_code == 400 and "trước giờ vào học" in response.json()["detail"]

    # Buổi tuần sau: được xin nghỉ, kèm đường link minh chứng
    url = lesson_url(data.class_a, data.next_week) + "/leave"
    drive_link = "https://drive.google.com/file/d/abc123/view"
    response = client.post(url, json={"reason": "  ", "evidence_url": drive_link}, headers=headers)
    assert response.status_code == 400  # lý do để trống

    # Đường link không hợp lệ -> bị từ chối
    response = client.post(url, json={"reason": "Ốm", "evidence_url": "khong-phai-link"}, headers=headers)
    assert response.status_code == 400

    # Link hợp lệ nhưng thiếu https:// -> tự thêm https://
    response = client.post(url, json={"reason": "Ốm, có giấy khám bệnh", "evidence_url": "drive.google.com/file/d/abc123/view"}, headers=headers)
    assert response.status_code == 200, response.text
    lesson = response.json()
    assert lesson["status"] == "EXCUSED"
    assert lesson["leave_reason"] == "Ốm, có giấy khám bệnh"
    assert lesson["leave_evidence_url"] == drive_link

    # Không gửi đơn lần 2
    response = client.post(url, json={"reason": "Ốm"}, headers=headers)
    assert response.status_code == 400


def test_update_and_cancel_leave(client, data):
    headers = student_login(client, 1)
    url = lesson_url(data.class_a, data.next_week) + "/leave"

    # Chưa xin nghỉ thì không sửa, không hủy được
    assert client.put(url, json={"reason": "Ốm"}, headers=headers).status_code == 400
    assert client.delete(url, headers=headers).status_code == 400

    old_link = "https://drive.google.com/file/d/old/view"
    response = client.post(url, json={"reason": "Ốm", "evidence_url": old_link}, headers=headers)
    assert response.status_code == 200, response.text

    # Sửa kèm đường link mới -> cập nhật link mới. Lý do hoặc link sai thì bị từ chối.
    new_link = "https://1drv.ms/b/s!newlink"
    assert client.put(url, json={"reason": " "}, headers=headers).status_code == 400
    assert client.put(url, json={"reason": "Ốm", "evidence_url": "sai-link"}, headers=headers).status_code == 400
    response = client.put(url, json={"reason": "  Về quê có việc gia đình ", "evidence_url": new_link}, headers=headers)
    assert response.status_code == 200, response.text
    lesson = response.json()
    assert lesson["status"] == "EXCUSED"
    assert lesson["leave_reason"] == "Về quê có việc gia đình"
    assert lesson["leave_evidence_url"] == new_link

    # Sửa và xóa đường link minh chứng (None)
    response = client.put(url, json={"reason": "Ốm", "evidence_url": None}, headers=headers)
    assert response.status_code == 200
    assert response.json()["leave_evidence_url"] is None

    # Sinh viên khác không đụng được vào đơn của mình (sinh viên 2 chưa xin nghỉ buổi này)
    assert client.delete(url, headers=student_login(client, 2)).status_code == 400

    # Hủy đơn: xóa bản ghi, buổi học trở lại "chưa điểm danh"
    response = client.delete(url, headers=headers)
    assert response.status_code == 200, response.text
    lesson = response.json()
    assert lesson["status"] is None and lesson["leave_reason"] is None and lesson["leave_evidence_url"] is None

    # Hủy rồi thì xin nghỉ lại được
    response = client.post(url, json={"reason": "Ốm lại"}, headers=headers)
    assert response.status_code == 200
    client.delete(url, headers=headers)

    # Buổi hôm nay đã bắt đầu -> không sửa, không hủy được
    today_url = lesson_url(data.class_a, data.today) + "/leave"
    response = client.delete(today_url, headers=headers)
    assert response.status_code == 400 and "trước giờ vào học" in response.json()["detail"]

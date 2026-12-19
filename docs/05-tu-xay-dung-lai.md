# Bài 5. Tự xây dựng lại project và bài tập

Cách học tốt nhất là **tự viết lại từ đầu** trong 1 thư mục trống, chỉ mở code gốc khi bí.
Lộ trình dưới đây chia thành 10 bước nhỏ. Mỗi bước có **mục tiêu**, **việc cần làm** và **cách tự kiểm tra**.
Làm xong bước nào chạy được bước đó rồi mới sang bước sau.

---

## Phần A. Lộ trình 10 bước

### Bước 1. Khởi tạo backend và "Hello"
- Tạo `backend/`, virtualenv, `pip install fastapi uvicorn[standard]`.
- Viết `app/main.py` có `GET /api/health` trả `{"status": "ok"}`.
- **Kiểm tra:** `uvicorn app.main:app --reload`, mở http://localhost:8000/api/health và http://localhost:8000/docs.

### Bước 2. Kết nối database và tạo bảng
- Cài `sqlalchemy psycopg2-binary python-dotenv`. Viết `config.py`, `database.py`.
- Viết `models.py` với **3 bảng trước**: `users`, `instructors`, `terms`.
- Viết `seed.py` tối giản: drop schema → `create_all` → thêm 1 giảng viên.
- **Kiểm tra:** mở pgAdmin thấy 3 bảng và 1 dòng dữ liệu.

### Bước 3. Đăng nhập
- Cài `bcrypt PyJWT python-multipart`. Viết `security.py` (`hash_password`, `check_password`, `create_token`,
  `read_token`, `get_current_user`).
- Viết `routers/auth.py` với `POST /api/auth/login` và `GET /api/auth/me`.
- **Kiểm tra:** ở `/docs`, bấm "Authorize", đăng nhập, gọi `/api/auth/me` thấy tên giảng viên. Thử sai mật khẩu thấy 401.

### Bước 4. Đủ 11 bảng và dữ liệu mẫu
- Thêm các bảng còn lại vào `models.py` (xem bài 2), thêm dữ liệu mẫu vào `seed.py` (chưa cần điểm danh).
- **Kiểm tra:** chạy các câu SQL 1, 2 ở bài 2 mục 5 ra đúng kết quả.

### Bước 5. Thời khóa biểu
- Viết `lesson_utils.py`: bắt đầu với `get_lesson_date`, `get_week_number`, `get_lesson_start`, `get_lesson_end`.
  Tự tính tay vài ngày (như bảng ở bài 2 mục 4) rồi so với kết quả hàm.
- Viết `schemas.py` phần thời khóa biểu và `routers/timetable.py`.
- **Kiểm tra:** `GET /api/timetable` trả 18 buổi cho mỗi lớp, ngày học đúng thứ.

### Bước 6. Điểm danh giả lập và chi tiết buổi học
- Thêm `add_attendances()` vào `seed.py`.
- Viết `get_display_status`, `count_lesson_statuses` và `GET /api/lessons/{class_code}/{lesson_date}`.
- **Kiểm tra:** so sánh kết quả API với câu SQL 3 ở bài 2. Sinh viên không có bản ghi ở buổi đã qua phải hiện ABSENT.

### Bước 7. Sửa điểm danh, QR, hồ sơ sinh viên + test
- Viết `PUT .../attendance` (nhớ bảng lịch sử), `POST .../qr`, `GET /api/students/{id}`.
- Viết `tests/` (copy `conftest.py`, viết lại từng test theo ý hiểu của bạn).
- **Kiểm tra:** `pytest` xanh hết. Đây là lúc backend **hoàn chỉnh**.

### Bước 8. Khởi tạo frontend, trang đăng nhập
- `npm create vite@latest frontend -- --template vue-ts`, cài `axios vue-router`, cài Tailwind theo hướng dẫn của Tailwind cho Vite.
- Cấu hình proxy trong `vite.config.ts`. Viết `api.ts` (chỉ `loginApi`, `getMe`), `auth.ts`, `router.ts`, `LoginView.vue`.
- **Kiểm tra:** đăng nhập được, F12 → Application → Local Storage thấy `token`.

### Bước 9. Trang chủ: thời khóa biểu
- Viết `types.ts`, `utils.ts`, `clock.ts`. Viết `HomeView.vue` hiển thị **tạm** danh sách buổi học dạng `<ul>` cho đơn giản.
- Lần lượt thay bằng `ClassTable`, `ClassLessonsModal`, rồi `MonthCalendar`, cuối cùng `WeekCalendar` (khó nhất vì phải tính vị trí).
- **Kiểm tra:** đổi kỳ, đổi tuần, tìm kiếm đều chạy.

### Bước 10. Popup điểm danh và QR
- `StatusIcon` → `LessonModal` (chỉ xem) → `AttendancePopover` → `StudentModal` → chế độ sửa (`drafts`) → `QrButton` → `QrModal`.
- **Kiểm tra:** chạy `python -m app.demo_qr`, mở QR, đếm ngược 20 giây; sửa điểm danh và thấy dòng mới trong `attendance_histories`.

---

## Phần B. Bài tập mở rộng (từ dễ đến khó)

### B1. Dễ: hiện cột "Giờ check-in" trong bảng sinh viên
Dữ liệu đã có trong `row.attendance.check_in_time`. Chỉ sửa `LessonModal.vue` (thêm `<th>` và `<td>`, dùng `formatTime`).

### B2. Dễ: đổi quy định QR thành 30 giây
Sửa đúng 1 dòng ở `config.py`. Chạy lại test: test nào kiểm tra số 20? Sửa test cho khớp.
Bài học: hằng số đặt 1 chỗ thì sửa rất nhẹ nhàng.

### B3. Trung bình: xem lịch sử sửa điểm danh
- Backend: `GET /api/lessons/{class_code}/{lesson_date}/histories` trả danh sách
  `{changed_at, changed_by_name, student_code, description}`, mới nhất trước.
- Frontend: nút "Lịch sử" trong `LessonModal`, bấm thì hiện bảng.
- Nhớ kiểm tra quyền bằng `get_schedule_for_user`. Viết 1 test cho API mới.

### B4. Trung bình: xuất danh sách điểm danh ra file CSV
API trả về file CSV gồm MSSV, họ tên và 4 cột tổng số buổi. Gợi ý: dùng thư viện `csv` của Python và `StreamingResponse`
(hoặc `Response(content=..., media_type="text/csv")`).

### B5. Khó: API cho app Android

> **Project đã làm phần này** trong `backend/app/routers/student_app.py`, giải thích ở [bài 9](09-ket-noi-app-voi-he-thong.md).
> Hãy tự làm theo gợi ý dưới đây trước, rồi so với bản của project. Bản của project khác gợi ý ở 3 điểm:
> gửi `face_score` (độ giống) thay vì `face_matched`; ảnh minh chứng gửi dạng base64 trong JSON thay vì form;
> và dùng "vé check-out" (1 JWT) thay vì thêm cột `qr_verified_at`, vì không được đổi database.

Gợi ý thiết kế ban đầu:

| API | Việc |
|---|---|
| `POST /api/student/login` | Như login của giảng viên nhưng chỉ cho `role = 'STUDENT'` |
| `GET /api/student/me` | Hồ sơ sinh viên + `main_vector_image` để app so khớp khuôn mặt |
| `GET /api/student/timetable` | Các lớp sinh viên học (qua `enrollments`) và các buổi học |
| `POST /api/student/lessons/{class_code}/{lesson_date}/check-in` | Body: `latitude`, `longitude`, `face_matched` |
| `POST /api/student/lessons/{class_code}/{lesson_date}/verify-qr` | Body: `code`. Kiểm tra mã QR |
| `POST /api/student/lessons/{class_code}/{lesson_date}/check-out` | Body: `latitude`, `longitude`, `face_matched`, `code` |
| `POST /api/student/lessons/{class_code}/{lesson_date}/leave` | Form: `reason`, file `evidence` (không bắt buộc) |

Khung xử lý check-in (tự viết đầy đủ):

```python
@router.post("/lessons/{class_code}/{lesson_date}/check-in")
def check_in(class_code: str, lesson_date: date, request: CheckInRequest,
             db: Session = Depends(get_db), student: Student = Depends(get_current_student)):
    schedule = db.get(ClassSchedule, class_code)
    # 1. Sinh viên có trong lớp không? (enrollments)
    # 2. lesson_date có đúng là buổi học không? (is_real_lesson)
    # 3. Đang trong khung check-in không? (get_checkin_window)
    # 4. Đã check-in buổi này chưa? (attendances)
    # 5. Vị trí có trong bán kính phòng học không? (distance_in_meters <= classroom.radius_m)
    # 6. Khuôn mặt đã khớp trên điện thoại chưa? (request.face_matched)
    # 7. Tạo Attendance: status = get_checkin_status(...), check_in_time = now, lưu tọa độ
```

Khoảng cách giữa 2 tọa độ GPS (công thức Haversine):

```python
import math

def distance_in_meters(lat1, lon1, lat2, lon2):
    earth_radius = 6371000  # mét
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * earth_radius * math.asin(math.sqrt(a))
```

Check-out: giống check-in, thêm bước kiểm tra mã QR: tìm `CheckoutQrCode` của buổi đó, `code` phải khớp và thời điểm
**quét** (lúc gọi `verify-qr`) phải trước `expires_at`. Lưu ý: sinh viên quét trong 20 giây nhưng làm bước khuôn mặt có
thể lâu hơn, nên cần nhớ lại "sinh viên này đã quét QR hợp lệ" (ví dụ thêm cột `qr_verified_at` vào `attendances`),
rồi bước check-out chỉ cần nằm trong khung check-out.

Câu hỏi cho bạn suy nghĩ: `face_matched = true` do điện thoại gửi lên thì server có tin tuyệt đối được không?
Có cách nào giảm rủi ro sinh viên sửa app để luôn gửi `true`? (Đây là câu hội đồng rất có thể hỏi.)

### B6. Khó: tính `main_vector_image` từ ảnh gốc

> **Project đã làm phần này** trong `backend/app/build_face_vectors.py`, giải thích ở [bài 8](08-nhan-dien-khuon-mat.md).
Viết script `python -m app.build_face_vectors`: với mỗi sinh viên, đọc `image/students/<MSSV>.jpg`, chạy mô hình
MobileFaceNet (bản TFLite giống app Android dùng), lưu vector vào `students.main_vector_image`.
**Quan trọng:** dùng đúng 1 mô hình và đúng cách tiền xử lý (cắt mặt, resize, chuẩn hóa) ở cả script này và app Android,
nếu không 2 vector sẽ không so sánh được với nhau.

---

## Phần C. Câu hỏi ôn tập để bảo vệ đồ án

**Kiến trúc**
1. Vẽ sơ đồ kiến trúc và giải thích 1 request đi qua những thành phần nào.
2. Vì sao kiểm tra quyền phải đặt ở backend mà không chỉ ở frontend?
3. Token JWT hoạt động thế nào? Backend có lưu token không? Đăng xuất làm gì?

**Cơ sở dữ liệu**
4. Vì sao không có bảng buổi học? Ưu, nhược điểm? Nếu sau này cần học bù thì sửa thiết kế thế nào?
5. Vì sao "không có bản ghi" lại được hiểu là vắng? Cách này có rủi ro gì?
6. Ràng buộc nào đảm bảo mỗi buổi chỉ có 1 mã QR? Mỗi sinh viên chỉ có 1 kết quả điểm danh mỗi buổi?
7. Vì sao mật khẩu phải băm? Băm khác mã hóa thế nào?

**Nghiệp vụ**
8. Khung giờ check-in, check-out, mở QR là bao nhiêu? Đổi quy định thì sửa ở đâu?
9. Sinh viên không quét kịp QR thì xử lý thế nào trên hệ thống?
10. Giảng viên và admin khác quyền nhau ở điểm nào? Thử chứng minh bằng test.
11. Ảnh khuôn mặt có gửi lên server không? Vậy server dựa vào đâu để tin sinh viên đã xác thực khuôn mặt?

**Code**
12. `Depends` trong FastAPI dùng để làm gì? Lấy 1 ví dụ trong project.
13. `db.flush()` khác `db.commit()` thế nào?
14. `ref`, `reactive`, `computed`, `watch` trong Vue khác nhau thế nào? Mỗi cái 1 ví dụ trong project.
15. Vì sao phải đồng bộ đồng hồ với máy chủ (`clock.ts`)?

Trả lời được hết các câu trên bằng lời của mình, bạn đã sẵn sàng. Chúc bạn bảo vệ thành công!

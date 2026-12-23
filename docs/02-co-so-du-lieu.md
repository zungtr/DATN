# Bài 2. Cơ sở dữ liệu

Mục tiêu: hiểu 11 bảng, ý nghĩa từng cột, quan hệ giữa các bảng, và tự viết được câu SQL để kiểm tra dữ liệu.

File liên quan: [backend/app/models.py](../backend/app/models.py) (định nghĩa bảng bằng Python),
[database/schema.sql](../database/schema.sql) (cùng nội dung nhưng viết bằng SQL, sinh tự động từ models.py).

---

## 1. Ôn nhanh khái niệm

| Khái niệm                    | Ý nghĩa                                     | Ví dụ trong project                                      |
| ---------------------------- | ------------------------------------------- | -------------------------------------------------------- |
| **Khóa chính (PRIMARY KEY)** | Cột xác định duy nhất 1 dòng                | `users.id`, `courses.course_code`                        |
| **Khóa ngoại (FOREIGN KEY)** | Cột trỏ tới khóa chính của bảng khác        | `students.user_id` → `users.id`                          |
| **UNIQUE**                   | Không được có 2 dòng trùng giá trị          | `users.username`, cặp `(class_code, lesson_date)` của QR |
| **NOT NULL**                 | Bắt buộc phải có giá trị                    | `students.full_name`                                     |
| **CHECK**                    | Điều kiện giá trị phải thỏa                 | `status IN ('PRESENT','LATE','ABSENT','EXCUSED')`        |
| **UUID**                     | Chuỗi 128 bit ngẫu nhiên, vd `9b1c0f3e-...` | id của users, students, instructors                      |
| **SERIAL / số tự tăng**      | Số nguyên 1, 2, 3... database tự cấp        | id của enrollments, attendances...                       |
| **TIMESTAMP WITH TIME ZONE** | Thời điểm có kèm múi giờ                    | `check_in_time`, `recorded_at`                           |

**Vì sao chỗ dùng UUID, chỗ dùng mã có sẵn, chỗ dùng số tự tăng?** (theo yêu cầu sơ bộ)

- UUID cho `users`, `students`, `instructors`: các id này xuất hiện trên đường dẫn API
  (vd `/api/students/9b1c...`). UUID ngẫu nhiên nên người ngoài không đoán được id của người khác.
- Mã có sẵn cho `terms` (20261), `courses` (ET3260), `classrooms` (D9-301), `class_schedules` (mã lớp 158201): mã này vốn đã duy nhất
  và dễ đọc, dùng luôn làm khóa chính cho gọn.
- Số tự tăng cho các bảng còn lại: đơn giản, dễ nhìn khi xem dữ liệu.

---

## 2. Sơ đồ quan hệ (ERD)

```mermaid
erDiagram
    users ||--o| students : "1 tài khoản - 1 hồ sơ SV"
    users ||--o| instructors : "1 tài khoản - 1 hồ sơ GV"
    terms ||--o{ class_schedules : "kỳ có nhiều lớp"
    courses ||--o{ class_schedules : "học phần mở nhiều lớp"
    instructors ||--o{ class_schedules : "GV dạy nhiều lớp"
    classrooms ||--o{ class_schedules : "phòng có nhiều lớp"
    class_schedules ||--o{ enrollments : "lớp có nhiều SV"
    students ||--o{ enrollments : "SV học nhiều lớp"
    class_schedules ||--o{ attendances : ""
    students ||--o{ attendances : ""
    attendances ||--o{ attendance_histories : "mỗi lần sửa 1 dòng"
    class_schedules ||--o{ checkout_qr_codes : "mỗi buổi tối đa 1 mã"

    users {
        uuid id PK
        string username UK "MSSV hoặc mã cán bộ"
        string password_hash
        string role "STUDENT / INSTRUCTOR / ADMIN"
        bool is_active
    }
    students {
        uuid id PK
        uuid user_id FK
        string student_code UK
        string full_name
        date date_of_birth
        string citizen_id UK "CCCD"
        float_array main_vector_image "vector khuôn mặt gốc"
    }
    instructors {
        uuid id PK
        uuid user_id FK
        string instructor_code UK
        string full_name
        string department
    }
    terms {
        string code PK "20261"
        date start_date "thứ Hai tuần 1"
        int total_weeks
    }
    courses {
        string course_code PK "ET3260"
        string course_name
        int credits
    }
    classrooms {
        string room_code PK "D9-301"
        float latitude
        float longitude
        int radius_m
    }
    class_schedules {
        string class_code PK "158201"
        string term_code FK
        string course_code FK
        uuid instructor_id FK
        string room_code FK
        int weekday "1=thứ Hai"
        time start_time
        time end_time
    }
    enrollments {
        int id PK
        string class_code FK
        uuid student_id FK
    }
    attendances {
        int id PK
        string class_code FK
        uuid student_id FK
        date lesson_date
        string status
        timestamptz check_in_time
        timestamptz check_out_time
        text leave_reason
        timestamptz recorded_at
    }
    attendance_histories {
        int id PK
        int attendance_id FK
        uuid changed_by_user_id FK
        string old_status
        string new_status
        text description
    }
    checkout_qr_codes {
        int id PK
        string class_code FK
        date lesson_date
        string code
        timestamptz expires_at
    }
```

(Sơ đồ chỉ ghi các cột chính, danh sách đầy đủ ở mục 3.)

---

## 3. Chi tiết từng bảng

### 3.1. `users`: tài khoản đăng nhập

| Cột           | Kiểu                | Ý nghĩa                                                          |
| ------------- | ------------------- | ---------------------------------------------------------------- |
| id            | UUID, PK            |                                                                  |
| username      | varchar(20), unique | MSSV (sinh viên) hoặc mã cán bộ (giảng viên, admin)              |
| password_hash | varchar(100)        | Mật khẩu **đã băm** bằng bcrypt. Mật khẩu gốc mặc định = số CCCD |
| role          | varchar(10), check  | `STUDENT`, `INSTRUCTOR` hoặc `ADMIN`                             |
| is_active     | boolean             | `false` = tài khoản bị khóa                                      |
| created_at    | timestamptz         | ngày tạo                                                         |

**Bảng này không có họ tên** (theo yêu cầu sơ bộ). Họ tên nằm ở `students` / `instructors`, hai bảng đó
trỏ về `users` qua cột `user_id`. Nhờ vậy họ tên chỉ lưu ở 1 chỗ, không bị lệch nhau.

### 3.2. `students`: hồ sơ sinh viên (dữ liệu gốc)

| Cột | Ý nghĩa |
|---|---|
| id, user_id | khóa chính; khóa ngoại tới `users` (unique → quan hệ 1-1) |
| student_code | mã số sinh viên |
| full_name, gender, date_of_birth | họ tên, giới tính, ngày sinh |
| citizen_id | số CCCD 12 chữ số (unique) |
| phone, school_email, personal_email | liên lạc; email cá nhân được để trống |
| training_unit | đơn vị đào tạo, vd "Trường Điện - Điện tử" |
| education_program | hệ đào tạo, vd "Kỹ sư chính quy" |
| major | ngành học |
| training_class | lớp đào tạo (lớp sinh hoạt), vd "ĐTVT.01-K66". **Khác** lớp học phần! |
| cohort | khóa, vd "K66" |
| photo_file | tên file ảnh trong `image/students/`, vd `20210012.jpg` |
| main_vector_image | mảng số thực (`FLOAT[]`): vector đặc trưng khuôn mặt gốc do MobileFaceNet trích từ ảnh gốc |

Hầu hết các cột là `NOT NULL` vì đây là hồ sơ gốc của trường, phải đầy đủ.
`main_vector_image` hiện để trống, sẽ được tính khi làm phần nhận diện khuôn mặt.

### 3.3. `instructors`: hồ sơ giảng viên

Tương tự `students`: `instructor_code` (mã cán bộ), `full_name`, `gender`, `date_of_birth`, `citizen_id`,
`phone`, `email`, `department` (đơn vị công tác), `academic_title` (học hàm/học vị như "TS.", "ThS.").

Admin cũng là 1 cán bộ nên cũng có 1 dòng ở bảng này (để hiện tên), chỉ khác `users.role = 'ADMIN'`.

### 3.4. `terms`, `courses`, `classrooms`: danh mục

| Bảng | Khóa chính | Cột khác |
|---|---|---|
| `terms` (kỳ học) | `code` vd 20261 | `name`, `start_date` (**thứ Hai** của tuần học 1), `total_weeks` (số tuần) |
| `courses` (học phần) | `course_code` vd ET3260 | `course_name`, `credits` (số tín chỉ) |
| `classrooms` (phòng học) | `room_code` vd D9-301 | `building`, `latitude`, `longitude`, `radius_m` (bán kính cho phép, mét) |

Phòng học chỉ có tọa độ và bán kính, **không có cột sai số GPS** (theo yêu cầu). App Android sẽ tính
khoảng cách từ vị trí sinh viên tới tọa độ phòng, nhỏ hơn `radius_m` thì hợp lệ. Dữ liệu mẫu đặt bán kính
300 m để bao được khuôn viên trường.

### 3.5. `class_schedules`: lịch học (lớp + học phần + phòng + thời gian)

Đây là bảng trung tâm. Mỗi dòng là **1 lớp học phần với lịch cố định hằng tuần**:

| Cột | Ví dụ | Ý nghĩa |
|---|---|---|
| term_code | 20261 | thuộc kỳ nào |
| class_code | 158201 | **khóa chính**: mã lớp, duy nhất trong toàn trường |
| course_code | ET3260 | học phần |
| instructor_id | UUID | giảng viên dạy |
| room_code | D9-301 | phòng học |
| class_type | LT+BT | loại lớp: LT (lý thuyết), BT (bài tập), TN (thí nghiệm)... |
| weekday | 1 | thứ mấy: **1 = thứ Hai**, 2 = thứ Ba, ..., 7 = Chủ nhật |
| start_time, end_time | 06:45, 10:05 | giờ vào học, giờ tan học |

Ràng buộc: khóa chính `class_code`, `CHECK (weekday BETWEEN 1 AND 7)`, `CHECK (end_time > start_time)`.

Quy ước `weekday` theo chuẩn ISO (thứ Hai = 1) để khớp với hàm `date.isoweekday()` của Python.
Khi hiển thị thì đổi sang cách gọi Việt Nam: weekday 1 → "Thứ 2".

### 3.6. `enrollments`: lớp nào có sinh viên nào

Chỉ có `id`, `class_code`, `student_id` và `UNIQUE (class_code, student_id)` để
1 sinh viên không bị thêm 2 lần vào 1 lớp. Đã bỏ trạng thái đăng ký và ngày đăng ký/rút (theo yêu cầu).

### 3.7. `attendances`: kết quả điểm danh

Mỗi dòng = 1 sinh viên trong 1 buổi học. `UNIQUE (class_code, student_id, lesson_date)`.

| Nhóm             | Cột                                                     | Ý nghĩa                                                                                                                                                               |
| ---------------- | ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Buổi học nào, ai | class_code, student_id, lesson_date                     | (lớp, ngày) = 1 buổi học                                                                                                                                              |
| Kết quả          | status                                                  | PRESENT / LATE / ABSENT / EXCUSED                                                                                                                                     |
| Check-in         | check_in_time, check_in_latitude, check_in_longitude    | thời điểm và tọa độ lúc check-in                                                                                                                                      |
| Check-out        | check_out_time, check_out_latitude, check_out_longitude | thời điểm và tọa độ lúc check-out                                                                                                                                     |
| Xin nghỉ         | leave_reason, leave_evidence                            | lý do; đường link minh chứng (`http://`/`https://`). Sửa trạng thái sang kết quả khác thì 2 cột này vẫn giữ nguyên, giao diện chỉ hiện chúng khi trạng thái là EXCUSED |
| Ghi nhận         | recorded_at                                             | thời điểm ghi nhận trạng thái hiện tại                                                                                                                                |
|                  | updated_by_user_id                                      | người sửa gần nhất; trống = sinh viên tự điểm danh / tự xin nghỉ                                                                                                      |

Bảng **không có** thông tin thiết bị và sai số GPS (theo yêu cầu). Ảnh xác thực cũng **không** lưu.

**Quy tắc trạng thái hiển thị** (hàm `get_display_status` trong `lesson_utils.py`):

Hai mốc quan trọng là **"hết giờ check-in"** (`is_checkin_finished`: 10 phút sau giờ vào học) và **"hết thời gian check-out"**
(`is_checkout_finished`: 5 phút sau giờ tan học). Trước khi hết giờ check-out, kết quả do backend tự tính và
**giảng viên chưa được sửa**; sau mốc này dữ liệu của sinh viên đã đứng yên, giảng viên mới được sửa tay.

Xét lần lượt từ trên xuống, gặp dòng nào đúng thì dừng:

| Trường hợp                                                               | Hiển thị                                                |
| ------------------------------------------------------------------------ | ------------------------------------------------------- |
| Không có dòng trong `attendances`, đã hết giờ check-in (hoặc check-out)  | **Vắng không phép**                                     |
| Không có dòng trong `attendances`, chưa hết giờ check-in                 | Chưa điểm danh (gạch ngang xám)                         |
| Giảng viên/admin đã sửa tay (`updated_by_user_id` có giá trị)            | theo cột `status`                                       |
| Đã check-in, chưa check-out, **đã hết giờ check-out**                    | **Vắng không phép**                                     |
| Đã check-in (đúng giờ hoặc muộn), chưa check-out, còn trong giờ          | **Đã check-in** (`CHECKED_IN`, tròn xanh không có tích) |
| Còn lại (đã check-out, xin nghỉ...)                                      | theo cột `status`                                       |

Như vậy: không check-in → **Vắng không phép** ngay sau giờ check-in; đã check-in (kể cả đi muộn) → tròn xanh
(`CHECKED_IN`) chờ check-out; check-out xong mới chốt thành **Đúng giờ** hoặc **Muộn**; không check-out →
**Vắng không phép**. `CHECKED_IN` **không lưu** vào database (cột `status` vẫn chỉ có 4 giá trị), mà được tính
ra mỗi lần trả dữ liệu cho frontend.

### 3.8. `attendance_histories`: lịch sử sửa điểm danh

Mỗi lần giảng viên/admin bấm "Lưu thay đổi", mỗi sinh viên **thật sự thay đổi** được thêm 1 dòng:

| Cột | Ví dụ |
|---|---|
| attendance_id | 57 |
| changed_by_user_id | id của GV1001 |
| changed_at | 2026-11-26 09:15 |
| old_status | `NULL` (trước đó chưa có bản ghi) hoặc `ABSENT` |
| new_status | `PRESENT` |
| description | `Trạng thái: Chưa có kết quả -> Có mặt; Giờ check-in: trống -> 06:52` |

### 3.9. `checkout_qr_codes`: mã QR check-out

| Cột                     | Ý nghĩa                                              |
| ----------------------- | ---------------------------------------------------- |
| class_code, lesson_date | buổi học. `UNIQUE` → **mỗi buổi tối đa 1 mã**        |
| code                    | chuỗi 16 ký tự ngẫu nhiên, chính là nội dung hình QR |
| opened_by_user_id       | ai bấm mở                                            |
| opened_at, expires_at   | lúc mở; lúc hết hạn = lúc mở + 20 giây               |

Mã lưu nguyên văn (không băm) vì chỉ sống 20 giây, cho đơn giản.

---

## 4. "Buổi học ảo": tính ngày học bằng công thức

Không có bảng buổi học, nên phải tính ngày của từng buổi. Hàm `get_lesson_date` trong `lesson_utils.py`:

```python
def get_lesson_date(term, schedule, week):
    return term.start_date + timedelta(weeks=week - 1, days=schedule.weekday - 1)
```

**Ví dụ tính tay:** kỳ 20261 bắt đầu **thứ Hai 07/09/2026**, 18 tuần. Lớp 158201 học thứ Hai (weekday = 1).

| Tuần | Công thức | Ngày học |
|---|---|---|
| 1 | 07/09 + 0 tuần + 0 ngày | 07/09/2026 |
| 2 | 07/09 + 1 tuần + 0 ngày | 14/09/2026 |
| 11 | 07/09 + 10 tuần + 0 ngày | 16/11/2026 |
| 18 | 07/09 + 17 tuần + 0 ngày | 04/01/2027 |

Chiều ngược lại, ngày `d` thuộc tuần nào (hàm `get_week_number`):

```python
(d - term.start_date).days // 7 + 1      # 16/11/2026 -> 70 ngày // 7 + 1 = 11
```

Và 1 ngày có đúng là buổi học của lớp không (hàm `is_real_lesson`): đúng thứ **và** tuần nằm trong 1..total_weeks.

---

## 5. Câu SQL để tự kiểm tra (chạy trong pgAdmin)

```sql
-- 1. Các lớp của giảng viên GV1001 trong kỳ 20261
SELECT cs.class_code, c.course_name, cs.weekday, cs.start_time, cs.end_time, cs.room_code
FROM class_schedules cs
JOIN courses c ON c.course_code = cs.course_code
JOIN instructors i ON i.id = cs.instructor_id
WHERE i.instructor_code = 'GV1001' AND cs.term_code = '20261'
ORDER BY cs.class_code;

-- 2. Danh sách sinh viên của lớp 158201
SELECT s.student_code, s.full_name
FROM enrollments e
JOIN students s ON s.id = e.student_id
JOIN class_schedules cs ON cs.class_code = e.class_code
WHERE cs.class_code = '158201'
ORDER BY s.student_code;

-- 3. Kết quả điểm danh buổi 16/11/2026 của lớp 158201 (LEFT JOIN để thấy cả SV không có bản ghi)
SELECT s.student_code, s.full_name, a.status, a.check_in_time, a.check_out_time
FROM enrollments e
JOIN class_schedules cs ON cs.class_code = e.class_code
JOIN students s ON s.id = e.student_id
LEFT JOIN attendances a ON a.class_code = cs.class_code
                       AND a.student_id = s.id
                       AND a.lesson_date = '2026-11-16'
WHERE cs.class_code = '158201'
ORDER BY s.student_code;

-- 4. Đếm số buổi theo trạng thái của từng sinh viên lớp 158201 (chỉ đếm dòng có trong bảng)
SELECT s.student_code, a.status, COUNT(*) AS so_buoi
FROM attendances a
JOIN students s ON s.id = a.student_id
JOIN class_schedules cs ON cs.class_code = a.class_code
WHERE cs.class_code = '158201'
GROUP BY s.student_code, a.status
ORDER BY s.student_code, a.status;

-- 5. Lịch sử sửa điểm danh, mới nhất trước
SELECT h.changed_at, i.full_name AS nguoi_sua, h.old_status, h.new_status, h.description
FROM attendance_histories h
JOIN users u ON u.id = h.changed_by_user_id
JOIN instructors i ON i.user_id = u.id
ORDER BY h.changed_at DESC;
```

Câu 4 không đếm được số buổi **vắng do không có bản ghi**. Đó là lý do phần "tổng số buổi tính đến buổi này"
được tính bằng Python ở backend (bài 3), chứ không chỉ bằng 1 câu `GROUP BY`.

---

## 6. Đối chiếu với yêu cầu sơ bộ (mục 4)

| Yêu cầu | Đã làm |
|---|---|
| `students` bổ sung tên và `main_vector_image` | ✔ `full_name`, `main_vector_image FLOAT[]` |
| `instructors` bổ sung tên | ✔ `full_name` |
| `users` không lưu họ tên | ✔ bỏ cột `full_name`, họ tên lấy qua khóa ngoại `user_id` |
| Bỏ sai số GPS trong classroom | ✔ chỉ còn `latitude`, `longitude`, `radius_m` |
| Bỏ trạng thái và ngày đăng ký/rút ở enrollments | ✔ chỉ còn `id`, `class_code`, `student_id` |
| UUID chỉ cho user, student, instructor, class_schedule | ✔ còn lại dùng mã có sẵn hoặc số tự tăng |
| 1 bảng kết hợp: lớp, phòng, mã học phần, thời gian, có id | ✔ `class_schedules`, bỏ bảng buổi học riêng |
| Bỏ device | ✔ không còn bảng hay cột thiết bị |
| Bỏ đăng ký khuôn mặt, chỉ giữ dữ liệu gốc | ✔ chỉ còn `students.main_vector_image` |
| Chỉ 1 QR duy nhất mỗi buổi | ✔ `UNIQUE (class_code, lesson_date)` |
| Điểm danh bỏ thiết bị, GPS chỉ lat/long | ✔ |
| Bảng lịch sử điều chỉnh cho phù hợp | ✔ `attendance_histories` gọn, chỉ cho điểm danh |

## Câu hỏi tự kiểm tra

1. Vì sao `students.user_id` cần ràng buộc `UNIQUE`? Bỏ đi thì quan hệ thành gì?
2. Nếu 2 giảng viên cùng bấm "Mở QR" cho 1 buổi đúng cùng lúc, ràng buộc nào ngăn có 2 mã?
3. Viết câu SQL đếm số sinh viên có check-in nhưng **chưa check-out** trong buổi 16/11/2026 của lớp 158201.
4. Một lớp học 2 buổi/tuần (thứ Hai và thứ Năm) thì biểu diễn trong thiết kế này thế nào? Có vấn đề gì?
   (Gợi ý: `class_code` là khóa chính.)
5. Vì sao `weekday` dùng 1 = thứ Hai thay vì 2 = thứ Hai như cách nói tiếng Việt?

# Bài 3. Backend (FastAPI)

Mục tiêu: đọc hiểu mọi file trong `backend/app/`, giải thích được 4 luồng chính (đăng nhập, xem buổi học,
sửa điểm danh, mở QR) và tự viết thêm được 1 API mới.

---

## 1. Kiến thức nền trong 10 phút

### 1.1. FastAPI: viết API bằng hàm Python

```python
from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["Ví dụ"])

@router.get("/hello/{name}")              # GET /api/hello/An
def say_hello(name: str, times: int = 1):  # name lấy từ đường dẫn, times lấy từ ?times=3
    return {"message": "Xin chào " + name * times}   # dict tự thành JSON
```

- `@router.get(...)`, `@router.post(...)`, `@router.put(...)`: gắn hàm vào 1 địa chỉ + method.
- Tham số trùng tên với `{...}` trong đường dẫn là **path parameter**; tham số khác là **query parameter** (`?times=3`).
- Khai báo kiểu (`name: str`, `lesson_date: date`, `class_code: str`): FastAPI **tự đổi kiểu**
  và **tự báo lỗi 422** nếu sai (vd gửi `2026-13-45` cho kiểu `date`).
- `response_model=...`: FastAPI lọc và kiểm tra dữ liệu trả về theo class Pydantic đó.
- `raise HTTPException(status_code=403, detail="...")`: dừng lại và trả lỗi. Frontend đọc `detail` để hiện thông báo.

### 1.2. `Depends`: "trước khi chạy hàm này, hãy chạy hàm kia và đưa kết quả cho tôi"

```python
def get_timetable(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
```

Trước khi chạy `get_timetable`, FastAPI gọi `get_db()` để mở phiên database và `get_current_user()` để
đọc token và lấy người đang đăng nhập. Nếu `get_current_user` báo lỗi 401 thì `get_timetable` **không chạy**.
Đây là cách project bắt buộc đăng nhập cho mọi API (trừ API đăng nhập).

### 1.3. SQLAlchemy: làm việc với bảng bằng class Python

```python
# Đọc
user = db.get(User, user_id)                                       # tìm theo khóa chính
user = db.query(User).filter(User.username == "GV1001").first()    # 1 dòng hoặc None
rows = db.query(Attendance).filter(Attendance.lesson_date <= d).all()  # danh sách
count = db.query(Enrollment).filter(...).count()                   # đếm

# Ghi
db.add(Attendance(student_id=..., status="PRESENT", ...))  # thêm (chưa lưu thật)
attendance.status = "LATE"                                  # sửa: gán thẳng thuộc tính
db.flush()    # đẩy xuống database (để có id) nhưng CHƯA chốt
db.commit()   # chốt lưu. Lỗi giữa chừng thì không commit -> không có gì bị lưu dở dang
```

`relationship(...)` trong models.py cho phép đi từ bảng này sang bảng khác bằng dấu chấm:
`schedule.course.course_name`, `schedule.enrollments`, `user.instructor.full_name`.
SQLAlchemy tự sinh câu `SELECT ... JOIN` phía sau.

### 1.4. Pydantic: mô tả hình dạng dữ liệu

```python
class AttendanceChange(BaseModel):
    student_id: uuid.UUID
    status: Literal["PRESENT", "LATE", "ABSENT", "EXCUSED"]   # chỉ nhận 1 trong 4 giá trị
    check_in_time: Optional[time] = None                      # không gửi thì = None
```

Frontend gửi JSON `{"student_id": "...", "status": "NGHI"}` → Pydantic từ chối, FastAPI trả 422.
Bạn không phải viết dòng `if` kiểm tra nào.

---

## 2. Thứ tự các file và ai import ai

```mermaid
flowchart TD
    config[config.py] --> database[database.py]
    database --> models[models.py]
    models --> security[security.py]
    schemas[schemas.py] --> lesson_utils[lesson_utils.py]
    config --> lesson_utils
    security --> routers
    lesson_utils --> routers
    models --> routers
    schemas --> routers
    routers["routers/<br/>auth, timetable, lessons, students"] --> main[main.py]
    models --> seed[seed.py, demo_qr.py]
    lesson_utils --> seed
```

Đọc theo thứ tự từ trên xuống. Mỗi mục dưới đây ứng với 1 file.

---

## 3. Đọc từng file

### 3.1. `config.py`: cấu hình

- `load_dotenv(...)` đọc file `backend/.env` vào biến môi trường, rồi `os.getenv("DATABASE_URL", giá_trị_mặc_định)`
  lấy ra. Bí mật (mật khẩu DB, `SECRET_KEY`) để trong `.env` vì file này **không** chia sẻ cho người khác.
- Các mốc thời gian là hằng số viết thẳng: `CHECKIN_OPEN_BEFORE_START = 10`, `CHECKOUT_OPEN_BEFORE_END = 5`,
  `QR_LIFETIME_SECONDS = 20`... Muốn đổi quy định thì sửa ở đây, mọi nơi khác tự đổi theo.
- `VN_TIMEZONE = ZoneInfo("Asia/Ho_Chi_Minh")`: mọi giờ học đều hiểu theo giờ Việt Nam.
- `IMAGE_DIR`: đường dẫn tới thư mục `image/` ở gốc project.

### 3.2. `database.py`: kết nối

3 thứ: `engine` (đường ống tới PostgreSQL), `SessionLocal` (nhà máy tạo phiên làm việc),
`Base` (lớp cha của mọi bảng). Hàm `get_db()` dùng `yield`:

```python
def get_db():
    db = SessionLocal()
    try:
        yield db        # FastAPI đưa db cho hàm API, chờ hàm API chạy xong...
    finally:
        db.close()      # ...rồi mới chạy dòng này, kể cả khi hàm API báo lỗi
```

### 3.3. `models.py`: 11 bảng

Đã giải thích ở bài 2. Lưu ý cú pháp:

```python
class ClassSchedule(Base):
    __tablename__ = "class_schedules"                     # tên bảng thật trong PostgreSQL
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)  # Python tự tạo UUID
    course_code = Column(String(20), ForeignKey("courses.course_code"), nullable=False)
    course = relationship("Course")                       # để viết schedule.course.course_name
    __table_args__ = (UniqueConstraint("term_code", "class_code", name="uq_..."), ...)
```

`User` có thêm `@property is_admin`: viết `user.is_admin` thay vì `user.role == "ADMIN"` cho dễ đọc.

### 3.4. `schemas.py`: dữ liệu vào/ra

Quy ước tên: `...Response` là dữ liệu trả về, `...Request` là dữ liệu gửi lên. Đáng chú ý:

- `LessonDetailResponse(LessonResponse)`: **kế thừa**. Chi tiết buổi học = thông tin buổi học + danh sách sinh viên
  + quyền sửa. Không phải khai báo lại các trường của `LessonResponse`.
- `StatusCount` có giá trị mặc định 0 cho mọi trường, nên `StatusCount()` là "bộ đếm rỗng", rồi cộng dần.

### 3.5. `security.py`: mật khẩu, token, quyền

**Mật khẩu**: `hash_password()` dùng `bcrypt.hashpw(..., bcrypt.gensalt())`. `gensalt()` sinh "muối" ngẫu nhiên
nên cùng 1 mật khẩu băm 2 lần ra 2 chuỗi khác nhau; `check_password()` dùng `bcrypt.checkpw` để so.
Không ai (kể cả admin) đọc ngược được mật khẩu từ chuỗi băm.

**Token JWT**: `create_token(user_id)` tạo chuỗi gồm 3 phần `header.payload.chữ_ký`. Payload chứa
`{"sub": user_id, "exp": thời_điểm_hết_hạn}`, chữ ký tạo bằng `SECRET_KEY`. Ai sửa payload (vd đổi user_id)
thì chữ ký không còn khớp, `read_token()` trả về `None`. Vì vậy backend **không cần lưu token** trong database.

**`get_current_user`**: đọc token từ header `Authorization: Bearer <token>` (nhờ `OAuth2PasswordBearer`),
giải mã → lấy user → kiểm tra còn hoạt động và có vai trò INSTRUCTOR/ADMIN.

**`get_schedule_for_user(db, user, class_code)`**: lấy lớp theo mã lớp; không có → 404; không phải admin mà
lớp không phải của mình → 403. Mọi API về buổi học đều gọi hàm này đầu tiên.

**Phần dành cho app Android** (cuối file, giải thích kỹ ở bài 9):
`get_current_student` (giống `get_current_user` nhưng chỉ cho vai trò STUDENT, trả về `Student`),
`create_checkout_ticket` / `is_valid_checkout_ticket` ("vé check-out" là 1 JWT có `"purpose": "checkout"`).
Vì vé cũng là JWT ký cùng khóa, `read_token` trả `None` với mọi JWT có trường `purpose`, để vé không dùng thay token đăng nhập được.

### 3.6. `lesson_utils.py`: trái tim của logic nghiệp vụ

| Nhóm hàm                | Hàm                                                                         | Làm gì                                                                                              |
| ----------------------- | --------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| Thời gian hiện tại      | `get_now()`, `get_today()`                                                  | giờ hiện tại (có múi giờ), ngày hôm nay giờ VN                                                      |
| Tuần và ngày            | `get_lesson_date`, `get_week_number`, `is_real_lesson`, `get_term_end_date` | công thức ở bài 2 mục 4                                                                             |
| Giờ học                 | `get_lesson_start`, `get_lesson_end`                                        | ghép ngày + giờ thành thời điểm giờ VN                                                              |
| Khung giờ               | `get_checkin_window`, `get_checkout_window`                                 | trả về cặp (giờ mở, giờ đóng)                                                                       |
| Đi muộn                 | `get_checkin_status`                                                        | check-in ≤ giờ vào học → PRESENT, sau đó → LATE                                                     |
| Hết thời gian check-out | `is_checkout_finished`                                                      | QR đã hết hiệu lực hoặc qua khung giờ check-out → chốt kết quả, cho phép sửa                        |
| Trạng thái              | `get_display_status`, `add_status_to_count`, `count_lesson_statuses`        | không check-in / không check-out = vắng; đã check-in chờ check-out = `CHECKED_IN` (xem 02, mục 3.7) |
| Tạo response            | `build_class_response`, `build_lesson_response`                             | đổi đối tượng database thành schema trả về                                                          |

Ví dụ `count_lesson_statuses(status_list, student_count, checkout_finished)`: lớp có 8 sinh viên, database có 6 bản ghi
(5 PRESENT, 1 LATE). Đếm 6 bản ghi đó, còn `8 - 6 = 2` người thiếu: đã hết thời gian check-out → cộng vào `absent`,
chưa hết thời gian check-out → cộng vào `not_yet`.

> **Vì sao phải có múi giờ?** `datetime.combine(ngày, giờ, tzinfo=VN_TIMEZONE)` tạo ra "06:45 giờ Việt Nam".
> Nếu không có múi giờ, máy chủ đặt ở nước khác sẽ hiểu sai thành 06:45 giờ địa phương của nó.
> Database cột `TIMESTAMP WITH TIME ZONE` lưu đúng thời điểm tuyệt đối, so sánh luôn chính xác.

### 3.7. `routers/auth.py`

- `POST /api/auth/login`: nhận **form** (không phải JSON) có `username`, `password`
  (chuẩn OAuth2, nhờ vậy nút "Authorize" ở trang `/docs` dùng được). Đổi username sang chữ hoa → tìm user →
  `check_password` → kiểm tra khóa và vai trò → trả `{"access_token": ..., "token_type": "bearer"}`.
- `GET /api/auth/me`: trả tên, học vị, đơn vị, có phải admin không, lấy từ `current_user.instructor`.

### 3.8. `routers/timetable.py`

- `GET /api/terms`: kỳ học được xem. Giảng viên: lấy danh sách `term_code` từ các lớp mình dạy rồi lọc `Term.code.in_(...)`.
- `GET /api/timetable?term_code=20261`: hàm `get_timetable` làm 5 bước, đã đánh số trong chú thích:
  1. chọn kỳ (không truyền thì lấy kỳ đang diễn ra);
  2. lấy các lớp của kỳ (giảng viên chỉ lấy lớp mình);
  3. lấy **một lần** toàn bộ điểm danh của các lớp đó, gom vào dict `statuses_by_lesson[(mã lớp, ngày)] = [trạng thái...]`;
  4. tương tự với mã QR;
  5. với mỗi lớp, chạy `for week in range(1, total_weeks + 1)` để tạo từng buổi học.

  Bước 3 là kỹ thuật quan trọng: **truy vấn 1 lần rồi tra dict**, thay vì mỗi buổi học lại query database 1 lần
  (5 lớp x 18 tuần = 90 lần query).

### 3.9. `routers/lessons.py`

**`GET /api/lessons/{class_code}/{lesson_date}`** → `build_lesson_detail()`:

1. Lấy sinh viên của lớp qua `schedule.enrollments`, sắp xếp theo MSSV.
2. Tính danh sách ngày học từ tuần 1 đến buổi đang xem (`dates_so_far`).
3. Query 1 lần mọi điểm danh của lớp có `lesson_date <= ngày đang xem`, cho vào dict khóa `(student_id, ngày)`.
4. Với mỗi sinh viên: lấy trạng thái buổi này; rồi **lặp qua `dates_so_far`**, gọi `get_display_status`
   cho từng buổi (hết thời gian check-out mà không có bản ghi → ABSENT) và cộng dồn vào `totals`.
   Đồng thời ghi từng buổi vào `history` (`lesson_date`, `week`, `status`) để frontend biết số đó gồm những ngày nào.
5. Tạo thông tin chung của buổi (`build_lesson_response`), rồi `LessonDetailResponse(**lesson.model_dump(), ...)`
   (`**` "rải" mọi trường của `lesson` vào làm tham số).
6. `can_edit = is_checkout_finished(...)`: chỉ sửa được sau khi hết thời gian check-out. API sửa
   (`PUT .../attendance`) cũng kiểm tra lại điều này, trả lỗi 400 nếu sửa sớm.

**`PUT .../attendance`** → `update_attendance()`. Body: `{"changes": [{"student_id": ..., "status": ...}, ...]}`.
Với mỗi thay đổi:

```mermaid
flowchart TD
    A[Sinh viên có thuộc lớp không?] -- không --> E1[400]
    A -- có --> B[Tìm bản ghi điểm danh]
    B -- chưa có --> C[Tạo bản ghi mới, old_status = None]
    B -- đã có --> D[old_status = status cũ]
    C --> F
    D --> F[So status mới với cũ, khác thì ghi mô tả + đổi]
    F --> G{Là admin?}
    G -- có --> H[So và đổi giờ check-in, check-out, lý do xin nghỉ]
    G -- không --> I
    H --> I{Có gì thay đổi không?}
    I -- không --> J[Bỏ qua sinh viên này]
    I -- có --> K[recorded_at = now, updated_by = mình<br/>flush, thêm 1 dòng attendance_histories]
```

Cuối cùng `db.commit()` **một lần** cho tất cả: hoặc lưu hết, hoặc (nếu lỗi giữa chừng) không lưu gì.

Chi tiết nhỏ đáng học: giờ check-in so sánh bằng chuỗi `"HH:MM"` (`format_time_vn`) chứ không so trực tiếp
2 thời điểm. Vì giờ trong database có cả giây (06:39:15) còn ô nhập trên web chỉ có giờ:phút (06:39);
so trực tiếp sẽ luôn thấy "khác" dù admin không sửa gì.

**`POST .../qr`** → `open_checkout_qr()`:

```mermaid
flowchart TD
    A{Đang trong khung<br/>end-5 phút .. end+5 phút?} -- không --> E1[400: Chỉ mở được QR từ ... đến ...]
    A -- có --> B{Buổi này đã có mã QR?}
    B -- chưa --> C[Tạo mã: secrets.token_hex 8 -> 16 ký tự<br/>expires_at = now + 20 giây<br/>commit, trả mã]
    B -- có --> D{Mã còn hạn?}
    D -- còn --> F[Trả lại đúng mã cũ]
    D -- hết --> E2[400: đã mở lúc ... và hết hạn]
```

`secrets` là thư viện sinh số ngẫu nhiên **an toàn** (khó đoán), khác với `random` (chỉ dùng cho dữ liệu giả).

### 3.10. `routers/students.py`

`GET /api/students/{id}`: kiểm tra quyền bằng 1 câu đếm có JOIN:

```python
db.query(Enrollment).join(ClassSchedule)
  .filter(Enrollment.student_id == student.id, ClassSchedule.instructor_id == current_user.instructor.id)
  .count()
```

Nghĩa là: "sinh viên này có nằm trong lớp nào do tôi dạy không?". Bằng 0 → 403.
`photo_url` chỉ có giá trị khi file ảnh **thật sự tồn tại** trong `image/students/`.

### 3.11. `main.py`

Tạo `app = FastAPI(...)`, thêm CORS, `include_router` 5 router (4 router của web + `student_app` của app Android), và
`app.mount("/images", StaticFiles(directory=IMAGE_DIR))`: phục vụ file tĩnh, nên file
`image/students/20210012.jpg` mở được ở `http://localhost:8000/images/students/20210012.jpg`.

> Lưu ý bảo mật: ảnh phục vụ kiểu này thì ai biết đường dẫn cũng xem được (không cần đăng nhập).
> Chấp nhận được khi chạy thử trong máy; triển khai thật thì nên đổi thành API có kiểm tra đăng nhập.

### 3.12. `seed.py` và `demo_qr.py`

`seed.py`: `reset_database()` chạy `DROP SCHEMA public CASCADE` + `CREATE SCHEMA public` (xóa sạch) rồi
`Base.metadata.create_all(engine)` (tạo bảng theo models.py). Sau đó thêm dữ liệu cố định (viết tay ở đầu file)
và hàm `add_attendances()` giả lập điểm danh: 5% xin nghỉ, 7% vắng (không có bản ghi), còn lại check-in
(15% đi muộn). `random.seed(2026)` giúp mỗi lần chạy ra cùng bộ dữ liệu.

`demo_qr.py`: tạo/cập nhật lớp 999999 học vào thứ của hôm nay, giờ tan học là vài phút nữa, để thử nút "Mở QR".

`demo_lesson.py` (cho app Android): tạo lớp 999998 có đủ 10 sinh viên, vào học sau vài phút, phòng thử bán kính 50 km,
để thử trọn luồng check-in → mở QR → check-out (bài 9 mục 7). `tools/build_face_vectors.py` (đã tách khỏi `backend/`): tính vector khuôn mặt gốc
từ ảnh sinh viên (bài 8 mục 6).

### 3.13. `routers/student_app.py`: API cho app Android

11 API có tiền tố `/api/student`: đăng nhập, hồ sơ, kỳ học, thời khóa biểu, 1 buổi học, check-in, kiểm tra QR,
check-out, xin nghỉ, sửa đơn xin nghỉ, hủy đơn xin nghỉ. Đầu file có bảng tóm tắt. Cách viết giống hệt các router của web (dùng `Depends`, `db.query`,
`HTTPException` với câu báo lỗi tiếng Việt), và **dùng lại** các hàm sẵn có: `get_display_status`,
`get_checkin_window`, `build_class_response`, `build_term_response`, `build_student_response`, `check_lesson_exists`.
Nhờ vậy app và web luôn hiện cùng 1 kết quả. Đọc chi tiết ở [bài 9](09-ket-noi-app-voi-he-thong.md).

---

## 4. Luồng đăng nhập từ đầu đến cuối

```mermaid
sequenceDiagram
    participant FE as Frontend
    participant BE as POST /api/auth/login
    participant DB as Database
    FE->>BE: form username=gv1001, password=001085012345
    BE->>DB: SELECT users WHERE username='GV1001'
    DB-->>BE: user (password_hash = $2b$12$...)
    BE->>BE: bcrypt.checkpw(mật khẩu, hash) = True
    BE->>BE: role = INSTRUCTOR thuộc WEB_ROLES
    BE-->>FE: {"access_token": "eyJhbGciOi..."}
    FE->>FE: localStorage.setItem('token', ...)
    Note over FE: Mọi request sau: header<br/>Authorization: Bearer eyJhbGciOi...
```

Đăng xuất = frontend xóa token khỏi `localStorage`. Token cũ vẫn hợp lệ tới khi hết hạn (8 tiếng);
muốn "thu hồi" ngay thì phải lưu danh sách token bị cấm, project chưa cần.

---

## 5. Test tự động

Chạy `pytest` trong thư mục `backend`. Cấu trúc:

- `tests/conftest.py`: chuẩn bị. **Dòng đổi `DATABASE_URL` sang database test phải đứng trước `import app`**,
  vì `app/database.py` tạo `engine` ngay lúc được import.
  - fixture `db`: xóa sạch và tạo lại bảng trước **mỗi** test (các test không ảnh hưởng nhau).
  - fixture `data`: tạo kỳ học sao cho hôm nay là tuần 4; lớp A của GV_A học đúng thứ hôm nay, đang trong
    khung mở QR; lớp B của GV_B; 4 sinh viên.
  - `login(client, "GV_A")`: đăng nhập, trả về header có token.
- `tests/test_api.py`: các kịch bản của trang web. Mỗi test gọi API bằng `client.get/post/put(...)` rồi `assert` kết quả.
- `tests/test_student_app.py`: 8 kịch bản của app Android (đăng nhập, thời khóa biểu, check-in, check-out bằng QR và vé,
  xin nghỉ, sửa và hủy đơn xin nghỉ). Không cần điện thoại: test gửi thẳng tọa độ và `face_score` giả.

Viết thêm 1 test, ví dụ "giảng viên B không mở được QR lớp A":

```python
def test_other_lecturer_cannot_open_qr(client, data):
    response = client.post(lesson_url(data.class_a, data.today) + "/qr", headers=login(client, "GV_B"))
    assert response.status_code == 403
```

Hàm có tham số tên `client`, `data`: pytest tự tìm fixture cùng tên trong conftest.py và truyền vào.

---

## 6. Lỗi thường gặp

| Hiện tượng | Nguyên nhân thường gặp |
|---|---|
| `connection refused` / `password authentication failed` | PostgreSQL chưa chạy, hoặc sai mật khẩu trong `backend/.env` |
| `relation "users" does not exist` | Chưa chạy `python -m app.seed` |
| `ModuleNotFoundError: No module named 'app'` | Chạy lệnh ở sai thư mục, phải đứng trong `backend/` |
| API trả 401 dù vừa đăng nhập | Quên header `Authorization`, hoặc đổi `SECRET_KEY` sau khi tạo token |
| API trả 422 | Dữ liệu gửi lên sai kiểu; đọc `detail` trong response để biết trường nào sai |
| In tiếng Việt ra cửa sổ lệnh bị lỗi `UnicodeEncodeError` | Cửa sổ lệnh Windows không dùng UTF-8; seed.py đã có `sys.stdout.reconfigure(encoding="utf-8")` |

## Câu hỏi tự kiểm tra

1. Nếu bỏ `Depends(get_current_user)` khỏi `get_timetable` thì chuyện gì xảy ra?
2. Vì sao `update_attendance` gọi `db.flush()` trước khi tạo `AttendanceHistory`?
3. Trong `get_timetable`, nếu thay bước 3 bằng 1 câu query cho mỗi buổi học thì kết quả có đổi không? Tốc độ thì sao?
4. Kẻ xấu lấy được token của GV1001 rồi sửa phần payload thành id của admin. Backend phát hiện thế nào?
5. Viết API `GET /api/lessons/{class_code}/{lesson_date}/histories` trả về lịch sử sửa điểm danh của buổi đó
   (gợi ý: JOIN `attendance_histories` với `attendances`, nhớ kiểm tra quyền bằng `get_schedule_for_user`).


## Ghi chú: trạng thái "Đã check-in" (CHECKED_IN)

- `schemas.py` có 2 kiểu: `AttendanceStatus` (4 giá trị, dùng khi **nhận** dữ liệu sửa từ giảng viên và lưu database)
  và `DisplayStatus` (thêm `CHECKED_IN`, chỉ dùng khi **trả về** cho frontend).
- Khi giảng viên lưu thay đổi (`PUT .../attendance`), backend so sánh trạng thái mới với **trạng thái đang hiển thị**
  (`shown_status`), không so với cột `status` trong database. Ví dụ sinh viên check-in đúng giờ nhưng quên check-out:
  database vẫn là `PRESENT` nhưng màn hình hiện Vắng KP; giảng viên chọn lại "Đúng giờ" thì vẫn được tính là có thay đổi,
  được ghi `updated_by_user_id`, và từ đó luôn hiện đúng giờ.

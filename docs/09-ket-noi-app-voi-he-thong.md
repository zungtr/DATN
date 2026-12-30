# Bài 9. Nối app Android với backend và trang web thành 1 hệ thống

Mục tiêu của bài: hiểu app Android "nói chuyện" với backend thế nào, backend đã thêm những gì để phục vụ app,
dữ liệu app tạo ra hiện lên trang web giảng viên ra sao, và **tự chạy được cả hệ thống** từ đầu đến cuối:
sinh viên check-in trên điện thoại → giảng viên mở QR trên web → sinh viên check-out → giảng viên thấy kết quả.

Cần đọc trước: bài 1, bài 3 (backend), bài 7 (code app).

---

## 1. Kiến trúc hoàn chỉnh

```mermaid
flowchart LR
    subgraph SV["Điện thoại sinh viên"]
        A["App Android (Kotlin)<br/>ML Kit + MobileFaceNet<br/>GPS, camera, quét QR"]
    end
    subgraph GV["Máy tính giảng viên"]
        B["Trình duyệt<br/>trang web Vue"]
    end
    subgraph SERVER["Máy chủ"]
        V["Vite dev server<br/>cổng 5173"]
        F["Backend FastAPI<br/>cổng 8000"]
        D[("PostgreSQL")]
        I["Thư mục image/<br/>ảnh SV, ảnh minh chứng"]
        S["build_face_vectors.py<br/>(chạy tay, 1 lần)"]
    end
    A -- "/api/student/...<br/>(gọi thẳng, không qua Vite)" --> F
    B --> V -- "/api/... (proxy)" --> F
    F --> D
    F --> I
    S -- "đọc ảnh" --> I
    S -- "ghi main_vector_image" --> D
```

Điểm mấu chốt: **app và trang web dùng chung 1 backend và 1 database**. Không có "đồng bộ" gì giữa app và web cả.
Sinh viên check-in → backend ghi 1 dòng vào bảng `attendances` → giảng viên mở popup buổi học trên web → backend
đọc đúng dòng đó → giảng viên thấy ngay.

App gọi thẳng cổng 8000 (không qua Vite như trang web), vì Vite chỉ là công cụ phục vụ trang web lúc phát triển.

---

## 2. Backend đã thêm gì cho app (không đổi database)

Toàn bộ phần thêm **không thêm bảng, không thêm cột**: database giữ nguyên như bài 2.

| File | Thêm / sửa |
|---|---|
| `app/config.py` | `FACE_MATCH_THRESHOLD = 0.6` |
| `app/security.py` | `get_current_student`, `create_checkout_ticket`, `is_valid_checkout_ticket`; `read_token` từ chối vé check-out |
| `app/lesson_utils.py` | `distance_in_meters` (công thức Haversine) |
| `app/schemas.py` | `StudentMeResponse`, `StudentLessonResponse`, `StudentTimetableResponse`, `CheckInRequest`, `CheckOutRequest`, `VerifyQrRequest/Response`, `LeaveRequest` |
| `app/routers/students.py` | tách hàm `build_student_response` để dùng chung với app |
| `app/routers/student_app.py` | **mới**: 11 API của app (mục 3) |
| `app/main.py` | `include_router(student_app.router)` |
| `../tools/build_face_vectors.py` | **mới**: tính vector khuôn mặt gốc (bài 8 mục 6) |
| `app/demo_lesson.py` | **mới**: tạo buổi học thử để thử check-in / check-out bất cứ lúc nào (mục 7) |
| `../tools/face_models/` | file mô hình YuNet (tìm khuôn mặt trên máy tính) |
| `tests/test_student_app.py` | **mới**: 7 test cho các API của app |
| `../tools/requirements.txt` | `numpy`, `opencv-python-headless`, `ai-edge-litert`, `sqlalchemy`, `psycopg2-binary`, `python-dotenv` |

### 2.1. Đăng nhập: 2 "cửa" riêng cho 2 loại người dùng

| | Trang web | App |
|---|---|---|
| API đăng nhập | `POST /api/auth/login` | `POST /api/student/login` |
| Vai trò được vào | `INSTRUCTOR`, `ADMIN` | `STUDENT` |
| Hàm lấy người đăng nhập | `get_current_user` → `User` | `get_current_student` → `Student` |
| Tên đăng nhập / mật khẩu | mã cán bộ / CCCD | MSSV / CCCD |

Cả 2 dùng **chung** `create_token` và `read_token`, chung bảng `users`. Token của sinh viên gọi API của web sẽ bị
`get_current_user` trả 403 ("Trang web này chỉ dành cho giảng viên"), và ngược lại.

`get_current_student` trả về thẳng đối tượng `Student` (không phải `User`) vì mọi API của app đều cần hồ sơ sinh viên:
viết `student.student_code`, `student.main_vector_image` cho gọn.

---

## 3. Danh sách API của app

Tất cả nằm trong `backend/app/routers/student_app.py`, đầu file có bảng tóm tắt. Thử từng API ở
http://localhost:8000/docs (nhóm "App Android của sinh viên"): bấm **Authorize**, nhập MSSV và CCCD.

| API | Gửi lên | Trả về | Kiểm tra |
|---|---|---|---|
| `POST /api/student/login` | form `username`, `password` | `access_token` | đúng mật khẩu, tài khoản còn hoạt động, vai trò STUDENT |
| `GET /api/student/me` | | hồ sơ + `main_vector_image` + `face_threshold` | |
| `GET /api/student/terms` | | các kỳ mà sinh viên có lớp | |
| `GET /api/student/timetable?term_code=` | | `term`, `current_week`, `server_time`, `classes`, `lessons` | |
| `GET /api/student/lessons/{lớp}/{ngày}` | | 1 buổi học | sinh viên học lớp đó, ngày đó có buổi học |
| `POST .../check-in` | `student_code`, `latitude`, `longitude`, `face_score` | buổi học sau khi check-in | mục 3.1 |
| `POST .../verify-qr` | `code` | `ticket` (vé check-out) | mục 4 |
| `POST .../check-out` | như check-in + `ticket` | buổi học sau khi check-out | mục 4 |
| `POST .../leave` | `reason`, `evidence_url` (không bắt buộc) | buổi học sau khi xin nghỉ | trước giờ vào học, chưa có bản ghi, link hợp lệ |
| `PUT .../leave` | `reason`, `evidence_url` (để trống = xóa link) | buổi học sau khi sửa đơn | trước giờ vào học, đang là EXCUSED, giảng viên chưa sửa |
| `DELETE .../leave` | | buổi học sau khi hủy đơn (chưa điểm danh) | như trên; xóa bản ghi |

Mỗi buổi học (`StudentLessonResponse`) gửi kèm **đủ mọi thứ app cần** để tự vẽ giao diện mà không phải tính toán
lại quy định: tọa độ và bán kính phòng, 4 mốc `checkin_open_at`, `checkin_close_at`, `checkout_open_at`,
`checkout_close_at`, và `status` **đã được tính sẵn** bằng đúng hàm `get_display_status` mà trang web dùng.
Nhờ vậy quy tắc chỉ nằm ở 1 chỗ (backend): app và web luôn hiện cùng 1 kết quả.

### 3.1. Check-in: 7 lớp kiểm tra

```mermaid
flowchart TD
    A[POST .../check-in] --> B{get_current_student<br/>token hợp lệ, là sinh viên?}
    B -- không --> E401[401 / 403]
    B -- có --> C{get_my_schedule<br/>có lớp đó, mình học lớp đó?}
    C -- không --> E404[404 / 403]
    C -- có --> D{check_lesson_exists<br/>ngày đó có buổi học?}
    D -- không --> E2[400]
    D -- có --> F{Trong khung check-in?<br/>start-10 phút .. start+10 phút}
    F -- không --> E3[400: Chỉ check-in được từ ... đến ...]
    F -- có --> G{Đã có bản ghi?}
    G -- có --> E4[400: Đã check-in lúc ... / đã xin nghỉ]
    G -- chưa --> H{MSSV đúng?<br/>Trong bán kính phòng?<br/>face_score ≥ 0.6?}
    H -- không --> E5[400 + lý do cụ thể]
    H -- có --> I[Tạo Attendance<br/>status = PRESENT nếu ≤ giờ vào học, LATE nếu sau<br/>check_in_time, tọa độ, recorded_at]
    I --> J[200 + buổi học mới]
```

Quy tắc trạng thái (giữ đúng như web):

- **Check-in** tạo bản ghi với `status = PRESENT` hoặc `LATE` (hàm `get_checkin_status`).
- **Check-out** chỉ ghi thêm `check_out_time` và tọa độ, **không** đổi `status`.
- **Xin nghỉ** tạo bản ghi `status = EXCUSED`, lưu lý do và tên file ảnh minh chứng.

---

## 4. Check-out và "vé check-out"

### 4.1. Vấn đề

Mã QR chỉ sống **20 giây**. Nhưng sau khi quét, sinh viên còn phải nhập MSSV, chụp khuôn mặt, lấy GPS, có thể mất
1-2 phút. Nếu bước check-out cuối cùng mới kiểm tra mã QR thì mã đã hết hạn từ lâu.

Cần nhớ lại "sinh viên này **đã quét đúng mã khi mã còn hạn**". Cách thường làm là thêm 1 cột vào database
(vd `qr_verified_at`). Nhưng project **không được đổi database** nữa.

### 4.2. Giải pháp: 1 JWT thứ 2

Ta đã có sẵn công cụ tạo "giấy chứng nhận không làm giả được": **JWT** (bài 3 mục 3.5). Vậy khi mã QR đúng và còn hạn,
backend cấp cho app 1 JWT đặc biệt gọi là **vé check-out**:

```python
data = {
    "purpose": "checkout",              # đánh dấu đây là vé, không phải token đăng nhập
    "sub": str(student_id),             # vé của sinh viên nào
    "class_code": class_code,           # buổi học nào
    "lesson_date": lesson_date.isoformat(),
    "exp": expire_time,                 # hết hạn lúc hết khung giờ check-out
}
return jwt.encode(data, SECRET_KEY, algorithm="HS256")
```

```mermaid
sequenceDiagram
    actor SV as Sinh viên
    participant APP as App
    participant BE as Backend
    participant DB as Database
    actor GV as Giảng viên (web)

    GV->>BE: POST /api/lessons/{lớp}/{ngày}/qr (bấm "Mở QR")
    BE->>DB: lưu mã ngẫu nhiên, expires_at = now + 20 giây
    BE-->>GV: mã -> web vẽ thành ảnh QR, đếm ngược 20s
    SV->>APP: bấm CHECK-OUT, bấm "Quét mã QR"
    APP->>APP: màn hình quét ZXing đọc ảnh QR trên màn chiếu
    APP->>BE: POST .../verify-qr {code}
    BE->>DB: so mã, kiểm tra còn hạn
    BE-->>APP: {ticket: "eyJ..."} (hạn: hết khung check-out)
    Note over SV,APP: ... nhập MSSV, chụp mặt, lấy GPS (1-2 phút) ...
    APP->>BE: POST .../check-out {student_code, lat, lon, face_score, ticket}
    BE->>BE: is_valid_checkout_ticket: đúng chữ ký, chưa hết hạn,<br/>đúng sinh viên, đúng lớp, đúng ngày
    BE->>DB: ghi check_out_time
    BE-->>APP: buổi học (status PRESENT / LATE)
```

Vì sao an toàn?

- Vé được **ký** bằng `SECRET_KEY` mà chỉ backend biết. App sửa bất kỳ chữ nào trong vé thì chữ ký sai.
- Vé ghi rõ **sinh viên nào, buổi nào**. Sinh viên A không đưa vé của mình cho B dùng được
  (test `test_ticket_belongs_to_one_student`).
- Vé và token đăng nhập đều là JWT ký cùng khóa, nên phải chặn việc dùng vé thay token: `read_token` từ chối mọi JWT
  có trường `purpose`. Ngược lại, `is_valid_checkout_ticket` đòi `purpose == "checkout"` nên token đăng nhập cũng
  không dùng làm vé được.
- Không cần lưu vé ở đâu cả: mọi thông tin nằm sẵn trong vé. Đây chính là ưu điểm "không trạng thái" của JWT.

### 4.3. Các điều kiện chung của verify-qr và check-out

Hàm `check_checkout_allowed` dùng cho cả 2 API: đang trong khung check-out (end-5 phút .. end+5 phút), **đã check-in**,
**chưa check-out**. Sau đó `verify_qr` kiểm tra thêm: giảng viên đã mở QR, mã khớp, còn trong 20 giây.

---

## 5. Kết quả hiện lên trang web giảng viên thế nào

Trang web không cần sửa gì: nó đọc bảng `attendances` qua `get_display_status` như trước. Theo dòng thời gian của
1 sinh viên trong 1 buổi học:

| Lúc | Sinh viên đã làm | Database (`attendances`) | Web và app hiện |
|---|---|---|---|
| Trước khi check-in | chưa làm gì | không có dòng | chưa điểm danh (hết giờ check-in → **Vắng không phép**) |
| Check-in (đúng giờ hoặc muộn) | check-in | `status = PRESENT` hoặc `LATE`, có `check_in_time` | **Đã check-in** (`CHECKED_IN`), chờ check-out |
| Check-out | check-out | thêm `check_out_time` | **Đúng giờ** (`PRESENT`) hoặc **Đi muộn** (`LATE`) |
| Hết giờ check-out mà chưa check-out | chỉ check-in | không đổi | **Vắng không phép** |
| Hết giờ check-out mà không làm gì | | không có dòng | **Vắng không phép** |
| Xin nghỉ trước giờ học | xin nghỉ | `status = EXCUSED`, lý do, link minh chứng | **Vắng có phép**, bấm vào xem lý do và link minh chứng |

"Hết giờ check-out" (`is_checkout_finished`) là khi đã qua 5 phút sau giờ tan học (hết khung giờ check-out hợp lệ).
Trong lúc vẫn còn trong khung giờ check-out (kể cả khi mã QR đã hết 20 giây quét), sinh viên đã check-in (dù đúng giờ
hay muộn) vẫn giữ nguyên trạng thái **Đã check-in**, chỉ chốt thành **Đúng giờ** / **Đi muộn** khi check-out xong, hoặc
sang **Vắng không phép** khi qua mốc hết giờ check-out. Còn sinh viên chưa check-in thì chuyển sang **Vắng không phép**
ngay sau khi qua mốc hết giờ check-in (`is_checkin_finished`).

Tọa độ GPS lúc check-in / check-out được lưu trong các cột `check_in_latitude`, `check_in_longitude`... để đối chiếu
khi cần (trang web hiện tại chưa hiển thị, xem bài tập ở bài 10).

---

## 6. Đồng hồ và múi giờ

3 nơi cùng xét "bây giờ là mấy giờ": backend, trang web, app. Nguyên tắc:

1. **Backend là trọng tài**: mọi quyết định (đúng giờ hay muộn, còn khung giờ không, QR còn hạn không) dùng `get_now()`
   của backend.
2. Web và app chỉ dùng giờ để **hiển thị** (đếm ngược, ô nhấp nháy), và cả 2 đều chỉnh đồng hồ theo `server_time`
   backend gửi kèm (`clock.ts` của web, `Clock` của app).
3. Mọi thời điểm gửi qua API đều có múi giờ (`+07:00`), nên điện thoại đặt múi giờ nước ngoài vẫn hiện đúng giờ Việt Nam
   (app luôn đổi sang `Asia/Ho_Chi_Minh` khi hiển thị).

---

## 7. Chạy thử cả hệ thống từ đầu đến cuối

### 7.1. Chuẩn bị (1 lần)

1. Làm phần cài đặt backend và frontend theo [README](../README.md) ở thư mục gốc (tạo database, `pip install -r
   requirements.txt`, `npm install`).
2. Tạo dữ liệu mẫu (trong thư mục `backend`, đã kích hoạt `.venv`):
   ```bash
   python -m app.seed
   ```
3. **Đặt ảnh của chính bạn** làm ảnh gốc của 1 sinh viên mẫu, ví dụ sinh viên `20210012` (Nguyễn Văn An, mật khẩu
   `001203001234`): chép 1 ảnh chân dung rõ mặt, nhìn thẳng của bạn thành `image/students/20210012.jpg`. Rồi chạy:
   ```bash
   python tools/build_face_vectors.py
   ```
   Thấy dòng `20210012  xong (Nguyễn Văn An)` là được.
4. Mở thư mục `android/` bằng Android Studio, chờ Gradle sync (bài 6 mục 1).

### 7.2. Chạy backend

```bash
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload
```

Chạy cả trang web (cửa sổ lệnh thứ 2): `cd frontend` rồi `npm run dev`.

### 7.3. Chọn nơi chạy app

**Cách 1: máy ảo (emulator)**: dễ nhất, không cần điện thoại.

- **Camera**: Device Manager → bấm ⋮ ở máy ảo → **Edit** → **Show Advanced Settings** → **Front camera: Webcam0**
  (dùng webcam của laptop làm camera trước của máy ảo).
- **Vị trí GPS**: máy ảo mặc định đặt ở Mỹ, nên sẽ bị báo "quá xa". Mở thanh bên của máy ảo → **⋯ (Extended controls)**
  → **Location** → tìm "Đại học Bách khoa Hà Nội" → **Set location**.

**Cách 2: điện thoại thật**: giống thực tế nhất (quét QR trên màn hình laptop, GPS thật).

- Bật **Developer options** và **USB debugging** trên điện thoại (bấm 7 lần vào "Số hiệu bản tạo / Build number" trong
  phần Thông tin điện thoại), cắm cáp USB, bấm "Cho phép" trên điện thoại, chọn điện thoại ở thanh công cụ
  Android Studio rồi bấm ▶.

**Bước bắt buộc cho cả 2 cách: nối cổng 8000.** App gọi máy chủ ở `http://127.0.0.1:8000` (file `Config.kt`), tức
là gọi vào chính điện thoại. Để lời gọi đó chạy sang backend trên laptop, mở cmd trên laptop và chạy:

```bash
%LOCALAPPDATA%\Android\Sdk\platform-tools\adb reverse tcp:8000 tcp:8000
```

Lệnh này nối cổng 8000 của điện thoại (hoặc máy ảo) sang cổng 8000 của laptop qua cáp USB. Mỗi lần rút cáp cắm
lại, hoặc tắt bật lại máy ảo, phải chạy lại lệnh này. Kiểm tra: mở trình duyệt trên điện thoại vào
`http://127.0.0.1:8000/docs`, mở được thì app cũng gọi được.

### 7.4. Tạo buổi học thử

Check-in chỉ mở quanh giờ vào học, nên có lệnh tạo 1 buổi học thử bắt đầu sau vài phút:

```bash
cd backend
python -m app.demo_lesson          # vào học sau 5 phút, buổi học dài 15 phút
python -m app.demo_lesson 2 10     # vào học sau 2 phút, dài 10 phút
```

Lệnh tạo lớp `999998` của giảng viên `GV1001`, có đủ 10 sinh viên mẫu, học **hôm nay**, phòng `PHONG-THU` ở giữa
Bách khoa với bán kính 50 km (ngồi ở nhà trong Hà Nội vẫn check-in được). Lệnh in ra giờ mở check-in, giờ mở QR /
check-out. Chạy lại lệnh là thử lại được từ đầu (điểm danh và QR của buổi thử hôm nay bị xóa).

### 7.5. Kịch bản thử đầy đủ

| # | Ở đâu | Làm gì | Kết quả mong đợi |
|---|---|---|---|
| 1 | cửa sổ lệnh | `python -m app.demo_lesson 5 15` | in ra các khung giờ |
| 2 | app | đăng nhập `20210012` / `001203001234` | trang chủ, thẻ sinh viên có ảnh của bạn |
| 3 | app, trang chủ | nhìn 2 ô | CHECK-IN **nhấp nháy đỏ** (đã trong khung check-in), CHECK-OUT mờ "Mở lúc ..." |
| 4 | app | bấm CHECK-IN → nhập `20210012` → chụp mặt → xem kết quả → Tiếp tục → vị trí → Hoàn tất điểm danh | hiện "✓ Khuôn mặt khớp / Độ giống: 0.7x" ở bước mặt; cuối cùng "Check-in thành công lúc ..." |
| 5 | app, trang chủ | nhìn ô CHECK-IN | nền vàng chữ xanh "Đã check-in ..." |
| 6 | web | đăng nhập `GV1001` / `001085012345`, bấm buổi học lớp 999998 hôm nay | sinh viên 20210012 "Đã check-in", các bạn khác chưa điểm danh |
| 7 | chờ | đến giờ mở check-out (5 phút trước giờ tan học) | app: ô CHECK-OUT nhấp nháy đỏ, có thông báo "Đã mở check-out" |
| 8 | web | bấm **Mở QR** | ảnh QR + đếm ngược 20 giây |
| 9 | app | bấm CHECK-OUT → **Quét mã QR** → quét màn hình laptop (trong 20 giây) → MSSV → chụp mặt → vị trí → Hoàn tất điểm danh | "Check-out thành công lúc ..." |
| 10 | web | mở lại popup buổi học | 20210012 **Có mặt** (hoặc late), 9 bạn còn lại **Vắng không phép** (vì QR đã hết hạn) |

**Thử bước QR trên máy ảo:** vào **Device Manager** → **Edit** → **Show Advanced Settings** → **Back camera: Webcam0**,
mở ảnh QR trên điện thoại khác (hoặc chụp màn hình trang web) rồi đưa trước webcam của laptop; hoặc thử trực
tiếp trên điện thoại thật.

**Thử các trường hợp bị từ chối** (nên làm để hiểu các lớp kiểm tra):

- Nhập sai MSSV → "Mã số sinh viên không đúng ...".
- Máy ảo: đặt vị trí ở TP. Hồ Chí Minh → "Bạn đang ở quá xa phòng học".
- Đưa mặt người khác (hoặc ảnh người khác) vào camera → độ giống thấp, "Khuôn mặt không khớp ...".
- Chờ QR hết 20 giây rồi mới quét → "Mã QR đã hết hạn. Hãy gặp giảng viên ...".
- Đăng nhập 1 sinh viên khác chưa có ảnh gốc → "Chưa có dữ liệu khuôn mặt gốc ...".
- Xin nghỉ 1 buổi tuần sau (vào Thời khóa biểu → chọn ngày → bấm buổi học → "Xin nghỉ có phép", nhập lý do + link minh chứng), rồi xem buổi đó trên web.
  Quay lại buổi đó trên app: bấm "Sửa đơn" đổi lý do/link, rồi "Hủy xin nghỉ"; tải lại web để thấy lý do đổi rồi mất.

Xong thì chạy `python -m app.seed` để xóa lớp thử (lớp thử lặp lại mọi tuần nên các tuần trước hiện "vắng" cả lớp).

### 7.6. Chạy test backend

```bash
cd backend
pytest                          # toàn bộ 19 test
pytest tests/test_student_app.py -v     # chỉ 7 test của app
```

Các test của app không cần điện thoại: chúng gọi thẳng API với dữ liệu giả (tọa độ đúng phòng, `face_score` = ngưỡng + 0.2).

---

## 8. Lỗi thường gặp khi nối hệ thống

| Hiện tượng | Nguyên nhân / cách sửa |
|---|---|
| App báo "Không kết nối được máy chủ" | backend chưa chạy; chưa chạy lại `adb reverse tcp:8000 tcp:8000` sau khi cắm lại cáp hoặc bật lại máy ảo |
| Đăng nhập báo "App này chỉ dành cho sinh viên" | đang dùng tài khoản giảng viên; tài khoản app là MSSV |
| "Sai mã số sinh viên hoặc mật khẩu" | mật khẩu là CCCD 12 số của sinh viên đó trong `seed.py` (vd `20210012` / `001203001234`) |
| "Chỉ check-in được từ ... đến ..." | chưa đến giờ hoặc đã quá giờ; chạy lại `python -m app.demo_lesson` |
| "Bạn đang cách phòng ... vượt quá ... m" | máy ảo chưa đặt vị trí ở Hà Nội; hoặc đang thử lớp thật (bán kính 300 m) ở xa trường |
| Độ giống luôn thấp dù đúng người | ảnh gốc mờ/nghiêng/tối, hoặc camera máy ảo chưa đặt Webcam0 (đang dùng cảnh giả lập); thử ảnh gốc khác rồi chạy lại `build_face_vectors` |
| "Bạn chưa quét mã QR check-out hợp lệ" | vé không khớp (vd đã đổi `SECRET_KEY` hoặc đổi sang tài khoản khác giữa chừng); làm lại từ bước quét QR |
| Ảnh sinh viên không hiện trong app | chưa có file `image/students/<MSSV>.jpg`; tên file sai |
| Không có thông báo | chưa cho phép thông báo; hoặc buổi học đã qua giờ mở trước khi app tải thời khóa biểu (chỉ hẹn giờ cho các mốc trong tương lai) |

---

## Câu hỏi tự kiểm tra

1. Vẽ lại sơ đồ kiến trúc ở mục 1. App có đi qua Vite không? Vì sao?
2. Token đăng nhập của sinh viên gọi `GET /api/timetable` (API của web) thì nhận về gì? Vì sao?
3. Vì sao cần "vé check-out"? Nếu được thêm cột vào database thì bạn sẽ thiết kế thế nào thay cho vé?
4. Sinh viên A quét QR, rồi gửi vé cho bạn B (ở nhà) dùng. B có check-out được không? Dòng code nào chặn việc này?
5. Ai đó lấy vé check-out dán vào header `Authorization` để gọi `GET /api/student/me`. Chuyện gì xảy ra? Vì sao?
6. Sinh viên check-in đúng giờ rồi bỏ về, không check-out. Lúc 10 phút sau giờ tan học, web hiện sinh viên đó là gì?
   Database lưu `status` là gì?
7. App gọi `http://127.0.0.1:8000`, mà backend chạy trên laptop. Vì sao vẫn gọi được? Quên lệnh nào thì sẽ hỏng?
8. App và web hiện trạng thái điểm danh có bao giờ khác nhau không? Vì sao?

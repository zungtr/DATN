# Bài 1. Tổng quan và kiến trúc

Mục tiêu của bài: sau khi đọc xong, bạn vẽ lại được sơ đồ hệ thống ra giấy và giải thích được
"khi giảng viên bấm vào 1 buổi học thì chuyện gì xảy ra".

---

## 1. Bài toán

Hệ thống điểm danh sinh viên gồm 2 bước cho mỗi buổi học:

| Bước          | Ai làm                  | Khi nào                                 | Làm gì                                                                                                           |
| ------------- | ----------------------- | --------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| **Check-in**  | Sinh viên (app Android) | 10 phút trước → 10 phút sau giờ vào học | Nhập MSSV → nhận diện khuôn mặt → kiểm tra GPS có ở trường không → xong. Check-in sau giờ vào học = **đi muộn**. |
| **Check-out** | Sinh viên (app Android) | 5 phút trước → 5 phút sau giờ tan học   | Quét QR giảng viên chiếu trên lớp → app tự gửi mã QR lên server → làm lại các bước như check-in.                 |

Giảng viên dùng **trang web** để xem thời khóa biểu, xem/sửa kết quả điểm danh và **mở mã QR** cuối buổi.
Mã QR chỉ mở được **1 lần** mỗi buổi và chỉ sống **20 giây**. Sinh viên không quét kịp thì lên gặp
giảng viên để được sửa điểm danh trực tiếp trên web.

Project gồm **backend + trang web giảng viên + app Android sinh viên**. Bài 1 đến bài 5 nói về backend và
trang web; app Android được giải thích riêng ở bài 6 đến bài 10 (đọc bài 9 để thấy cả hệ thống nối với nhau thế nào).

---

## 2. Kiến trúc tổng thể

```mermaid
flowchart LR
    subgraph May_giang_vien["Máy tính giảng viên"]
        B["Trình duyệt<br/>(trang web Vue)"]
    end
    subgraph May_sinh_vien["Điện thoại sinh viên"]
        A["App Android<br/>(Kotlin)"]
    end
    subgraph May_chu["Máy chủ"]
        V["Vite dev server<br/>cổng 5173"]
        F["Backend FastAPI<br/>cổng 8000"]
        D[("PostgreSQL<br/>database hustattend")]
        I["Thư mục image/<br/>ảnh sinh viên"]
    end
    B -- "tải trang web" --> V
    B -- "/api/... và /images/..." --> V
    V -- "chuyển tiếp (proxy)" --> F
    A -- "/api/student/..." --> F
    F -- "SQL qua SQLAlchemy" --> D
    F -- "đọc file" --> I
```

Đây là kiến trúc **client - server** quen thuộc, chia làm 3 tầng:

1. **Tầng giao diện (frontend)**: Vue 3 chạy trong trình duyệt. Nó *không* kết nối thẳng vào database, mà chỉ gọi API của backend và vẽ dữ liệu nhận được lên màn hình.
2. **Tầng xử lý (backend)**: FastAPI. Nhận request, kiểm tra đăng nhập và quyền, đọc/ghi database,
   tính toán (buổi học nào, ai vắng, đếm tổng...), rồi trả về JSON.
3. **Tầng dữ liệu**: PostgreSQL lưu mọi thứ lâu dài. Ảnh lưu thành file trong thư mục `image/`.

> **Vì sao frontend không tự đọc database?** Vì code frontend chạy trên máy người dùng, ai cũng xem được.
> Nếu để mật khẩu database trong đó thì ai cũng vào sửa điểm danh được. Mọi kiểm tra quyền phải nằm ở backend.

**Vite proxy là gì?** Khi chạy `npm run dev`, trang web nằm ở `localhost:5173` còn backend ở `localhost:8000`.
Trong `frontend/vite.config.ts` có cấu hình `proxy`: mọi request bắt đầu bằng `/api` hoặc `/images`
được Vite chuyển tiếp sang cổng 8000. Nhờ vậy code frontend chỉ cần viết `/api/timetable`, không cần ghi
đầy đủ `http://localhost:8000/api/timetable`.

---

## 3. Hành trình của 1 request

Ví dụ: giảng viên bấm vào ô lớp 158201 ngày 16/11/2026 trên lịch tuần.

```mermaid
sequenceDiagram
    actor GV as Giảng viên
    participant W as WeekCalendar.vue
    participant H as HomeView.vue
    participant L as LessonModal.vue
    participant API as api.ts (axios)
    participant R as routers/lessons.py
    participant S as security.py
    participant DB as PostgreSQL

    GV->>W: bấm vào ô buổi học
    W->>H: emit('open', lesson)
    H->>L: props scheduleId, lessonDate thay đổi
    L->>API: getLessonDetail(scheduleId, '2026-11-16')
    API->>R: GET /api/lessons/{id}/2026-11-16<br/>header Authorization: Bearer <token>
    R->>S: get_current_user(token)
    S->>DB: SELECT * FROM users WHERE id = ...
    R->>S: get_schedule_for_user(...)
    Note over S: Giảng viên này có dạy lớp này không?<br/>Không -> trả lỗi 403
    R->>DB: lấy sinh viên của lớp, điểm danh từ đầu kỳ, mã QR
    Note over R: build_lesson_detail():<br/>tính trạng thái, đếm tổng số buổi
    R-->>API: 200 OK + JSON
    API-->>L: dữ liệu LessonDetail
    L-->>GV: vẽ bảng sinh viên
```

Nắm được sơ đồ này là bạn hiểu 80% cách project hoạt động. Mọi chức năng khác đều theo đúng khuôn:
**component → api.ts → router backend → kiểm tra quyền → database → trả JSON → component vẽ lại**.

---

## 4. Cấu trúc thư mục

```
hustattend/
├── backend/
│   ├── app/
│   │   ├── config.py         cấu hình: chuỗi kết nối DB, khóa bí mật, các mốc thời gian điểm danh
│   │   ├── database.py       tạo kết nối tới PostgreSQL
│   │   ├── models.py         11 bảng của database (mỗi class = 1 bảng)
│   │   ├── schemas.py        dạng dữ liệu vào/ra của API (Pydantic)
│   │   ├── security.py       băm mật khẩu, token đăng nhập, kiểm tra quyền
│   │   ├── lesson_utils.py   tính toán về buổi học: ngày học, khung giờ, trạng thái, đếm
│   │   ├── routers/          các nhóm API
│   │   │   ├── auth.py         đăng nhập, thông tin người đăng nhập
│   │   │   ├── timetable.py    danh sách kỳ, thời khóa biểu
│   │   │   ├── lessons.py      chi tiết buổi học, sửa điểm danh, mở QR
│   │   │   ├── students.py     hồ sơ sinh viên
│   │   │   └── student_app.py  các API của app Android (bài 9)
│   │   ├── main.py           tạo ứng dụng FastAPI, gắn các router
│   │   ├── seed.py           tạo lại database + dữ liệu mẫu
│   │   ├── demo_qr.py        tạo lớp thử nghiệm để thử QR
│   │   ├── demo_lesson.py    tạo buổi học thử để thử app (check-in, QR, check-out)
│   ├── tests/                test tự động
├── tools/                    công cụ chạy ngoại tuyến (tách khỏi backend API)
│   ├── build_face_vectors.py tính vector khuôn mặt gốc từ ảnh sinh viên (bài 8)
│   ├── face_models/          mô hình YuNet tìm khuôn mặt (dùng trong build_face_vectors.py)
│   └── requirements.txt      thư viện chỉ dùng cho tool tính vector
│   ├── requirements.txt      danh sách thư viện Python
│   └── .env                  cấu hình riêng của máy (mật khẩu DB...)
├── frontend/
│   ├── index.html            trang HTML duy nhất, Vue gắn vào <div id="app">
│   ├── vite.config.ts        cấu hình Vite (proxy sang backend)
│   └── src/
│       ├── main.ts           khởi động Vue
│       ├── router.ts         đường dẫn nào hiện trang nào
│       ├── api.ts            các hàm gọi API
│       ├── auth.ts           trạng thái đăng nhập
│       ├── clock.ts          đồng hồ dùng chung (theo giờ máy chủ)
│       ├── types.ts          kiểu dữ liệu (khớp với schemas.py)
│       ├── utils.ts          hàm tiện ích: định dạng ngày giờ, tiết học...
│       ├── style.css         màu chủ đạo, font chữ
│       ├── views/            2 trang: LoginView, HomeView
│       └── components/       13 component giao diện
├── android/                  app Android của sinh viên (Kotlin), xem bài 6, 7
├── mobile_facenet-tflite-float/   mô hình MobileFaceNet (.tflite) dùng chung cho app và backend
├── database/schema.sql       câu lệnh CREATE TABLE (để tham khảo)
├── image/students/           ảnh sinh viên <MSSV>.jpg
└── docs/                     tài liệu này
```

**Mẹo đọc code backend:** đọc theo thứ tự "phụ thuộc", file nào được import bởi file khác thì đọc trước:
`config → database → models → schemas → security → lesson_utils → routers → main`.

---

## 5. Các quyết định thiết kế quan trọng (và lý do)

Đây là những câu hội đồng rất hay hỏi. Hiểu **vì sao** quan trọng hơn nhớ **cái gì**.

### 5.1. Không có bảng "buổi học"

Theo yêu cầu, lịch học cố định được coi là diễn ra đều đặn mọi tuần trong kỳ (không có nghỉ, không có học bù).
Vì vậy chỉ cần lưu **lịch học** (thứ mấy, mấy giờ) trong bảng `class_schedules`, còn ngày của từng buổi
thì **tính ra** bằng công thức:

```
ngày học tuần k = ngày bắt đầu kỳ + (k - 1) tuần + (thứ - 1) ngày
```

Một buổi học được xác định bằng cặp **(mã lớp, ngày học)**. Ưu điểm: ít bảng, không phải sinh trước hàng
nghìn dòng "buổi học". Nhược điểm: không biểu diễn được buổi nghỉ / học bù (đúng ý đồ: làm đơn giản để tập
trung vào phần nhận diện khuôn mặt).

### 5.2. Không có bản ghi điểm danh = vắng

Bảng `attendances` chỉ có dòng khi sinh viên **có làm gì đó** (check-in, xin nghỉ) hoặc giảng viên sửa tay.
Sinh viên không có dòng nào cho 1 buổi đã **hết thời gian check-out** thì hệ thống **tự hiểu là vắng không phép**.
Nhờ vậy không cần chương trình chạy ngầm cuối mỗi buổi để "đánh vắng" cho từng người.

### 5.3. Mỗi buổi chỉ 1 mã QR, sống 20 giây

Bảng `checkout_qr_codes` có ràng buộc `UNIQUE (class_code, lesson_date)`, nên database **không
cho phép** buổi học thứ 2 có mã QR. Nếu giảng viên lỡ đóng cửa sổ khi mã còn hạn thì được xem lại đúng mã
đó; mã hết hạn thì không mở lại được.

### 5.4. Phân quyền

| | Giảng viên | Admin |
|---|---|---|
| Xem lớp | chỉ lớp mình dạy | mọi lớp |
| Sửa trạng thái điểm danh | ✔ (sau khi buổi học bắt đầu) | ✔ |
| Sửa giờ check-in, check-out, lý do xin nghỉ | ✘ | ✔ |
| Sửa hồ sơ sinh viên | ✘ | ✘ (dữ liệu gốc của trường) |

Mọi kiểm tra quyền đều nằm ở **backend** (`security.py`, `routers/lessons.py`). Frontend chỉ ẩn/hiện
nút cho dễ nhìn, nếu ai đó cố gọi API trực tiếp thì backend vẫn chặn.

### 5.5. Xác thực khuôn mặt làm trên điện thoại

Yêu cầu: ảnh khuôn mặt **không** gửi lên server để so khớp. Database lưu sẵn vector khuôn mặt gốc của
sinh viên (`students.main_vector_image`, tính bằng `python tools/build_face_vectors.py`). App Android tải vector
này về, chạy MobileFaceNet trên ảnh chụp được, so sánh 2 vector ngay trên máy rồi chỉ gửi độ giống lên server.
Chi tiết ở bài 8.

### 5.6. Một lệnh tạo lại database

Thay vì dùng công cụ migration (Alembic) như các dự án lớn, project dùng `python -m app.seed`:
xóa sạch schema → `Base.metadata.create_all()` tạo bảng từ `models.py` → thêm dữ liệu mẫu.
Đơn giản, dễ hiểu, phù hợp giai đoạn phát triển. Nhược điểm: mất dữ liệu cũ mỗi lần chạy.

### 5.7. Backend tính toán, frontend chỉ hiển thị

Các quy tắc như "sinh viên không có bản ghi thì là vắng", "tổng số buổi tính đến buổi này", "khung giờ mở QR"
đều tính ở backend. Frontend nhận kết quả và vẽ ra. Như vậy quy tắc chỉ nằm ở **1 chỗ**, sau này app Android
gọi cùng API cũng nhận đúng kết quả.

---

## 6. Công cụ hữu ích khi học

- **http://localhost:8000/docs**: trang Swagger tự sinh từ code FastAPI. Bấm "Authorize", nhập
  `GV1001` / `001085012345`, rồi gọi thử từng API và xem JSON trả về.
- **pgAdmin**: mở database `hustattend`, xem dữ liệu trong từng bảng, chạy thử các câu SQL ở bài 2.
- **DevTools của trình duyệt** (F12) → tab **Network**: xem frontend đã gửi request nào, nhận về gì.
  Tab **Console**: xem lỗi JavaScript.

## Câu hỏi tự kiểm tra

1. Vì sao trang web không kết nối thẳng vào PostgreSQL?
2. Khi chạy dev, request `/api/timetable` từ trình duyệt đi qua những chương trình nào trước khi tới database?
3. Một buổi học được xác định bằng những thông tin gì? Tính ngày học tuần 3 của lớp học thứ Tư, kỳ bắt đầu ngày 07/09/2026.
4. Sinh viên A không có dòng nào trong bảng `attendances` cho buổi học hôm qua. Trang web hiện A là gì? Nếu buổi đó là hôm nay và chưa tan học thì sao?
5. Nếu ẩn nút "Chỉnh sửa điểm danh" ở frontend thì đã đủ để chặn người không có quyền chưa? Vì sao?

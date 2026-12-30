# HUSTAttend: hệ thống điểm danh sinh viên

Đồ án tốt nghiệp. Hệ thống gồm 3 phần:

| Phần | Thư mục | Công nghệ | Trạng thái |
|---|---|---|---|
| Backend (máy chủ API) | `backend/` | Python, FastAPI, SQLAlchemy, PostgreSQL | đã xong (API cho web và cho app) |
| Trang web giảng viên | `frontend/` | Vue 3, TypeScript, Vite, Tailwind CSS | đã xong |
| App Android sinh viên | `android/` | Kotlin, CameraX, ML Kit, LiteRT (MobileFaceNet) | đã xong |

**Tài liệu học code:** xem thư mục [docs/](docs/README.md). Bài 1 đến bài 5: backend và trang web.
Bài 6 đến bài 10: app Android và cách nối cả hệ thống.

## Chức năng của trang web giảng viên

1. Đăng nhập bằng mã cán bộ, mật khẩu mặc định là số CCCD 12 chữ số. Đăng xuất.
2. Xem thời khóa biểu:
   - **theo lịch** (lịch tuần hoặc lịch tháng): bấm vào buổi học để mở popup điểm danh;
   - **theo danh sách lớp học** của từng kỳ: bấm "Xem chi tiết" để xem các tuần học của lớp.
3. Popup điểm danh 1 buổi học: danh sách sinh viên (MSSV, họ tên), trạng thái buổi đó và tổng số buổi
   theo từng trạng thái tính đến buổi đó.
   - ✅ có mặt đúng giờ · <kbd>late</kbd> đi muộn · ❌ vắng không phép · 🟡 vắng có phép
   - Bấm biểu tượng: xem thời gian ghi nhận, giờ check-in/check-out, lý do xin nghỉ, minh chứng.
   - Bấm tên: xem hồ sơ sinh viên (MSSV, tên, ngày sinh, SĐT, email, lớp đào tạo, đơn vị, hệ, khóa, ảnh).
4. Sửa điểm danh: **giảng viên** chỉ sửa được trạng thái (lớp mình dạy), **admin** sửa được trạng thái,
   giờ check-in, giờ check-out và lý do xin nghỉ (mọi lớp). Mọi lần sửa đều lưu vào bảng `attendance_histories`.
5. QR check-out: nút **Mở QR** bật từ 5 phút trước đến 5 phút sau giờ tan học. Mỗi buổi chỉ mở được
   **1 lần**, mã chỉ có hiệu lực **20 giây**.

## Chức năng của app Android sinh viên

1. Đăng nhập bằng MSSV, mật khẩu mặc định là số CCCD. Xem thông tin cá nhân. Đăng xuất.
2. Trang chủ: thẻ sinh viên, đồng hồ, **buổi học sắp tới / đang diễn ra** với trạng thái theo thời gian thực
   (Buổi học sắp tới, Buổi học sắp diễn ra, Buổi học đang diễn ra), thẻ **Quy tắc điểm danh**, và 2 ô
   **CHECK-IN / CHECK-OUT** (mờ khi chưa mở hoặc không thực hiện, nhấp nháy đỏ khi đang mở, nền vàng chữ
   xanh khi đã làm xong); thông báo khi mở (chỉ báo check-out khi đã check-in). Hết giờ học tự chuyển
   sang buổi tiếp theo (nếu chưa check-out thì vào Thời khóa biểu / Danh sách lớp để check-out trong 5 phút).
3. Thời khóa biểu theo lịch tháng hoặc theo danh sách lớp của từng kỳ; chi tiết lớp với thống kê chuyên cần và kết quả từng tuần.
4. Buổi học: kết quả điểm danh, 2 ô check-in / check-out, xin nghỉ có phép (lý do + đường link minh chứng nếu có);
   trước giờ vào học được sửa hoặc hủy đơn xin nghỉ.
5. **Check-in**: nhập MSSV → xác thực khuôn mặt ngay trên điện thoại (ảnh không gửi lên máy chủ) → kiểm tra
   GPS trong bán kính phòng học (chặn vị trí giả) → xong.
6. **Check-out**: bấm **Quét mã QR**, quét mã giảng viên chiếu trên lớp (quét xong app tự kiểm tra) → các bước như check-in.

Quy định thời gian (sửa trong `backend/app/config.py`):

| Việc | Mở lúc | Đóng lúc |
|---|---|---|
| Check-in | 10 phút trước giờ vào học | 10 phút sau giờ vào học (check-in sau giờ vào học = **đi muộn**) |
| Check-out và mở QR | 5 phút trước giờ tan học | 5 phút sau giờ tan học |

## Cài đặt lần đầu

Cần có: **Python 3.11+**, **Node.js 20+**, **PostgreSQL 15+**, và **Android Studio** (bản mới nhất) để chạy app.

### 1. Tạo database

Mở pgAdmin (hoặc `psql`) và chạy:

```sql
CREATE DATABASE hustattend;
CREATE DATABASE hustattend_test;   -- database riêng để chạy test
```

(Hoặc nếu có Docker: `docker compose up -d` ở thư mục gốc, mật khẩu user `postgres` là `postgres`.)

### 2. Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # Windows. macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # macOS/Linux: cp .env.example .env
```

Mở `backend/.env`, sửa `DATABASE_URL` và `TEST_DATABASE_URL` cho đúng mật khẩu PostgreSQL của bạn.
Sau đó tạo bảng và dữ liệu mẫu:

```bash
python -m app.seed
```

Lệnh này **xóa sạch database** rồi tạo lại: 3 giảng viên, 10 sinh viên, 9 lớp học và kết quả điểm danh giả lập.

### 3. Frontend

```bash
cd frontend
npm install
```

## Chạy hằng ngày

Mở 2 cửa sổ lệnh:

```bash
# Cửa sổ 1: backend (http://localhost:8000, tài liệu API ở http://localhost:8000/docs)
cd backend
.venv\Scripts\activate
uvicorn app.main:app --reload

# Cửa sổ 2: frontend (http://localhost:5173)
cd frontend
npm run dev
```

Mở trình duyệt vào **http://localhost:5173**.

### Tài khoản mẫu (mật khẩu = số CCCD)

| Mã cán bộ | Mật khẩu | Họ tên | Vai trò |
|---|---|---|---|
| `GV1001` | `001085012345` | TS. Trần Quang Minh | Giảng viên (7 lớp ở 2 kỳ) |
| `GV1002` | `001188067890` | ThS. Lê Thu Hà | Giảng viên (2 lớp) |
| `AD0001` | `001080011111` | Hoàng Văn Quân | Admin (xem và sửa mọi lớp) |

Tài khoản sinh viên (đăng nhập app Android): tên đăng nhập là MSSV, mật khẩu là CCCD (xem `backend/app/seed.py`),
ví dụ `20210012` / `001203001234`.

### Thử chức năng QR

QR chỉ mở được quanh giờ tan học, nên có sẵn lệnh tạo 1 lớp thử nghiệm tan học sau vài phút nữa:

```bash
cd backend
python -m app.demo_qr        # lớp 999999 của GV1001, tan học sau 4 phút
python -m app.demo_qr 2      # tan học sau 2 phút
```

Tải lại trang web, đăng nhập `GV1001`, bấm **Mở QR** ở lớp 999999. Chạy lại lệnh là thử lại được từ đầu.
Lớp thử này lặp lại mọi tuần nên các tuần trước sẽ hiện "vắng" cả lớp, chạy `python -m app.seed` để xóa nó.

### Chạy app Android

Hướng dẫn đầy đủ (máy ảo, điện thoại thật, kịch bản thử) ở [docs/09](docs/09-ket-noi-app-voi-he-thong.md) mục 7. Tóm tắt:

1. Đặt ảnh chân dung của bạn vào `image/students/20210012.jpg`, rồi trong `backend` chạy
   `python tools/build_face_vectors.py` (ở thư mục gốc `hustattend`) để tính vector khuôn mặt gốc.
2. Chạy backend như bình thường: `uvicorn app.main:app --reload`.
3. Cắm điện thoại (đã bật Gỡ lỗi USB) vào máy tính, hoặc bật máy ảo, rồi chạy trong cửa sổ lệnh (cmd):
   `%LOCALAPPDATA%\Android\Sdk\platform-tools\adb reverse tcp:8000 tcp:8000` (mỗi lần cắm lại cáp / bật lại máy ảo).
   Mở thư mục `android/` bằng Android Studio, chọn thiết bị rồi bấm ▶.
4. Tạo buổi học thử vào học sau 5 phút: `python -m app.demo_lesson`, rồi đăng nhập app `20210012` / `001203001234`
   để check-in; đăng nhập web `GV1001` để mở QR cho lớp `999998` khi gần tan học.
20210087 001303005678
### Chạy test backend

```bash
cd backend
pytest
```

## Ảnh sinh viên

Đặt ảnh vào `image/students/<MSSV>.jpg`, xem [image/README.md](image/README.md).

## Cấu trúc thư mục

```
hustattend/
├── backend/            máy chủ API (FastAPI)
│   ├── app/            mã nguồn
│   ├── tests/          test tự động (pytest)
│   └── .env            cấu hình riêng của máy (không chia sẻ)
├── frontend/           trang web giảng viên (Vue 3)
│   └── src/
├── android/            app Android của sinh viên (Kotlin)
│   └── app/src/main/   mã nguồn Kotlin, giao diện XML, mô hình .tflite
├── mobile_facenet-tflite-float/   mô hình nhận diện khuôn mặt MobileFaceNet
├── database/
│   └── schema.sql      câu lệnh SQL tạo bảng (để tham khảo, đưa vào báo cáo)
├── image/              ảnh sinh viên (dùng để tính vector khuôn mặt gốc) và ảnh minh chứng xin nghỉ
└── docs/               tài liệu học code
```

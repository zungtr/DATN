# Tài liệu học code HUSTAttend

Bộ tài liệu này giúp bạn **hiểu từng dòng code** của project và **tự viết lại được toàn bộ** từ đầu.
Tài liệu viết cho sinh viên đã biết lập trình cơ bản (biến, hàm, vòng lặp, if/else), biết SQL cơ bản
(SELECT, INSERT, khóa chính, khóa ngoại) và HTML/CSS/JavaScript cơ bản. Phần app Android (bài 6 đến bài 10)
**không** yêu cầu biết trước Kotlin hay Android: bài 6 dạy từ đầu những gì cần dùng.

## Mục lục

| Bài | Nội dung | Thời gian gợi ý |
|---|---|---|
| [Bài 1. Tổng quan và kiến trúc](01-tong-quan-va-kien-truc.md) | Hệ thống gồm những phần nào, 1 request đi qua những đâu, vì sao thiết kế như vậy | 1 buổi |
| [Bài 2. Cơ sở dữ liệu](02-co-so-du-lieu.md) | 11 bảng, ý nghĩa từng cột, "buổi học ảo", câu SQL để tự kiểm tra | 1 buổi |
| [Bài 3. Backend (FastAPI)](03-backend.md) | Đọc từng file Python, luồng đăng nhập, xem buổi học, sửa điểm danh, mở QR, viết test | 2-3 buổi |
| [Bài 4. Frontend (Vue 3)](04-frontend.md) | Vue cơ bản, cây component, luồng dữ liệu, đọc từng component | 2-3 buổi |
| [Bài 5. Tự xây dựng lại và bài tập](05-tu-xay-dung-lai.md) | Lộ trình 10 bước viết lại backend + web, bài tập mở rộng, câu hỏi ôn bảo vệ | tùy bạn |
| **Phần app Android của sinh viên** | | |
| [Bài 6. Kiến thức nền Kotlin và Android](06-android-kien-thuc-nen.md) | Cài Android Studio, Kotlin cơ bản, Activity, giao diện XML, luồng giao diện và luồng phụ, xin quyền, Gradle | 2 buổi |
| [Bài 7. Đọc code app từng file](07-android-doc-tung-file.md) | Bản đồ màn hình, đọc 16 file Kotlin theo thứ tự, màn hình điểm danh từng bước | 2-3 buổi |
| [Bài 8. Nhận diện khuôn mặt](08-nhan-dien-khuon-mat.md) | MobileFaceNet, cắt ảnh theo 2 mắt, vector và độ giống cosine, ngưỡng, giới hạn và rủi ro | 1-2 buổi |
| [Bài 9. Nối app với backend và web](09-ket-noi-app-voi-he-thong.md) | API của app, vé check-out, kết quả hiện lên web, **chạy thử cả hệ thống** | 1-2 buổi |
| [Bài 10. Tự xây dựng lại app, bài tập, câu hỏi bảo vệ](10-tu-xay-dung-lai-app-android.md) | Lộ trình 12 bước viết lại app, bài tập mở rộng, 20 câu hỏi ôn bảo vệ | tùy bạn |

## Cách học hiệu quả

1. **Chạy project trước** (xem [README](../README.md) ở thư mục gốc). Bấm thử mọi chức năng trên web
   để biết "nó làm được gì" trước khi đọc "nó làm thế nào".
2. **Đọc tài liệu và mở code song song.** Tài liệu chỉ ra file nào, hàm nào; bạn mở đúng file đó trong
   VS Code và đọc cả phần chú thích trong code.
3. **Sửa thử để quan sát.** Ví dụ đổi `QR_LIFETIME_SECONDS = 20` thành `5` trong `backend/app/config.py`,
   chạy lại và xem QR hết hạn sau 5 giây. Sửa xong nhớ trả lại như cũ.
4. **Dùng trang tài liệu API tự sinh** ở http://localhost:8000/docs để gọi thử từng API mà không cần frontend.
5. **Làm bài tập ở bài 5 và bài 10.** Chỉ khi tự viết được thì mới thật sự hiểu.
6. **Với app Android:** chạy app trên máy ảo trước (bài 9 mục 7), bấm thử mọi màn hình, rồi mới đọc code.
   Khi app lỗi, xem tab **Logcat** trong Android Studio (giống tab Console của trình duyệt).

## Từ điển thuật ngữ

| Thuật ngữ | Giải thích ngắn |
|---|---|
| **Frontend** | Phần chạy trên trình duyệt, người dùng nhìn thấy và bấm vào (thư mục `frontend/`). |
| **Backend** | Phần chạy trên máy chủ, xử lý logic và đọc/ghi database (thư mục `backend/`). |
| **API** | "Cửa giao tiếp" của backend. Frontend gửi yêu cầu tới API, API trả về dữ liệu. |
| **Endpoint** | 1 địa chỉ API cụ thể, vd `GET /api/timetable`. |
| **HTTP method** | Loại yêu cầu: `GET` (lấy dữ liệu), `POST` (tạo mới / thực hiện hành động), `PUT` (sửa). |
| **Request / Response** | Yêu cầu gửi đi / phản hồi nhận về. |
| **JSON** | Định dạng văn bản để gửi dữ liệu, vd `{"username": "GV1001", "is_admin": false}`. |
| **Status code** | Mã kết quả của response: `200` thành công, `400` yêu cầu sai, `401` chưa đăng nhập, `403` không có quyền, `404` không tìm thấy, `422` dữ liệu gửi lên sai kiểu. |
| **ORM** | Cách làm việc với database bằng class Python thay vì viết SQL tay (thư viện SQLAlchemy). |
| **Hash (băm)** | Biến mật khẩu thành chuỗi không đảo ngược được. Database chỉ lưu chuỗi băm. |
| **Token (JWT)** | "Giấy thông hành" backend cấp sau khi đăng nhập đúng. Frontend gửi kèm token trong mọi request sau đó. |
| **CORS** | Cơ chế trình duyệt chặn trang web gọi API ở địa chỉ khác, trừ khi backend cho phép. |
| **Component** | 1 mảnh giao diện tái sử dụng được trong Vue, vd nút "Mở QR" là component `QrButton.vue`. |
| **Props / Emit** | Component cha truyền dữ liệu xuống con qua **props**; con báo sự kiện lên cha qua **emit**. |
| **Reactive** | Dữ liệu "phản ứng": giá trị đổi thì giao diện tự vẽ lại, không cần tự sửa HTML. |
| **Kotlin** | Ngôn ngữ lập trình chính thức để viết app Android (thư mục `android/`). |
| **Activity** | 1 màn hình của app Android, vd `LoginActivity` là màn hình đăng nhập. |
| **Layout (XML)** | File mô tả giao diện 1 màn hình Android, nằm trong `res/layout/`, giống HTML của trang web. |
| **Intent** | "Lời nhắn" để mở màn hình khác, có thể gửi kèm dữ liệu (extra). |
| **Luồng giao diện (main thread)** | Luồng duy nhất được vẽ giao diện. Gọi mạng phải làm ở luồng phụ (`thread { }`), xong quay về bằng `runOnUiThread { }`. |
| **Gradle** | Công cụ build app Android và tải thư viện (giống `pip` / `npm`). |
| **Emulator (máy ảo)** | Điện thoại Android giả lập trên máy tính. |
| **adb reverse** | Lệnh nối 1 cổng của điện thoại/máy ảo sang cổng của máy tính qua cáp USB. App gọi `127.0.0.1:8000` là tới backend trên máy tính. |
| **ML Kit** | Bộ thư viện AI của Google chạy trên điện thoại; project dùng để tìm khuôn mặt và 2 mắt. |
| **TFLite / LiteRT** | Định dạng và bộ chạy mô hình AI gọn nhẹ cho điện thoại (file `.tflite`). |
| **Vector khuôn mặt (embedding)** | Dãy 128 số do MobileFaceNet tạo ra từ 1 ảnh khuôn mặt. Cùng người thì 2 vector gần nhau. |
| **Độ giống cosine** | Cos của góc giữa 2 vector, từ -1 đến 1; càng gần 1 càng giống. Ngưỡng của project là 0.45. |
| **Vé check-out (ticket)** | JWT đặc biệt backend cấp khi sinh viên quét đúng mã QR, dùng để check-out sau đó dù QR đã hết 20 giây. |
| **Base64** | Cách viết dữ liệu nhị phân (vd file ảnh) thành chuỗi chữ để gửi trong JSON. |
| **AlarmManager** | Dịch vụ hẹn giờ của Android; project dùng để hiện thông báo đúng lúc mở check-in / check-out. |

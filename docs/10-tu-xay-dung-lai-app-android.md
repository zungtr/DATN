# Bài 10. Tự xây dựng lại app Android, bài tập và câu hỏi bảo vệ

Giống bài 5: cách học chắc nhất là **tự viết lại từ đầu** trong 1 project trống, chỉ mở code gốc khi bí.
Lộ trình dưới đây đi từ "app hiện chữ Hello" đến app hoàn chỉnh trong 12 bước. Mỗi bước có **mục tiêu**,
**việc cần làm** và **cách tự kiểm tra**. Bước nào chạy được mới sang bước sau.

Bạn có thể giữ nguyên backend của project (đã có đủ API cho app), chỉ viết lại app. Nếu muốn hiểu cả phía backend
thì ở các bước có ghi "(backend)", hãy tự viết API đó trước khi viết app.

---

## Phần A. Lộ trình 12 bước

### Bước 1. Project trống và "Hello"
- Android Studio → **New Project** → chọn **Empty Views Activity** (không chọn "Empty Activity" vì mẫu đó dùng
  Jetpack Compose, khác hẳn cách project viết giao diện bằng XML). Language: **Kotlin**. Minimum SDK: **API 26**.
  Package name: `com.hustattend.app`.
- Sửa `activity_main.xml` thành 1 `TextView` chữ "Xin chào".
- **Kiểm tra:** bấm ▶, máy ảo hiện "Xin chào".

### Bước 2. Màn hình đăng nhập "giả"
- Tạo `LoginActivity` + `activity_login.xml` (2 ô nhập, 1 nút). Khai báo trong Manifest, chuyển `LAUNCHER` sang nó.
- Bấm nút: nếu 2 ô không trống thì `startActivity(Intent(this, MainActivity::class.java))` rồi `finish()`.
- **Kiểm tra:** để trống thì hiện Toast; nhập đủ thì sang trang chủ, bấm "quay lại" thì thoát app.

### Bước 3. Gọi API đăng nhập thật
- (backend) `POST /api/student/login`, `GET /api/student/me` và `get_current_student`.
- Manifest: quyền `INTERNET`, `android:usesCleartextTraffic="true"`.
- Viết `Api.kt` chỉ với `init`, `sendRequest`, `login`, `getMe`; `App.kt` gọi `Api.init`; `Models.kt` chỉ có `Student`.
- Trong `LoginActivity`: `thread { Api.login(...); runOnUiThread { ... } }`.
- **Kiểm tra:** sai mật khẩu hiện "Sai mã số sinh viên hoặc mật khẩu"; tắt backend hiện "Không kết nối được máy chủ".
  Tắt app mở lại thì vào thẳng trang chủ (token đã lưu).

### Bước 4. Trang chủ: thẻ sinh viên
- `activity_main.xml`: phần đầu đỏ, thẻ sinh viên (ảnh, tên, ngành, MSSV).
- `onResume` → `thread { Api.getMe() }` → điền thông tin. Viết `loadImage` + `Api.downloadImage`.
- Viết `ProfileActivity` (thông tin cá nhân, nút đăng xuất) và `showError` (lỗi 401 thì về màn hình đăng nhập).
- **Kiểm tra:** thấy đúng tên, ảnh. Đăng xuất xong mở lại app thì phải đăng nhập lại.

### Bước 5. Thời khóa biểu: dữ liệu và trang chủ
- (backend) `GET /api/student/timetable` (tự viết theo bài 9 mục 3; khó nhất là vòng `for week in range(...)`).
- `Models.kt`: `Term`, `ClassInfo`, `Lesson`, `Timetable`, `parseMoment`. `Utils.kt`: `Clock`, `formatTime`, `formatDate`.
- Trang chủ: **lúc đầu** chỉ 1 `TextView` hiện buổi học sắp tới "06:45 - Kỹ thuật phần mềm" (`chooseNextLesson`).
  Sau đó thêm đồng hồ chạy từng giây (`Handler` + `startTicking`), rồi tiêu đề thời gian của buổi học (bước 7).
- **Kiểm tra:** so với lịch trên trang web của giảng viên dạy lớp đó: cùng ngày, cùng giờ, cùng phòng.

### Bước 6. Màn hình thời khóa biểu và chi tiết lớp
- `TimetableActivity` tab 1: lịch tháng 6 × 7 (`showCalendar`), bấm ngày hiện buổi học ngày đó.
- Tab 2: `Spinner` chọn kỳ (`GET /api/student/terms`) + thẻ lớp. `ClassDetailActivity` tự lọc từ thời khóa biểu.
- Thanh điều hướng dưới (`view_bottom_bar.xml`, `setupBottomBar`) và thanh tiêu đề (`view_top_bar.xml`, `setupTopBar`).
- **Kiểm tra:** chuyển tháng, chọn kỳ cũ, số buổi vắng khớp với trang web.

### Bước 7. Màn hình buổi học và 2 ô CHECK-IN / CHECK-OUT
- (backend) `GET /api/student/lessons/{lớp}/{ngày}`.
- `LessonActivity`: thông tin + kết quả. `view_tiles.xml` + `AttendanceTiles.kt`: viết `getTileState` trước, in kết
  quả ra `Log.d(...)` để kiểm tra; rồi mới làm màu sắc, nhấp nháy. Thêm `Handler` cập nhật mỗi giây.
- Trang chủ: `showLessonHeader` (tiêu đề buổi học theo thời gian thực) và thẻ **Quy tắc điểm danh**.
- **Kiểm tra:** chạy `python -m app.demo_lesson 12 20` (vào học sau 12 phút): ô CHECK-IN đang mờ "Mở lúc ...",
  2 phút sau tự chuyển sang nhấp nháy, và 22 phút sau (10 phút sau giờ vào học) tự về mờ.

### Bước 8. Check-in: MSSV và GPS (chưa có khuôn mặt)
- (backend) `POST .../check-in` + `distance_in_meters` + test (bài 5 B5 có khung code).
- `AttendanceActivity` với 4 khối: loading, code, location, done. Xin quyền vị trí, `getCurrentLocation`,
  `Location.distanceBetween`, chặn vị trí giả.
- **Tạm thời** gửi `faceScore = 1.0f` để thử trọn luồng. Ghi chú `// TODO: bỏ dòng này ở bước 10` cho khỏi quên.
- **Kiểm tra:** check-in được, web hiện "Đã check-in". Đặt vị trí máy ảo ở TP.HCM thì bị từ chối.

### Bước 9. Nhận diện khuôn mặt trên máy tính trước
- (backend) Viết `build_face_vectors.py` (bài 8 mục 6). Thử với vài ảnh: cùng người phải > 0.6, khác người phải < 0.3.
- **Kiểm tra:** `python tools/build_face_vectors.py` in "xong" cho sinh viên có ảnh; cột `main_vector_image` trong pgAdmin có 128 số.

> Làm trên máy tính trước vì dễ thử nghiệm (in số, xem ảnh cắt bằng `cv2.imwrite`) hơn nhiều so với trên điện thoại.
> Khi chắc chắn cách cắt ảnh đúng rồi mới "dịch" sang Kotlin.

### Bước 10. Nhận diện khuôn mặt trên điện thoại
- Thêm thư viện CameraX, ML Kit, LiteRT; chép `face_recognizer.tflite` vào `app/src/main/assets/`.
- Làm từng hàm của `FaceRecognizer`, mỗi hàm xong thì kiểm tra ngay:
  1. `startCamera` → thấy hình camera trên `PreviewView`.
  2. `findFace` → hiện Toast "thấy mặt" / lý do lỗi.
  3. `cropFace` → hiện ảnh 112 × 112 lên `ImageView`: mặt phải nằm giữa, 2 mắt ở khoảng 46% chiều cao.
  4. `getFaceVector` + `compare` → hiện độ giống.
- Bỏ dòng `faceScore = 1.0f` tạm ở bước 8.
- Khi thêm khuôn mặt, đặt bước khuôn mặt TRƯỚC bước vị trí (MSSV → khuôn mặt → vị trí), giống app hoàn chỉnh.
- **Kiểm tra:** chính bạn được khoảng 0.6 đến 0.8; bạn khác dưới 0.3.

### Bước 11. Check-out bằng QR
- (backend) `create_checkout_ticket`, `is_valid_checkout_ticket`, `POST .../verify-qr`, `POST .../check-out`, sửa `read_token`.
- App: khối `panel_qr`, `ScanContract` (ZXing), biến `ticket`, `stepNumber` cho 4 bước.
- **Kiểm tra:** kịch bản đầy đủ ở bài 9 mục 7.5.

### Bước 12. Xin nghỉ, thông báo, hoàn thiện
- (backend) `POST .../leave`. App: `LeaveActivity` (nhập lý do và đường link minh chứng).
- (backend) `PUT` và `DELETE .../leave` để sửa / hủy đơn. App: chế độ `edit` của `LeaveActivity`, 2 nút ở `LessonActivity`.
- `Notifications.kt`: kênh thông báo, `AlarmManager`, `AlarmReceiver`.
- Giao diện tràn viền (`setupSystemBars`), màu sắc, biểu tượng theo ảnh mẫu.
- **Kiểm tra:** xin nghỉ buổi tuần sau → web hiện "Vắng có phép" và xem được ảnh minh chứng.
  Chạy `python -m app.demo_lesson 12 20`, mở app ở trang chủ (để app tải thời khóa biểu và hẹn giờ) rồi tắt app:
  đúng 2 phút sau có thông báo "Đã mở check-in".

---

## Phần B. Bài tập mở rộng (từ dễ đến khó)

### B1. Dễ: đổi ngưỡng nhận diện mà không build lại app
Đổi `FACE_MATCH_THRESHOLD` trong `backend/app/config.py` thành `0.6`, khởi động lại backend, check-in lại.
Câu hỏi: dòng "(cần từ ...)" trên app đổi theo nhờ đâu? Vì sao không phải sửa app?

### B2. Dễ: đổi nhịp nhấp nháy
Trong `AttendanceTiles.kt`, cho ô nhấp nháy chậm hơn (1 giây mỗi lượt) và mờ hẳn xuống 0.1. Chỉ sửa 2 con số.

### B3. Dễ: hiện khoảng cách ở màn hình hoàn thành
Lưu khoảng cách tính ở bước 3 vào 1 biến, rồi hiện thêm dòng "Khoảng cách tới phòng: 35 m" trong `showDone`.

### B4. Trung bình: nút "Tải lại" ở trang chủ
Thêm 1 nút nhỏ ở góc phần đầu đỏ, bấm thì gọi `loadData()`. Nâng cao: dùng `SwipeRefreshLayout` (kéo xuống để tải lại),
phải thêm thư viện `androidx.swiperefreshlayout`.

### B5. Trung bình: giảng viên xem vị trí check-in trên web
- Backend: thêm `check_in_latitude`, `check_in_longitude` vào schema trả về cho popup điểm danh của web.
- Frontend: trong `AttendancePopover.vue`, nếu có tọa độ thì hiện link
  `https://www.google.com/maps?q=<vĩ độ>,<kinh độ>`.
- Câu hỏi: tọa độ này có đáng tin tuyệt đối không? (Gợi ý: bài 8 mục 8.1.)

### B6. Khó: chống ảnh giả bằng "nháy mắt"
- Bật `setClassificationMode(FaceDetectorOptions.CLASSIFICATION_MODE_ALL)` cho ML Kit.
- Dùng thêm `ImageAnalysis` của CameraX để nhận liên tục từng khung hình, mỗi khung gọi ML Kit, đọc
  `face.leftEyeOpenProbability` và `face.rightEyeOpenProbability`.
- Chỉ cho chụp khi đã thấy: mắt mở (> 0.8) → mắt nhắm (< 0.2) → mắt mở lại, trong vòng 5 giây.
- Thử lại bằng cách đưa 1 ảnh chụp lên trước camera: phải bị chặn.

### B7. Khó: gửi vector thay vì điểm số
- App gửi `face_vector` (128 số) thay vì `face_score`.
- Backend tự tính cosine giữa `face_vector` và `student.main_vector_image` (viết bằng vòng `for` thuần Python, hoặc numpy),
  so với `FACE_MATCH_THRESHOLD`.
- Sửa `CheckInRequest`, `CheckOutRequest`, `check_face` và các test.
- Câu hỏi: cách này an toàn hơn cách cũ ở điểm nào? Vẫn còn rủi ro gì? Ảnh có bị gửi lên máy chủ không?

### B8. Khó: hẹn lại thông báo sau khi khởi động lại điện thoại
Thêm quyền `RECEIVE_BOOT_COMPLETED`, 1 `BroadcastReceiver` nhận `android.intent.action.BOOT_COMPLETED`, trong đó gọi
API thời khóa biểu (nhớ: phải chạy trong `thread`, và token có thể đã hết hạn) rồi `scheduleLessonAlarms`.

### B9. Khó: chọn lại ảnh gốc ngay trên trang web
Admin tải ảnh sinh viên lên qua trang web → backend lưu vào `image/students/` → gọi luôn các hàm trong
`build_face_vectors.py` để tính lại vector cho sinh viên đó. Nhớ kiểm tra quyền admin.

---

## Phần C. Câu hỏi ôn tập để bảo vệ đồ án (phần app Android)

**Kiến trúc và kết nối**
1. Vẽ sơ đồ toàn hệ thống (app, web, backend, database). Dữ liệu điểm danh sinh viên tạo ra trên app đến được màn hình
   giảng viên bằng đường nào?
2. Vì sao app và web dùng chung 1 backend? Nếu app tự tính trạng thái điểm danh thì có vấn đề gì?
3. App và backend trao đổi dữ liệu bằng gì? Đăng nhập giữ phiên bằng gì? Đăng xuất làm gì?
4. App biết giờ hiện tại bằng cách nào? Nếu sinh viên chỉnh đồng hồ điện thoại sớm 10 phút thì sao?

**Android**
5. Activity là gì? Vòng đời gồm những hàm nào? Vì sao trang chủ tải dữ liệu ở `onResume`?
6. Vì sao không được gọi mạng trên luồng giao diện? Project xử lý thế nào?
7. Ô CHECK-IN tự đổi trạng thái đúng giờ bằng cách nào? Có cần máy chủ báo không?
8. Thông báo "Đã mở check-in" được tạo ra thế nào khi app đang tắt? Hạn chế của cách này?
9. App xin những quyền gì, xin lúc nào? Người dùng từ chối quyền vị trí thì app làm gì?

**Nhận diện khuôn mặt**
10. Trình bày 4 bước xác thực khuôn mặt trên điện thoại. Mô hình nào, đầu vào và đầu ra là gì?
11. Vector gốc của sinh viên được tạo ở đâu, khi nào, bằng cách nào? Vì sao 2 bên phải cắt ảnh giống hệt nhau?
12. Độ giống cosine là gì? Ngưỡng 0.6 được chọn dựa trên cơ sở nào? Tăng/giảm ngưỡng thì được gì, mất gì?
13. Ảnh khuôn mặt có gửi lên máy chủ không? Vậy máy chủ dựa vào đâu để tin? Rủi ro và cách khắc phục?
14. Đưa ảnh chụp của bạn khác lên trước camera thì có điểm danh hộ được không? Đề xuất giải pháp.

**Nghiệp vụ và bảo mật**
15. Liệt kê các bước kiểm tra của API check-in theo đúng thứ tự. Vì sao app đã kiểm tra rồi mà backend vẫn kiểm tra lại?
16. Mã QR chỉ sống 20 giây, nhưng các bước sau quét có thể mất 2 phút. Hệ thống giải quyết thế nào mà không thêm cột vào
    database? Vì sao "vé" đó không làm giả được và không dùng thay token đăng nhập được?
17. Sinh viên ở nhà nhờ bạn trên lớp quét QR rồi gửi mã qua tin nhắn. Có check-out được không? Những lớp kiểm tra nào
    chặn được, lớp nào không?
18. Chặn vị trí giả (Fake GPS) bằng cách nào? Cách đó có chặn được mọi trường hợp không?
19. Check-out có đổi trạng thái điểm danh trong database không? Vậy vì sao không check-out thì bị tính vắng?
20. Vì sao ảnh minh chứng gửi dạng base64 trong JSON? Ưu nhược điểm so với `multipart/form-data`?

Trả lời được hết các câu trên bằng lời của mình (kèm chỉ ra đúng file, đúng hàm trong code), bạn đã nắm vững cả hệ thống.
Chúc bạn bảo vệ thành công!

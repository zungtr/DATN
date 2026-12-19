# Bài 7. Đọc code app Android từng file

Mục tiêu của bài: đọc hiểu **mọi file** trong `android/app/src/main/`, biết mỗi dòng code quan trọng làm gì
và vì sao viết như vậy. Bài này đi theo thứ tự "phụ thuộc": file được nhiều file khác dùng thì đọc trước.

Cần đọc trước: bài 6 (cú pháp Kotlin, Activity, XML, `thread` + `runOnUiThread`).

> Mở Android Studio song song, mỗi mục mở đúng file đó và đọc cả chú thích trong code.
> Tài liệu chỉ trích những đoạn quan trọng, phần còn lại chú thích trong code đã giải thích.

---

## 1. Bản đồ màn hình

```mermaid
flowchart TD
    L[LoginActivity<br/>Đăng nhập] -->|đăng nhập đúng| M[MainActivity<br/>Trang chủ]
    M -->|ô CHECK-IN / CHECK-OUT đang mở| A[AttendanceActivity<br/>Các bước điểm danh]
    M -->|bấm tên buổi học sắp tới| LE[LessonActivity<br/>1 buổi học]
    M -->|Thời khóa biểu / Danh sách lớp| T[TimetableActivity<br/>Lịch tháng + Danh sách lớp]
    M -->|thẻ sinh viên / Cá nhân| P[ProfileActivity<br/>Thông tin cá nhân]
    T -->|bấm 1 buổi trong ngày| LE
    T -->|bấm 1 lớp| C[ClassDetailActivity<br/>Chi tiết lớp]
    C -->|bấm 1 tuần| LE
    LE -->|ô đang mở| A
    LE -->|Xin nghỉ có phép / Sửa đơn| LV[LeaveActivity<br/>Xin nghỉ, sửa đơn]
    P -->|Đăng xuất| L
```

Đối chiếu với ảnh mẫu của app sinh viên HUST:

| Ảnh mẫu | Màn hình trong project | Layout |
|---|---|---|
| Trang chủ: đầu đỏ, thẻ sinh viên, lịch tuần, mục "Học tập", thanh dưới | `MainActivity` | `activity_main.xml` |
| Thời khóa biểu: lịch tháng có chấm đỏ, danh sách buổi học ngày đang chọn | `TimetableActivity`, tab 1 | `activity_timetable.xml` |
| Danh sách lớp: chọn kỳ, các thẻ lớp | `TimetableActivity`, tab 2 | `activity_timetable.xml` |
| Chi tiết lớp: thông tin, lịch học, số buổi vắng | `ClassDetailActivity` | `activity_class_detail.xml` |

---

## 2. Cấu trúc thư mục

```
android/
├── settings.gradle.kts, build.gradle.kts, gradle.properties   cấu hình Gradle (bài 6 mục 4)
├── gradlew, gradlew.bat, gradle/wrapper/                       "Gradle mang theo", không cần cài Gradle
└── app/
    ├── build.gradle.kts                  thông tin app + danh sách thư viện
    └── src/main/
        ├── AndroidManifest.xml           quyền, danh sách màn hình
        ├── assets/face_recognizer.tflite mô hình nhận diện khuôn mặt (chép từ thư mục mobile_facenet-tflite-float)
        ├── java/com/hustattend/app/      16 file Kotlin
        │   ├── Config.kt                 địa chỉ máy chủ, tên file mô hình, múi giờ
        │   ├── App.kt                    chạy đầu tiên khi mở app
        │   ├── Api.kt                    gọi API của backend
        │   ├── Models.kt                 các class dữ liệu + đọc JSON
        │   ├── Utils.kt                  hàm dùng chung: đồng hồ, định dạng, thanh trên/dưới, báo lỗi...
        │   ├── AttendanceTiles.kt        2 ô CHECK-IN / CHECK-OUT
        │   ├── Notifications.kt          hẹn giờ thông báo
        │   ├── FaceRecognizer.kt         nhận diện khuôn mặt (bài 8)
        │   └── 8 file ...Activity.kt     8 màn hình
        └── res/
            ├── layout/                   16 file giao diện XML
            ├── drawable/                 hình nền (bo góc, màu) và biểu tượng dạng vector
            ├── drawable-nodpi/logo.png   logo trường
            ├── mipmap-anydpi-v26/        biểu tượng app
            └── values/colors.xml, themes.xml   bảng màu, giao diện chung
```

**Thứ tự đọc:** `Config → App → Api → Models → Utils → AttendanceTiles → Notifications → LoginActivity →
MainActivity → TimetableActivity → ClassDetailActivity → LessonActivity → LeaveActivity → ProfileActivity →
FaceRecognizer → AttendanceActivity`.

---

## 3. `Config.kt` và `App.kt`

`Config` là 1 `object` chứa 3 hằng số. Quan trọng nhất là địa chỉ máy chủ:

```kotlin
const val SERVER_URL = "http://127.0.0.1:8000"
```

`127.0.0.1` nghĩa là "chính máy này", tức là chính điện thoại. Backend lại chạy trên máy tính, vậy sao gọi được?
Nhờ lệnh `adb reverse tcp:8000 tcp:8000` chạy trên máy tính (bài 9 mục 7.3): nó nối cổng 8000 của điện thoại
sang cổng 8000 của máy tính qua cáp USB. App gọi `127.0.0.1:8000` trên điện thoại thì thật ra là gọi tới backend
trên máy tính. Cách này dùng được cho cả điện thoại thật lẫn máy ảo, không cần biết IP, không cần chung Wi-Fi.

`App` kế thừa `Application`: Android tạo nó **trước mọi màn hình**. Nó làm 2 việc chuẩn bị:
`Api.init(this)` (mở SharedPreferences) và `createNotificationChannel(this)`. Muốn Android dùng lớp này thì
Manifest phải có `android:name=".App"`.

---

## 4. `Api.kt`: gọi API của backend

File này là "cầu nối" duy nhất giữa app và backend, đóng vai trò giống `frontend/src/api.ts` của trang web.
Mỗi hàm công khai ứng với đúng 1 API trong `backend/app/routers/student_app.py`.

### 4.1. Hàm trung tâm `sendRequest`

Mọi request đều đi qua hàm này. Đọc theo các bước:

```kotlin
private fun sendRequest(method: String, path: String, body: String?, contentType: String?): String {
    try {
        // 1. Mở kết nối tới "địa chỉ máy chủ + đường dẫn", vd http://127.0.0.1:8000/api/student/me
        val connection = URL(getServerUrl() + path).openConnection() as HttpURLConnection
        connection.requestMethod = method               // "GET" hoặc "POST"

        // 2. Gửi kèm token (nếu đã đăng nhập), giống axios interceptor của trang web
        val token = getToken()
        if (token != null) {
            connection.setRequestProperty("Authorization", "Bearer $token")
        }

        // 3. Ghi nội dung gửi lên (nếu có)
        if (body != null) {
            connection.doOutput = true
            connection.setRequestProperty("Content-Type", contentType)
            ...write(body.toByteArray(Charsets.UTF_8))
        }

        // 4. Đọc kết quả: thành công (2xx) đọc ở inputStream, lỗi đọc ở errorStream
        val code = connection.responseCode
        val stream = if (code in 200..299) connection.inputStream else connection.errorStream
        ...
        // 5. Lỗi thì ném ApiException kèm câu báo lỗi tiếng Việt của backend
        if (code !in 200..299) {
            throw ApiException(code, readErrorMessage(text, code))
        }
        return text
    } catch (e: IOException) {
        // Không có mạng / sai địa chỉ / backend chưa chạy
        throw ApiException(0, "Không kết nối được máy chủ " + getServerUrl())
    }
}
```

`readErrorMessage` lấy câu báo lỗi trong `{"detail": "..."}`. Đây là lý do backend luôn viết `detail` bằng
tiếng Việt dễ hiểu: app chỉ việc hiện nguyên câu đó cho sinh viên (vd "Bạn đang cách phòng D9-301 khoảng 2500 m,
vượt quá 300 m cho phép").

### 4.2. Các hàm API

| Hàm Kotlin | API | Trả về |
|---|---|---|
| `login(username, password)` | `POST /api/student/login` (dạng **form**, giống trang web) | lưu token vào SharedPreferences |
| `getMe()` | `GET /api/student/me` | `Student` (có vector khuôn mặt gốc) |
| `getTerms()` | `GET /api/student/terms` | `List<Term>` |
| `getTimetable(termCode)` | `GET /api/student/timetable?term_code=...` | `Timetable`, đồng thời chỉnh `Clock` |
| `getLesson(classCode, lessonDate)` | `GET /api/student/lessons/{lớp}/{ngày}` | `Lesson` |
| `checkIn(...)` | `POST .../check-in` | `Lesson` sau khi check-in |
| `verifyQr(classCode, lessonDate, code)` | `POST .../verify-qr` | chuỗi "vé check-out" |
| `checkOut(..., ticket)` | `POST .../check-out` | `Lesson` sau khi check-out |
| `requestLeave(..., reason, evidenceBase64)` | `POST .../leave` | `Lesson` sau khi xin nghỉ |
| `updateLeave(..., reason, evidenceBase64)` | `PUT .../leave` | `Lesson` sau khi sửa đơn |
| `cancelLeave(classCode, lessonDate)` | `DELETE .../leave` | `Lesson` sau khi hủy đơn (`status = null`) |
| `downloadImage(path)` | `GET /images/...` | `Bitmap` hoặc `null` |

Ví dụ 1 hàm gửi JSON:

```kotlin
fun checkIn(classCode: String, lessonDate: String, studentCode: String,
            latitude: Double, longitude: Double, faceScore: Float): Lesson {
    val body = JSONObject()                 // tạo JSON rỗng {}
    body.put("student_code", studentCode)   // {"student_code": "20210012"}
    body.put("latitude", latitude)
    body.put("longitude", longitude)
    body.put("face_score", faceScore.toDouble())
    return parseLesson(postJson(lessonPath(classCode, lessonDate) + "/check-in", body))
}
```

Tên trường JSON (`student_code`, `face_score`...) phải **khớp từng chữ** với class `CheckInRequest` trong
`backend/app/schemas.py`. Sai 1 chữ thì backend trả lỗi 422.

> **Vì sao không dùng thư viện Retrofit / OkHttp như app chuyên nghiệp?** `HttpURLConnection` và `JSONObject`
> có sẵn trong Android, không cần học thêm thư viện, đọc code là thấy rõ request được tạo ra thế nào.

---

## 5. `Models.kt`: dữ liệu và đọc JSON

5 class dữ liệu ứng với các dạng JSON của backend:

| Class Kotlin | Schema backend (`schemas.py`) |
|---|---|
| `Student` | `StudentMeResponse` |
| `Term` | `TermResponse` |
| `ClassInfo` | `ClassResponse` |
| `Lesson` | `StudentLessonResponse` |
| `Timetable` | `StudentTimetableResponse` |

**Quy ước thời gian quan trọng:** mọi **thời điểm** (giờ vào học, giờ mở check-in, giờ check-in...) được lưu
dạng `Long` = số mili-giây tính từ 00:00 ngày 01/01/1970 giờ quốc tế. Backend gửi dạng chữ
`"2026-12-07T06:45:00+07:00"`, hàm `parseMoment` đổi sang số:

```kotlin
fun parseMoment(text: String): Long {
    return OffsetDateTime.parse(text).toInstant().toEpochMilli()
}
```

Lợi ích: so sánh "trước/sau" chỉ cần `<`, `>` giữa 2 số, không lo múi giờ
(vd `now < lesson.checkinOpenAt`). Khi cần hiện ra màn hình thì `formatTime(...)` đổi lại thành `"06:45"` giờ Việt Nam.

**Ngày học** (không có giờ) thì dùng `LocalDate` (`LocalDate.parse("2026-12-07")`), so sánh bằng `==`.

Các hàm `parse...` đều theo 1 khuôn: lấy từng trường bằng `json.getString`, `json.getInt`, `json.getDouble`...
rồi tạo đối tượng. Riêng trường có thể `null` phải kiểm tra trước, vì `getString` gặp `null` sẽ báo lỗi:

```kotlin
fun getStringOrNull(json: JSONObject, name: String): String? {
    if (json.isNull(name)) {
        return null
    }
    return json.getString(name)
}
```

Vector khuôn mặt (mảng JSON 128 số) được đổi sang `FloatArray` trong `parseStudent`.

---

## 6. `Utils.kt`: hàm dùng chung

File chia 5 nhóm, mỗi nhóm có tiêu đề in hoa trong code.

### 6.1. Đồng hồ theo giờ máy chủ: `object Clock`

Vấn đề: đồng hồ điện thoại sinh viên có thể sai vài phút (hoặc bị cố tình chỉnh). Nếu app dùng giờ điện thoại
để quyết định ô CHECK-IN "đang mở" thì sẽ lệch với backend. Cách giải (giống `frontend/src/clock.ts`):

```kotlin
object Clock {
    var offset: Long = 0                               // giờ máy chủ - giờ điện thoại

    fun syncWithServer(serverTime: Long) {             // gọi mỗi lần tải thời khóa biểu
        offset = serverTime - System.currentTimeMillis()
    }

    fun now(): Long {                                  // mọi chỗ trong app dùng hàm này
        return System.currentTimeMillis() + offset
    }
}
```

Ví dụ: máy chủ là 06:35:00, điện thoại là 06:32:00 → `offset` = +3 phút. Từ đó `Clock.now()` luôn trả giờ máy chủ.

> Lưu ý: backend **vẫn kiểm tra lại** khung giờ bằng giờ của chính nó. `Clock` chỉ để giao diện hiện đúng.

### 6.2. Định dạng ngày giờ, tiết học

`formatTime`, `formatDate`, `formatDateTime`, `formatDateWithWeekday` đổi thời điểm / ngày thành chữ.
`PERIOD_STARTS`, `PERIOD_ENDS`, `PERIOD_NUMBERS` là bảng giờ tiết học của trường (giống `frontend/src/utils.ts`),
dùng trong `periodText("06:45", "10:05")` → `"Tiết 1 - 4 (06:45 - 10:05)"`.

### 6.3. Trạng thái điểm danh

`statusText(status)` đổi mã trạng thái thành chữ; `showStatus(textView, status)` đổi cả chữ lẫn màu
(có mặt xanh lá, đi muộn chữ "late" đỏ nền vàng giống trang web, vắng không phép đỏ, có phép vàng...).

### 6.4. Các phần giao diện dùng chung

- **`setupSystemBars(activity)`**: từ Android 15, app bắt buộc vẽ tràn ra sau thanh trạng thái (giờ, pin) và
  thanh điều hướng. Mỗi layout có 2 `View` trống `status_bar_space` (trên cùng) và `nav_bar_space` (dưới cùng);
  hàm này đặt chiều cao 2 View đó bằng chiều cao thanh hệ thống, để nội dung không bị che. Mọi màn hình gọi hàm
  này ngay sau `setContentView`.
- **`setupTopBar(activity, title)`**: thanh tiêu đề đỏ có mũi tên quay lại (`view_top_bar.xml`).
- **`setupBottomBar(activity, current)`**: thanh điều hướng dưới đáy với 3 mục Trang chủ / Thời khóa biểu /
  Cá nhân; mục đang mở tô đỏ.
- **`addLessonCard(activity, container, lesson)`**: thêm 1 thẻ buổi học (`item_lesson.xml`), bấm vào mở `LessonActivity`.
  Dùng ở trang chủ và tab lịch tháng: viết 1 lần, dùng 2 nơi.
- **`showDayCell(...)`**: điền 1 ô ngày (`item_day.xml`): số ngày, nền tròn đen nếu đang chọn, chấm đỏ nếu có lịch.
- **`addInfoRow(...)`**: thêm 1 dòng "nhãn / giá trị" (bài 6 mục 3.5).

### 6.5. Báo lỗi, tải ảnh

```kotlin
fun showError(activity: Activity, error: Exception) {
    if (error is ApiException && error.code == 401 && Api.isLoggedIn()) {
        // Token hết hạn (sau 8 tiếng): đăng xuất, về màn hình đăng nhập
        ...
        return
    }
    Toast.makeText(activity, message, Toast.LENGTH_LONG).show()   // còn lại: hiện 1 dòng thông báo nhỏ
}
```

`error is ApiException`: kiểm tra `error` có phải loại `ApiException` không; nếu đúng, Kotlin cho dùng luôn
`error.code` trong cùng điều kiện (gọi là *smart cast*).

`loadImage(activity, path, imageView)`: tải ảnh trong `thread`, xong thì `runOnUiThread` để gắn vào `ImageView`.

---

## 7. `AttendanceTiles.kt`: 2 ô CHECK-IN / CHECK-OUT

Đây là phần thể hiện yêu cầu "ô nhấp nháy" của đề bài. 3 trạng thái:

| Hằng số | Khi nào | Giao diện |
|---|---|---|
| `TILE_WAITING` | chưa đến giờ mở, hoặc **đã hết giờ** (trở về như ban đầu) | chữ đen, cả ô mờ (`alpha = 0.4`) |
| `TILE_OPEN` | đang trong khung giờ và chưa làm | nền đỏ, chữ trắng, **nhấp nháy**, không có tiếng |
| `TILE_DONE` | đã làm xong và còn trong khung giờ | nền vàng, chữ xanh lá |

Logic nằm trong `getTileState(lesson, mode, now)`. Đọc phần check-out:

```kotlin
if (now < lesson.checkoutOpenAt || now > lesson.checkoutCloseAt) {
    return TILE_WAITING          // ngoài khung giờ: luôn về trạng thái ban đầu
}
if (lesson.checkOutTime != null) {
    return TILE_DONE             // đã check-out
}
if (lesson.checkInTime == null) {
    return TILE_WAITING          // chưa check-in thì không check-out được
}
return TILE_OPEN
```

Thứ tự các `if` rất quan trọng: kiểm tra khung giờ **trước**, nên hết giờ thì ô đã xong cũng trở về
`TILE_WAITING` đúng như yêu cầu.

Hiệu ứng nhấp nháy dùng `AlphaAnimation` (đổi độ trong suốt):

```kotlin
if (tile.animation == null) {                  // chỉ bắt đầu khi ô CHƯA nhấp nháy
    val blink = AlphaAnimation(1f, 0.25f)      // từ rõ hẳn (1) xuống mờ (0.25)
    blink.duration = 500                       // mỗi lượt nửa giây
    blink.repeatMode = Animation.REVERSE       // rồi ngược lại
    blink.repeatCount = Animation.INFINITE     // lặp mãi
    tile.startAnimation(blink)
}
```

Vì `updateTiles` được gọi **mỗi giây**, nếu không có `if (tile.animation == null)` thì cứ mỗi giây hiệu ứng
lại bắt đầu lại từ đầu, nhìn bị giật. Ở trạng thái khác thì `tile.clearAnimation()` để dừng nhấp nháy.

`onTileClick`: ô đang mở thì mở `AttendanceActivity` (gửi kèm `mode`, `class_code`, `lesson_date`); còn lại
thì hiện lý do (vd "Mở lúc 06:35").

**Trạng thái của buổi học** (cuối file, dùng ở trang chủ). Một buổi học (vd 06:45 - 10:05) đi qua các mốc:

```
   06:35          06:55               10:00            10:10
     |  check-in    |                   |  check-out     |
 ----+--------------+-------------------+----------------+---->
  Chưa đến     Xin check-in /       Lớp đang         Xin check-out /
  giờ học      Đã check-in          diễn ra          Đã check-out
```

`getLessonPhase(lesson, now)` chỉ là 1 chuỗi `if` so `now` với 4 mốc đó (theo thứ tự thời gian), cộng thêm
`checkInTime` / `checkOutTime` để biết "Xin..." hay "Đã...". Đã xin nghỉ thì luôn là "Đã xin nghỉ".
`showLessonPhase` tô màu: đỏ = cần làm ngay, xanh lá = đã xong, xanh dương = đang học, xám = chưa đến giờ.

`getCountdownText` đếm ngược tới **mốc tiếp theo mà sinh viên cần để ý** (mở check-in, đóng check-in, mở check-out,
đóng check-out); `formatDuration` đổi số mili-giây thành `01:05:09` bằng phép chia lấy nguyên `/` và chia lấy dư `%`:
1 giờ = 3600 giây, 1 phút = 60 giây.

---

## 8. `Notifications.kt`: thông báo khi mở check-in / check-out

Yêu cầu: đến giờ mở check-in thì có thông báo. Cách đơn giản nhất, **không cần máy chủ gửi thông báo đẩy**:

```mermaid
sequenceDiagram
    participant M as MainActivity
    participant N as scheduleLessonAlarms
    participant AM as AlarmManager (Android)
    participant R as AlarmReceiver
    M->>N: tải xong thời khóa biểu
    N->>AM: hẹn giờ đúng lúc mở check-in, check-out<br/>(các buổi trong 2 ngày tới)
    Note over AM: ... chờ đến giờ, kể cả khi app đã tắt ...
    AM->>R: onReceive(...)
    R->>R: hiện thông báo "Đã mở check-in"
```

Những điểm cần hiểu:

- **Kênh thông báo** (`createNotificationChannel`): Android 8 trở lên bắt buộc. Kênh "Điểm danh" có mức
  `IMPORTANCE_HIGH` (hiện nổi trên màn hình) và `setSound(null, null)` (không phát tiếng, vì đang ở trên lớp).
- **`PendingIntent`**: "việc để dành", đưa cho Android giữ hộ để đến giờ thì Android làm thay app.
  Mã `key.hashCode()` phân biệt các lần hẹn: hẹn lại cùng 1 buổi thì ghi đè, không bị trùng thông báo.
- **Đổi giờ**: `AlarmManager` dùng giờ của điện thoại, nên `phoneTime = time - Clock.offset`.
- **Hẹn giờ chính xác**: Android 12 trở lên có thể không cho hẹn chính xác; khi đó dùng `setAndAllowWhileIdle`
  (có thể trễ vài phút) thay cho `setExactAndAllowWhileIdle`.
- **`AlarmReceiver`** phải khai báo `<receiver>` trong Manifest. Android 13 trở lên phải có quyền
  `POST_NOTIFICATIONS` (trang chủ xin quyền này khi mở lần đầu).

Hạn chế: tắt nguồn điện thoại thì các lần hẹn bị xóa; mở app lại thì được hẹn lại.

---

## 9. `LoginActivity.kt`

Màn hình đầu tiên (Manifest có `LAUNCHER`). Đọc theo thứ tự:

1. `if (Api.isLoggedIn()) { openHome(); return }`: đã có token thì vào thẳng trang chủ.
2. `setContentView(R.layout.activity_login)` rồi `findViewById` lấy các ô.
3. Bấm "Đăng nhập": kiểm tra ô trống → khóa nút, hiện vòng xoay → `thread { Api.login(...) }`
   → thành công thì `openHome()`; lỗi thì mở khóa nút và `showError`.
4. `openHome()` mở trang chủ rồi `finish()`: đóng màn hình đăng nhập, để bấm "quay lại" ở trang chủ là thoát app
   chứ không quay về màn hình đăng nhập.

Đây là khuôn mẫu "bấm nút → gọi API → hiện kết quả" mà mọi màn hình khác đều lặp lại.

---

## 10. `MainActivity.kt`: trang chủ

Trang chủ **không** hiện cả lịch tuần, mà chỉ hiện những gì sinh viên cần ngay: đồng hồ và **1 buổi học sắp tới**.

```mermaid
flowchart TD
    A[onCreate] --> A1[xin quyền thông báo<br/>gắn sự kiện bấm cho 2 ô, tên buổi học, các lối tắt]
    B[onResume] --> B1[loadData: thread gọi getMe + getTimetable]
    B --> B2[startTicking: mỗi giây gọi showClockAndLesson]
    B1 --> C[showStudent: tên, ngành, MSSV, ảnh]
    B1 --> D[lưu allLessons, scheduleLessonAlarms]
    B2 --> E1[đồng hồ HH:mm:ss + ngày]
    B2 --> E2[chooseNextLesson]
    B2 --> E3[Hôm nay / Ngày mai, trạng thái, đếm ngược]
    B2 --> E4[updateTiles]
    F[onPause] --> F1[dừng cập nhật mỗi giây]
```

**Đồng hồ** lấy giờ từ `Clock.now()` (giờ máy chủ, xem `Utils.kt`), nên giờ hiện trên app khớp với giờ backend
dùng để kiểm tra check-in, kể cả khi đồng hồ điện thoại bị chỉnh sai.

**Chọn buổi học sắp tới** (`chooseNextLesson`): backend đã xếp các buổi trong kỳ theo giờ, nên chỉ cần lấy buổi
**đầu tiên chưa hết giờ check-out**:

```kotlin
for (lesson in allLessons) {
    if (now <= lesson.checkoutCloseAt) {
        return lesson
    }
}
return null   // không còn buổi nào trong kỳ
```

Check-out mở đến **5 phút sau giờ tan học**, nên buổi học còn ở trang chủ thêm 5 phút đó (để kịp check-out),
rồi tự chuyển sang buổi tiếp theo (kể cả buổi của ngày mai hay tuần sau). Vì hàm được gọi **mỗi giây** nên
việc chuyển xảy ra đúng lúc, không cần tải lại.

`dayName` hiện "Hôm nay", "Ngày mai" hoặc "Thứ 4, 10/12/2026". Biến `isLoaded` để lúc chưa tải xong thì hiện
"Đang tải..." chứ không hiện nhầm "Không còn buổi học nào".

---

## 11. `TimetableActivity.kt`: lịch tháng và danh sách lớp

**2 tab trong 1 màn hình**: layout có 2 khối `panel_calendar` và `panel_classes`; `showTab(tab)` hiện khối này,
ẩn khối kia, tô đỏ chữ và gạch chân của tab được chọn. Trang chủ có thể mở thẳng tab 2 bằng extra `tab = "classes"`.

**Lịch tháng** (`showCalendar`): luôn vẽ lưới 6 hàng × 7 cột, ô đầu tiên là thứ Hai của tuần chứa ngày 1:

```kotlin
val firstDay = shownMonth.atDay(1)                                       // vd 01/12/2026 (thứ Ba)
var day = firstDay.minusDays((firstDay.dayOfWeek.value - 1).toLong())    // lùi về thứ Hai 30/11/2026
for (row in 0 until 6) {
    ...
    for (column in 0 until 7) {
        ...
        val clickedDay = day          // chép ra biến riêng (xem giải thích bên dưới)
        cell.setOnClickListener {
            selectedDate = clickedDay
            showCalendar()            // vẽ lại cả lịch với ngày mới được chọn
        }
        day = day.plusDays(1)
    }
}
```

Vì sao phải có `val clickedDay = day`? Lambda trong `setOnClickListener` chạy **sau này** (khi bấm). Nếu dùng
thẳng `day` (là `var`, còn tăng tiếp trong vòng lặp) thì lúc bấm, nó đã mang giá trị cuối cùng của vòng lặp.
`clickedDay` là `val` riêng của từng ô, giữ đúng ngày của ô đó.

Ngày có lịch học có chấm đỏ: gom mọi ngày học vào 1 `HashSet` trước, rồi mỗi ô chỉ cần `lessonDates.contains(day)`.

**Danh sách lớp** (`showClasses`) và **ô chọn kỳ** (`setupTermSpinner`): `Spinner` cần 1 `ArrayAdapter` để biến
danh sách chữ thành các dòng. Chọn kỳ khác thì `loadTimetable(termCode)` tải lại. Mẹo nhỏ:
`spinner.setSelection(selectedIndex, false)` đặt **trước** khi gắn `onItemSelectedListener`, và trong listener có
`if (termCode != timetable?.term?.code)` để không tải lại khi kỳ không đổi.

`object : AdapterView.OnItemSelectedListener { ... }` là cách Kotlin tạo **ngay tại chỗ** 1 đối tượng cài đặt
interface có 2 hàm (khác `setOnClickListener` chỉ cần 1 lambda vì interface chỉ có 1 hàm).

---

## 12. `ClassDetailActivity.kt`: chi tiết lớp

Không có API riêng cho "chi tiết lớp": màn hình gọi lại `getTimetable(termCode)` rồi **tự lọc** lớp cần xem
và các buổi của lớp đó. Cách này tái sử dụng API sẵn có, đổi lại tải nhiều dữ liệu hơn cần thiết một chút
(chấp nhận được vì 1 kỳ chỉ vài trăm buổi).

Đếm số buổi theo trạng thái bằng 4 biến đếm; "N buổi vắng" = vắng không phép + vắng có phép, giống ảnh mẫu.

Mẹo vẽ lại: các khối `detail_box`, `schedule_box`, `lesson_rows` có sẵn **dòng tiêu đề ở vị trí 0** trong XML.
`removeViews(1, childCount - 1)` xóa mọi dòng từ vị trí 1 trở đi, giữ lại tiêu đề, rồi thêm dòng mới.
Màn hình tải lại ở `onResume`, nên xin nghỉ 1 buổi xong quay lại là thấy ngay.

---

## 13. `LessonActivity.kt`: 1 buổi học

Gồm: thông tin buổi học, kết quả điểm danh (trạng thái, giờ check-in/out, lý do và ảnh minh chứng nếu xin nghỉ),
2 ô CHECK-IN / CHECK-OUT (dùng lại `view_tiles.xml` và `updateTiles` giống trang chủ), các nút xin nghỉ.

Sinh viên có thể vào thẳng đây để điểm danh, không cần chờ ở trang chủ.

Nút "Xin nghỉ có phép" chỉ hiện khi:

```kotlin
if (lesson.status == null && Clock.now() < lesson.startAt)
```

nghĩa là **chưa có kết quả điểm danh** và **chưa đến giờ vào học**, khớp đúng điều kiện backend kiểm tra
trong API `/leave`. (Ẩn nút chỉ để dễ nhìn; backend vẫn chặn nếu ai đó cố gọi API.)

Đã xin nghỉ (`status == "EXCUSED"`) và chưa đến giờ vào học thì hiện 2 nút thay thế:

- **Sửa đơn**: mở lại `LeaveActivity` với `edit = true`, gửi kèm lý do cũ và đường dẫn ảnh cũ để điền sẵn.
- **Hủy xin nghỉ**: hỏi lại bằng `AlertDialog` (bấm nhầm thì mất đơn), đồng ý thì `Api.cancelLeave(...)`. Backend
  **xóa** bản ghi điểm danh, nên buổi học trở lại "Chưa điểm danh" và sinh viên đi học thì check-in bình thường.

Nếu giảng viên đã sửa bản ghi trên web (`updated_by_user_id` khác rỗng) thì backend từ chối sửa / hủy và app hiện
câu báo lỗi đó. App không tự kiểm tra điều này vì không có dữ liệu, cứ để backend quyết định.

---

## 14. `LeaveActivity.kt`: xin nghỉ có phép

1. **Chọn ảnh**: `registerForActivityResult(ActivityResultContracts.PickVisualMedia())` mở trình chọn ảnh có sẵn
   của Android, **không cần xin quyền đọc bộ nhớ**. Chọn xong nhận về `uri` ("địa chỉ" của ảnh).
2. **Xử lý ảnh** (`onImagePicked`, chạy trong `thread` vì ảnh lớn đọc và nén mất 1-2 giây):
   đọc ảnh → thu nhỏ để cạnh dài nhất ≤ 1280 điểm ảnh → nén JPG 80% → đổi thành chuỗi **base64**.
3. **Gửi**: `Api.requestLeave(classCode, lessonDate, reason, evidenceBase64)`.

**Dùng chung cho sửa đơn**: nếu Intent có `edit = true` thì đổi tiêu đề thành "Sửa đơn xin nghỉ", điền sẵn lý do,
hiện ảnh cũ, nút thành "Lưu thay đổi" và gửi bằng `Api.updateLeave(...)` (`PUT`). Không chọn ảnh mới thì
`evidenceBase64` vẫn là `null`, app không gửi trường đó và backend giữ nguyên ảnh cũ. Một màn hình làm 2 việc
giúp không phải chép lại toàn bộ code chọn ảnh, nén ảnh.

**Base64 là gì?** Cách viết 1 dãy byte bất kỳ (ở đây là file ảnh) thành chuỗi chỉ gồm chữ cái, chữ số và `+ / =`.
Nhờ vậy ảnh nằm gọn trong 1 trường JSON: `{"reason": "Ốm", "evidence_base64": "/9j/4AAQSkZJRg..."}`.
Backend giải mã ngược lại bằng `base64.b64decode` rồi ghi ra file `image/evidence/...jpg`.
Nhược điểm: chuỗi base64 dài hơn file gốc khoảng 33%. Cách "chuyên nghiệp" hơn là gửi dạng `multipart/form-data`,
nhưng code sẽ dài và khó hiểu hơn nhiều.

---

## 15. `ProfileActivity.kt`

Gọi `getMe()` rồi thêm từng dòng bằng `addInfoRow`. Dòng cuối "Dữ liệu khuôn mặt gốc: Đã có / Chưa có" giúp sinh
viên biết vì sao không điểm danh được nếu chưa có vector. Nút "Đăng xuất": `Api.logout()` (xóa token) rồi mở màn
hình đăng nhập với cờ `NEW_TASK | CLEAR_TASK`.

---

## 16. `AttendanceActivity.kt`: các bước điểm danh (file quan trọng nhất)

### 16.1. Ý tưởng: 1 màn hình, nhiều "khối bước"

Layout `activity_attendance.xml` có 6 khối, mỗi lúc chỉ hiện 1 khối:

| Khối | Bước |
|---|---|
| `panel_loading` | đang tải / đang gửi |
| `panel_qr` | (chỉ check-out) 1 nút quét mã QR |
| `panel_code` | nhập MSSV |
| `panel_face` | chụp và xác thực khuôn mặt |
| `panel_location` | kiểm tra vị trí GPS |
| `panel_done` | xong |

```kotlin
private fun showStep(panelId: Int, title: String) {
    val panels = arrayOf(R.id.panel_loading, R.id.panel_qr, R.id.panel_code,
        R.id.panel_face, R.id.panel_location, R.id.panel_done)
    for (id in panels) {
        findViewById<View>(id).visibility = View.GONE      // ẩn hết
    }
    findViewById<View>(panelId).visibility = View.VISIBLE  // hiện đúng 1 khối
    findViewById<TextView>(R.id.step_title).text = title   // "Bước 2/3: Xác thực khuôn mặt"
    findViewById<View>(R.id.error_text).visibility = View.GONE
}
```

Cách này đơn giản hơn nhiều so với làm mỗi bước 1 màn hình riêng (phải gửi qua lại dữ liệu giữa các màn hình).

### 16.2. Dữ liệu của màn hình

```kotlin
private var mode = MODE_CHECK_IN     // check-in hay check-out (màn hình trước gửi sang)
private var student: Student? = null // hồ sơ, có vector khuôn mặt gốc
private var lesson: Lesson? = null   // buổi học, có tọa độ và bán kính phòng học
private var ticket = ""              // vé check-out (sau bước QR)
private var enteredCode = ""         // MSSV đã nhập (sau bước 1)
private var faceScore = 0f           // độ giống khuôn mặt (sau bước 2)
private var latitude = 0.0           // vị trí (sau bước 3)
private var longitude = 0.0
```

Mỗi bước làm xong thì **nhớ kết quả** vào các biến này. Bước cuối gửi tất cả lên máy chủ trong 1 request.

> **Vì sao khuôn mặt trước, vị trí sau?**
> Xác thực đúng người trước, rồi mới lấy vị trí ngay trước khi bấm "Hoàn tất điểm danh" để tọa độ gửi lên là mới
> nhất. Khi khuôn mặt khớp, app giữ kết quả lại và hiện nút "Tiếp tục" để bạn kịp xem độ giống; bấm "Tiếp tục"
> sẽ tắt camera (`unbindAll()`) rồi sang bước GPS.

### 16.3. Toàn bộ luồng

```mermaid
flowchart TD
    S[onCreate: loadData<br/>getMe + getLesson] --> V{Có vector<br/>khuôn mặt gốc?}
    V -- không --> X[Báo lỗi, dừng]
    V -- có --> MODE{mode?}
    MODE -- check-out --> Q[Bước QR: scanQr<br/>mở màn hình quét ZXing]
    Q --> QV[verifyQr: gửi mã lên máy chủ<br/>nhận vé check-out]
    QV -- lỗi: sai mã / hết 20 giây --> Q
    QV -- được vé --> C
    MODE -- check-in --> C[Bước 1: nhập MSSV<br/>checkStudentCode]
    C -- sai --> C
    C -- đúng --> F[Bước 2: showFaceStep<br/>xin quyền camera -> startCamera]
    F --> F2[captureFace: chụp -> findFace -> cropFace<br/>-> getFaceVector -> compare]
    F2 -- dưới ngưỡng --> F3[Hiện '✗ KHÔNG khớp' + điểm<br/>bấm 'Chụp lại' để thử lại]
    F3 --> F
    F2 -- đạt ngưỡng --> F4[Hiện '✓ khớp' + điểm + nút 'Tiếp tục'<br/>bấm 'Tiếp tục' -> goToLocationStep tắt camera]
    F4 --> G[Bước 3: showLocationStep<br/>xin quyền -> checkGpsIsOn -> getLocation -> checkLocation]
    G -- vị trí giả / quá xa / tắt GPS --> G
    G -- trong bán kính --> R[Bấm 'Hoàn tất điểm danh'<br/>sendResult: Api.checkIn / Api.checkOut]
    R -- máy chủ báo lỗi --> G
    R -- thành công --> D[showDone: 'Check-in thành công lúc 06:41']
```

### 16.4. Bước QR (chỉ check-out)

```kotlin
private val qrScanner = registerForActivityResult(ScanContract()) { result ->
    if (result.contents == null) {
        showStepError("Chưa quét được mã QR, hãy thử lại")
    } else {
        verifyQr(result.contents) // quét xong tự kiểm tra luôn
    }
}

private fun scanQr() {
    val options = ScanOptions()
    options.setDesiredBarcodeFormats(ScanOptions.QR_CODE) // chỉ đọc mã QR
    options.setPrompt("Đưa mã QR vào giữa khung để check-out")
    options.setBeepEnabled(false)
    options.setOrientationLocked(true)
    qrScanner.launch(options)
}
```

Màn hình quét là `CaptureActivity` của thư viện **ZXing** (`zxing-android-embedded`), tự xin quyền camera và
hiện dòng hướng dẫn app tự đặt bằng `setPrompt(...)` (không có chữ của Google). Trong `AndroidManifest.xml`
khai báo thêm `<activity ... CaptureActivity>` để khóa màn hình dọc cho đồng bộ với phần còn lại của app.
Quét xong có kết quả là gọi thẳng `verifyQr(code)` mà không cần ô nhập tay hay nút xác nhận thứ 2.

`verifyQr()` gửi mã lên máy chủ. Máy chủ kiểm tra mã đúng và **còn trong 20 giây**, rồi trả về 1 "vé check-out"
có hạn đến hết khung giờ check-out. App giữ vé trong biến `ticket` và gửi kèm ở bước cuối. Nhờ vé này, sinh viên
quét QR trong 20 giây là đủ, các bước sau (khuôn mặt, GPS) có thể mất thêm 1-2 phút vẫn không sao.
Chi tiết vé ở bài 9 mục 4.

### 16.5. Bước 1: MSSV

So chuỗi đã nhập với `student.studentCode`. App kiểm tra trước để báo lỗi ngay; backend **kiểm tra lại** (hàm
`check_student_code`).

### 16.6. Bước 2: camera và khuôn mặt

**Mở camera** bằng CameraX:

```kotlin
val future = ProcessCameraProvider.getInstance(this)   // xin "bộ quản lý camera", có kết quả sau
future.addListener({
    val provider = future.get()
    val preview = Preview.Builder().build()             // 1 "luồng hình" xem trước
    preview.setSurfaceProvider(previewView.surfaceProvider)   // đưa luồng hình lên khung PreviewView
    provider.unbindAll()
    provider.bindToLifecycle(this, CameraSelector.DEFAULT_FRONT_CAMERA, preview)
    cameraProvider = provider
}, ContextCompat.getMainExecutor(this))                  // chạy listener trên luồng giao diện
```

`bindToLifecycle(this, ...)`: gắn camera với vòng đời màn hình; màn hình tạm ẩn thì camera tự tắt, hiện lại thì
tự bật. Không phải tự viết code bật/tắt.

**Chụp**: cách đơn giản nhất là lấy luôn hình đang hiện trên khung: `previewView.bitmap`. Muốn vậy phải đặt
`previewView.implementationMode = PreviewView.ImplementationMode.COMPATIBLE` (vẽ bằng `TextureView`, đọc lại
được hình). Không cần dùng thêm `ImageCapture` hay `ImageAnalysis`.

**Nhận diện** (`captureFace`): gọi lần lượt 4 bước của `FaceRecognizer`, chi tiết ở bài 8:

```kotlin
recognizer.findFace(photo) { face, error ->                 // 1. tìm mặt, 2 mắt (bất đồng bộ)
    ...
    val faceImage = recognizer.cropFace(photo, face)        // 2. cắt 112 x 112
    ...
    val vector = recognizer.getFaceVector(faceImage)        // 3. ảnh -> 128 số
    val score = recognizer.compare(vector, currentStudent.faceVector!!)   // 4. so với vector gốc
    if (score < currentStudent.faceThreshold) {
        // KHÔNG KHỚP: hiện '✗ Khuôn mặt KHÔNG khớp' (màu đỏ) + điểm, đổi nút thành 'Chụp lại'
        ...
    } else {
        // KHỚP: hiện '✓ Khuôn mặt khớp' (màu xanh), giữ kết quả trên màn hình, hiện nút 'Tiếp tục'
        faceScore = score
        ...
        findViewById<View>(R.id.face_next_button).visibility = View.VISIBLE
    }
}
```

Khi bấm "Tiếp tục", hàm `goToLocationStep()` tắt camera (`cameraProvider?.unbindAll()`) rồi gọi `showLocationStep()`.

Ảnh 112 × 112 đã cắt được hiện lên `face_image` kèm kết quả khớp hay không và "Độ giống: 0.72 (cần từ 0.45)" để
sinh viên (và hội đồng khi demo) kịp nhìn rõ app đang so cái gì trước khi sang bước 3.

**Khung oval vàng hướng dẫn:** trong `activity_attendance.xml`, `PreviewView` được bọc trong `FrameLayout` cùng
1 `View` dùng nền `drawable/bg_face_frame.xml` (viền oval vàng) và `TextView` hướng dẫn đặt đè lên trên. Vì
chỉ là `View` anh em vẽ đè lên chứ không thuộc `PreviewView`, khi chụp bằng `previewView.bitmap` thì khung
vàng và chữ hướng dẫn không dính vào ảnh đưa vào mô hình AI.

### 16.7. Bước 3: vị trí

```kotlin
val client = LocationServices.getFusedLocationProviderClient(this)
client.getCurrentLocation(Priority.PRIORITY_HIGH_ACCURACY, null)   // lấy vị trí MỚI, độ chính xác cao
    .addOnSuccessListener { location ->
        if (location == null) { /* GPS đang tắt */ } else { checkLocation(location) }
    }
```

`checkLocation` làm 2 việc:

1. **Chặn vị trí giả**: app "Fake GPS" tạo vị trí qua cơ chế "mock location" của Android; vị trí đó có cờ
   `isMock` (Android 12+) / `isFromMockProvider` (Android cũ). Có cờ thì từ chối.
2. **Tính khoảng cách** tới phòng học bằng hàm có sẵn `Location.distanceBetween(...)` (kết quả ghi vào mảng
   `result`, đơn vị mét), so với `roomRadiusM`. Trong bán kính thì hiện nút "Hoàn tất điểm danh".

Backend tính lại khoảng cách bằng công thức Haversine (`distance_in_meters` trong `lesson_utils.py`).

`@SuppressLint("MissingPermission")` đặt trên `getLocation()`: báo cho công cụ kiểm tra code biết "tôi đã xin
quyền trước khi gọi hàm này rồi", để nó không cảnh báo.

**Bắt buộc bật nút "Vị trí" của điện thoại.** Có **quyền** vị trí chưa đủ: người dùng vẫn có thể đang tắt nút
"Vị trí" trên thanh cài đặt nhanh, khi đó không lấy được tọa độ. Vì vậy trước khi lấy vị trí, app gọi
`checkGpsIsOn()`:

```
có quyền vị trí
   └─> checkGpsIsOn(): hỏi Google "vị trí đang bật chưa?" (checkLocationSettings)
         ├─ đang bật ───────────────> getLocation()
         └─ đang tắt ──> hộp thoại "Bật vị trí" của Google (askToTurnOnGps)
                           ├─ bấm OK ─────> getLocation()
                           └─ từ chối ────> showGpsRequiredDialog(): popup chỉ có nút "Bật vị trí"
                                              └─ bấm ──> checkGpsIsOn() lại từ đầu (lặp đến khi bật)
```

- `error is ResolvableApiException`: Google báo "vị trí đang tắt, nhưng tôi có sẵn hộp thoại để bật". Hộp thoại đó
  là 1 `IntentSender`, mở bằng `ActivityResultContracts.StartIntentSenderForResult()`; bấm OK thì nhận
  `Activity.RESULT_OK`. Đây là hộp thoại các app gọi xe hay dùng: bấm 1 nút là bật, không phải vào Cài đặt.
- `setAlwaysShow(true)`: luôn hiện hộp thoại, không có lựa chọn "Không bao giờ hỏi lại".
- `setCancelable(false)` ở popup của app: bấm ra ngoài hay nút quay lại đều không tắt được, chỉ còn nút "Bật vị trí".
- Máy không hiện được hộp thoại của Google (hiếm): mở thẳng trang Cài đặt vị trí
  (`Settings.ACTION_LOCATION_SOURCE_SETTINGS`), quay lại app thì kiểm tra lại.

Lấy được vị trí xong thì bấm "Hoàn tất điểm danh" để gọi `sendResult()`.

### 16.8. Bước cuối

`sendResult()` gửi `checkIn` hoặc `checkOut` (kèm `faceScore`, tọa độ và `ticket` nếu check-out) trong `thread`. Nếu lỗi thì bật lại nút "Hoàn tất điểm danh" và báo lỗi để thử lại. Thành công → `showDone`:
"Check-in thành công lúc 06:41", thêm dòng "Bạn bị tính là đi muộn" nếu `status == "LATE"`. Nút "Về trang chủ"
dùng cờ `CLEAR_TOP | SINGLE_TOP` để đóng màn hình buổi học (nếu có) và quay về trang chủ đang mở sẵn; trang chủ
chạy `onResume` → tải lại → ô CHECK-IN chuyển sang nền vàng chữ xanh.

`onDestroy` gọi `faceRecognizer?.close()` để giải phóng bộ nhớ của mô hình AI.

---

## 17. Giao diện: những điều đáng chú ý trong `res/`

- **`values/colors.xml`**: bảng màu có tên (`red = #C8102E` là màu đỏ Bách khoa). Đổi màu ở đây thì cả app đổi theo.
- **`values/themes.xml`**: giao diện chung kế thừa `Theme.Material3.Light.NoActionBar` (không có thanh tiêu đề
  mặc định, vì project tự vẽ thanh đỏ `view_top_bar.xml`).
- **`drawable/bg_*.xml`**: hình nền dạng `<shape>` (màu nền, bo góc, viền). Ví dụ `bg_tile_open.xml`:
  ```xml
  <shape>
      <solid android:color="@color/red" />      <!-- nền đỏ -->
      <corners android:radius="16dp" />         <!-- bo góc -->
  </shape>
  ```
- **`drawable/ic_*.xml`**: biểu tượng dạng vector (`<vector><path android:pathData="..."/></vector>`), phóng to
  không bị vỡ. Tô màu bằng `app:tint` trong layout hoặc `compoundDrawableTintList` trong code.
- **Các file `view_*.xml`** (thanh trên, thanh dưới, 2 ô) được chèn vào nhiều màn hình bằng `<include>`.
- **Các file `item_*.xml`** là "khuôn" cho 1 phần tử lặp lại (1 thẻ buổi học, 1 ô ngày...), được `inflate` trong code.

---

## 18. Lỗi thường gặp

| Hiện tượng | Nguyên nhân thường gặp |
|---|---|
| "Không kết nối được máy chủ http://127.0.0.1:8000" | backend chưa chạy; hoặc quên chạy `adb reverse tcp:8000 tcp:8000` sau khi cắm lại cáp / bật lại máy ảo (bài 9 mục 7.3) |
| App crash khi mở 1 màn hình mới | quên khai báo `<activity>` trong Manifest; hoặc `getStringExtra(...)!!` mà màn hình trước quên `putExtra` |
| `NetworkOnMainThreadException` | gọi `Api....` ngoài `thread { }` |
| `CalledFromWrongThreadException` | sửa giao diện trong `thread { }` mà quên `runOnUiThread` |
| Ô CHECK-IN không bao giờ đỏ | chưa đến giờ (xem dòng "Mở lúc ..."); dùng `python -m app.demo_lesson` để tạo buổi học thử (bài 9) |
| Màn hình quét QR đen | chưa cho phép quyền camera, hoặc máy ảo chưa đặt Back camera |
| "Chưa có dữ liệu khuôn mặt gốc" | chưa chạy `python -m app.build_face_vectors` (bài 8 mục 6) |
| Xem lỗi chi tiết khi app crash | tab **Logcat** ở dưới cùng Android Studio, tìm dòng màu đỏ `FATAL EXCEPTION` |

---

## Câu hỏi tự kiểm tra

1. Vẽ lại bản đồ màn hình ở mục 1 mà không nhìn tài liệu.
2. Vì sao mọi thời điểm trong `Models.kt` lưu dạng `Long`? Ngày học thì sao?
3. Đồng hồ điện thoại chạy nhanh 5 phút. Ô CHECK-IN trên app có mở sớm 5 phút không? Vì sao?
4. Trong `getTileState`, nếu đảo thứ tự: kiểm tra `checkOutTime != null` **trước** khi kiểm tra khung giờ, thì
   ô CHECK-OUT sẽ trông thế nào lúc 1 tiếng sau giờ tan học?
5. Vì sao `TimetableActivity.showCalendar` phải có `val clickedDay = day`?
6. Sinh viên quét QR lúc giây thứ 15 (QR còn 5 giây), rồi mất 2 phút để làm bước khuôn mặt và GPS. Check-out có
   thành công không? Nhờ đâu?
7. Tìm 3 chỗ trong project mà app kiểm tra 1 điều kiện, và backend kiểm tra lại đúng điều kiện đó. Vì sao phải kiểm tra 2 lần?

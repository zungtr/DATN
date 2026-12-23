# Bài 6. Kiến thức nền: Kotlin và Android cho người mới bắt đầu

Mục tiêu của bài: học **đúng và đủ** những kiến thức Kotlin + Android mà app HUSTAttend dùng, không hơn.
Học xong bài này, bạn mở bất kỳ file nào trong `android/` cũng đọc được từng dòng (dù chưa hiểu hết
"vì sao", phần đó để bài 7, 8, 9).

Bạn cần biết trước: lập trình cơ bản (biến, hàm, if/else, vòng lặp), và đã đọc bài 1 đến bài 3
(biết backend, API, JSON, token là gì).

> **Cách học bài này:** mở Android Studio song song. Mỗi mục có chỉ ra 1 chỗ trong code thật của project,
> hãy mở đúng chỗ đó ra đọc. Đọc ví dụ thật bao giờ cũng dễ nhớ hơn đọc lý thuyết.

---

## 1. Cài đặt và mở project

1. Cài **Android Studio** (bản mới nhất), lần đầu mở nó sẽ tự tải Android SDK.
2. Chọn **Open** → chọn thư mục `hustattend/android` (không phải thư mục gốc `hustattend`).
3. Chờ dòng chữ "Gradle sync" ở dưới cùng chạy xong (lần đầu mất vài phút vì phải tải thư viện).
   Nếu Android Studio hỏi có muốn tải thêm SDK nào không thì cứ đồng ý.
4. Tạo máy ảo: **Device Manager** → **Create Virtual Device** → chọn 1 máy (vd Medium Phone) →
   chọn bản Android có chữ **Google Play** (nên chọn bản này vì app dùng dịch vụ vị trí của Google).
5. Bấm nút ▶ (Run 'app') ở thanh công cụ. App được build, cài vào máy ảo và tự mở.

Muốn chạy được hết chức năng (đăng nhập, điểm danh) thì backend cũng phải chạy, xem bài 9 mục 7.

---

## 2. Kotlin trong 30 phút (chỉ những gì project dùng)

Kotlin là ngôn ngữ chính thức để viết app Android. Cú pháp gọn, gần với Python và TypeScript mà bạn đã gặp ở
backend và frontend. Bảng dưới đặt 3 ngôn ngữ cạnh nhau cho dễ so sánh.

### 2.1. Biến

| Kotlin | Python | TypeScript | Ý nghĩa |
|---|---|---|---|
| `val name = "An"` | `name = "An"` | `const name = "An"` | biến **không** gán lại được |
| `var count = 0` | `count = 0` | `let count = 0` | biến gán lại được |
| `var ticket: String = ""` | | `let ticket: string = ""` | ghi rõ kiểu sau dấu `:` |

Quy tắc trong project: dùng `val` khi có thể, chỉ dùng `var` khi biến **thật sự** phải đổi giá trị
(vd `var number = stepOfCheckIn` trong `AttendanceActivity.stepNumber`).

Các kiểu hay gặp: `String` (chuỗi), `Int` (số nguyên), `Long` (số nguyên lớn, dùng cho thời điểm tính bằng
mili-giây), `Float` / `Double` (số thực), `Boolean` (`true` / `false`).

```kotlin
val score = 0.7f            // chữ f ở cuối: kiểu Float
val time = 1000L            // chữ L ở cuối: kiểu Long
val text = "Tuần " + 4      // nối chuỗi với số: "Tuần 4"
val text2 = "Bước $number/$totalSteps: "   // chèn biến vào chuỗi bằng $ (giống f-string của Python)
```

### 2.2. Null: dấu `?`, `?.`, `?:`, `!!` (phần quan trọng nhất)

Trong Kotlin, 1 biến bình thường **không được** chứa `null`. Muốn cho phép `null` thì thêm dấu `?` sau kiểu:

```kotlin
var student: Student? = null   // có thể null (chưa tải xong)
val name: String = "An"        // không bao giờ null
```

Khi dùng biến có thể null, Kotlin bắt bạn xử lý trường hợp null. Có 4 cách, project dùng cả 4:

| Cách viết | Nghĩa | Ví dụ trong project |
|---|---|---|
| `if (x != null) { ... }` | kiểm tra rồi mới dùng | `if (token != null) { connection.setRequestProperty(...) }` trong `Api.kt` |
| `x?.abc()` | **nếu** x khác null thì gọi, null thì bỏ qua | `faceRecognizer?.close()` trong `AttendanceActivity.onDestroy` |
| `x ?: giá_trị_khác` | **nếu** x null thì dùng giá trị bên phải | `student.personalEmail ?: "Chưa có"` trong `ProfileActivity` |
| `x!!` | "tôi **chắc chắn** x không null", nếu sai thì app bị crash | `intent.getStringExtra("mode")!!` |

Lời khuyên: chỉ dùng `!!` khi bạn **thật sự chắc chắn** (vd màn hình trước luôn gửi `mode` sang).
Còn lại hãy dùng `if` cho dễ đọc.

### 2.3. Hàm

```kotlin
// fun tên(tham_số: Kiểu, ...): Kiểu_trả_về { ... }
fun formatDate(date: LocalDate): String {
    return date.format(DateTimeFormatter.ofPattern("dd/MM/yyyy"))
}

// Không trả về gì thì bỏ phần ": Kiểu_trả_về"
fun showStepError(message: String) {
    ...
}
```

Gọi hàm có thể ghi tên tham số cho dễ đọc (giống Python): `Student(studentCode = "...", fullName = "...")`
(xem `parseStudent` trong `Models.kt`).

Hàm có thể nằm **ngoài** mọi class (gọi là hàm cấp cao nhất, top-level function). Ví dụ toàn bộ `Utils.kt`
là các hàm như vậy, file nào trong project cũng gọi được ngay: `formatTime(...)`, `showError(...)`.

### 2.4. if, for, mảng và danh sách

```kotlin
if (distance > radius) {
    ...
} else if (...) {
    ...
} else {
    ...
}

for (i in 0 until 7) { }          // i = 0, 1, ..., 6   (giống range(0, 7) của Python)
for (i in 1..7) { }               // i = 1, 2, ..., 7   (có cả 7)
for (lesson in timetable.lessons) { }   // duyệt từng phần tử

val names = ArrayList<String>()   // danh sách thêm/bớt được, giống list của Python
names.add("Kỳ: 20261")
names.size                        // số phần tử
names[0]                          // phần tử đầu tiên

val days = arrayOf("", "Thứ 2", "Thứ 3")   // mảng cố định số phần tử
val result = FloatArray(1)        // mảng 1 số Float, ban đầu = 0
val dates = HashSet<LocalDate>()  // tập hợp, tra cứu "có chứa không" rất nhanh
val outputs = HashMap<Int, Any>() // từ điển, giống dict của Python
```

`if` trong Kotlin còn trả về giá trị, dùng thay toán tử `? :` của các ngôn ngữ khác:

```kotlin
// trong TimetableActivity.showTab
findViewById<View>(R.id.panel_calendar).visibility = if (isCalendar) View.VISIBLE else View.GONE
```

### 2.5. Class, object

```kotlin
// Class chỉ để chứa dữ liệu (Models.kt). Các tham số trong ngoặc tròn chính là các thuộc tính.
class Term(
    val code: String,
    val name: String,
    val totalWeeks: Int
)
val term = Term("20261", "Kỳ 1", 18)   // tạo đối tượng: KHÔNG có chữ new
term.code                              // "20261"
```

```kotlin
// Class có hàm và khối init (FaceRecognizer.kt)
class FaceRecognizer(context: Context) {
    private val faceSize = 112          // private: chỉ dùng được bên trong class
    init {
        // chạy 1 lần ngay khi tạo đối tượng: FaceRecognizer(this)
    }
    fun compare(a: FloatArray, b: FloatArray): Float { ... }
}
```

```kotlin
// object: class chỉ có ĐÚNG 1 đối tượng, gọi thẳng bằng tên, không cần tạo
object Api {
    fun getMe(): Student { ... }
}
Api.getMe()   // gọi từ bất kỳ đâu
```

Project dùng `object` cho những thứ cả app chỉ cần 1 cái: `Api` (gọi máy chủ), `Clock` (đồng hồ), `Config`.

**Kế thừa** viết bằng dấu `:` : `class LoginActivity : AppCompatActivity()` nghĩa là "màn hình đăng nhập là
1 loại AppCompatActivity". Hàm của lớp cha được viết lại phải có chữ `override`:
`override fun onCreate(...)`.

`const val` là hằng số cố định lúc biên dịch: `const val TILE_OPEN = 1` (trong `AttendanceTiles.kt`).

### 2.6. Lambda: "đoạn code gửi đi để chạy sau"

Đây là khái niệm bạn sẽ gặp **ở mọi màn hình**. Lambda là 1 đoạn code nằm trong `{ }`, được truyền cho
hàm khác để hàm đó chạy **lúc thích hợp**.

```kotlin
loginButton.setOnClickListener {
    // đoạn code này KHÔNG chạy ngay; nó chạy MỖI KHI người dùng bấm nút
}
```

Khi tham số cuối cùng của hàm là 1 lambda, Kotlin cho phép viết lambda ra **ngoài** ngoặc tròn, và bỏ luôn
ngoặc tròn nếu không còn tham số nào khác. Ba cách viết sau giống hệt nhau:

```kotlin
button.setOnClickListener({ doSomething() })
button.setOnClickListener() { doSomething() }
button.setOnClickListener { doSomething() }    // cách project dùng
```

Lambda có tham số thì ghi tên tham số trước dấu `->`:

```kotlin
private val qrScanner =
    registerForActivityResult(ScanContract()) { result ->   // result: kết quả quét được
        verifyQr(result.contents)
    }
```

Và hàm của mình cũng có thể nhận lambda. Ví dụ `FaceRecognizer.findFace`:

```kotlin
// onDone là 1 hàm nhận (Face?, String?) và không trả về gì
fun findFace(photo: Bitmap, onDone: (Face?, String?) -> Unit) {
    ...
    onDone(face, null)   // gọi lại lambda khi đã có kết quả
}

// Nơi gọi:
recognizer.findFace(photo) { face, error ->
    // chạy khi ML Kit tìm xong
}
```

### 2.7. Bắt lỗi: try / catch

```kotlin
try {
    val student = Api.getMe()    // có thể ném lỗi (mất mạng, token hết hạn...)
} catch (e: Exception) {
    showError(this, e)           // e.message là câu báo lỗi
}
```

Tự tạo loại lỗi riêng (trong `Api.kt`):

```kotlin
class ApiException(val code: Int, message: String) : Exception(message)
throw ApiException(401, "Phiên đăng nhập đã hết hạn")
```

---

## 3. Android: 1 app gồm những gì

### 3.1. Activity = 1 màn hình

Mỗi màn hình là 1 class kế thừa `AppCompatActivity`. App có 8 màn hình:

| File | Màn hình |
|---|---|
| `LoginActivity.kt` | Đăng nhập (màn hình mở đầu tiên) |
| `MainActivity.kt` | Trang chủ |
| `TimetableActivity.kt` | Thời khóa biểu (2 tab: lịch tháng, danh sách lớp) |
| `ClassDetailActivity.kt` | Chi tiết 1 lớp |
| `LessonActivity.kt` | 1 buổi học |
| `LeaveActivity.kt` | Xin nghỉ có phép |
| `ProfileActivity.kt` | Thông tin cá nhân |
| `AttendanceActivity.kt` | Các bước check-in / check-out |

Mọi Activity phải được **khai báo** trong `app/src/main/AndroidManifest.xml`, nếu quên thì mở màn hình đó app sẽ crash.

### 3.2. AndroidManifest.xml: "tờ khai" của app

Mở file này ra đọc, nó có chú thích từng dòng. 3 phần chính:

1. `<uses-permission>`: app cần những quyền gì (mạng, camera, vị trí, thông báo, hẹn giờ).
2. `<application android:name=".App" ...>`: lớp `App` chạy đầu tiên, tên app, biểu tượng, giao diện chung.
3. Danh sách `<activity>`. Activity nào có `<intent-filter>` với `LAUNCHER` thì là màn hình mở ra khi bấm biểu tượng app.

### 3.3. Giao diện viết bằng XML

Mỗi màn hình có 1 file giao diện trong `app/src/main/res/layout/`, ví dụ `LoginActivity` dùng `activity_login.xml`.
File XML mô tả **cái gì nằm ở đâu**, giống HTML mô tả trang web.

Mở `res/layout/item_info_row.xml` (file ngắn nhất) để xem:

```xml
<LinearLayout
    android:layout_width="match_parent"
    android:layout_height="wrap_content"
    android:orientation="vertical">

    <TextView
        android:id="@+id/info_label"
        android:layout_width="match_parent"
        android:layout_height="wrap_content"
        android:textColor="@color/text_grey"
        android:textSize="13sp" />

    <TextView
        android:id="@+id/info_value"
        ... />
</LinearLayout>
```

| Thuộc tính | Nghĩa |
|---|---|
| `LinearLayout` | hộp xếp các phần tử con thành 1 hàng dọc (`vertical`) hoặc ngang (`horizontal`), giống `display: flex` |
| `layout_width` / `layout_height` | `match_parent` = rộng bằng hộp cha; `wrap_content` = vừa đủ nội dung; hoặc số cụ thể như `96dp` |
| `android:id="@+id/info_label"` | đặt tên cho phần tử để code Kotlin tìm thấy nó |
| `@color/text_grey` | lấy màu đã đặt tên trong `res/values/colors.xml` (giống biến CSS) |
| `@drawable/bg_card` | lấy hình nền trong `res/drawable/bg_card.xml` (khung bo góc, màu nền...) |
| `dp` | đơn vị kích thước, tự co giãn theo mật độ điểm ảnh của màn hình |
| `sp` | đơn vị cỡ chữ, giống `dp` nhưng còn theo cỡ chữ người dùng chọn trong cài đặt |
| `layout_weight="1"` + `layout_width="0dp"` | chia phần chiều rộng còn lại theo tỉ lệ (2 ô check-in / check-out mỗi ô 1 phần, xem `view_tiles.xml`) |
| `visibility` | `visible` hiện; `gone` ẩn và không chiếm chỗ; `invisible` ẩn nhưng vẫn giữ chỗ |
| `<include layout="@layout/view_top_bar" />` | chèn nguyên 1 file giao diện khác vào đây (dùng chung thanh tiêu đề, thanh điều hướng) |

Các phần tử hay dùng: `TextView` (chữ), `EditText` (ô nhập), `Button` (nút), `ImageView` (ảnh),
`ScrollView` (vùng cuộn được), `ProgressBar` (vòng xoay "đang tải"), `Spinner` (ô chọn kiểu danh sách thả xuống).

> **Mẹo:** mở 1 file layout trong Android Studio, chọn chế độ **Split** (góc trên bên phải) để vừa xem XML
> vừa xem hình vẽ. Bấm vào 1 phần tử trên hình thì Android Studio nhảy tới dòng XML tương ứng.

### 3.4. Nối XML với Kotlin: `setContentView` và `findViewById`

```kotlin
class LoginActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_login)       // 1. vẽ giao diện từ file XML

        val loginButton = findViewById<Button>(R.id.login_button)   // 2. tìm phần tử theo id
        loginButton.setOnClickListener { ... }        // 3. gắn việc cần làm khi bấm
    }
}
```

`R` là class Android **tự sinh** từ thư mục `res/`: mỗi file layout thành `R.layout.tên_file`, mỗi
`android:id="@+id/abc"` thành `R.id.abc`, mỗi màu thành `R.color.tên_màu`. Bạn không viết `R`, chỉ dùng.

`findViewById<Button>(...)`: phần trong `< >` cho Kotlin biết phần tử đó là loại gì, để bạn dùng được các
thuộc tính riêng của nó (`Button` có `isEnabled`, `TextView` có `text`, `EditText` có `text.toString()`...).

Đổi giao diện từ code:

```kotlin
textView.text = "Xin chào"                    // đổi chữ
textView.setTextColor(ContextCompat.getColor(this, R.color.red))   // đổi màu chữ
view.visibility = View.GONE                   // ẩn
view.setBackgroundResource(R.drawable.bg_tile_open)                 // đổi nền
button.isEnabled = false                      // khóa nút (không bấm được)
```

### 3.5. Thêm phần tử bằng code: `inflate`

Danh sách buổi học, danh sách lớp, các dòng thông tin... có số lượng thay đổi theo dữ liệu, nên không viết
sẵn trong XML được. Cách làm của project (xem `addInfoRow` trong `Utils.kt`):

```kotlin
fun addInfoRow(activity: Activity, container: ViewGroup, label: String, value: String) {
    // 1. "Thổi phồng" (inflate) file item_info_row.xml thành 1 View thật, chưa gắn vào đâu cả
    val row = activity.layoutInflater.inflate(R.layout.item_info_row, container, false)
    // 2. Điền dữ liệu
    row.findViewById<TextView>(R.id.info_label).text = label
    row.findViewById<TextView>(R.id.info_value).text = value
    // 3. Gắn vào cuối hộp container
    container.addView(row)
}
```

Muốn vẽ lại danh sách thì gọi `container.removeAllViews()` rồi thêm lại từ đầu. Cách này đơn giản, dễ hiểu,
đủ nhanh cho vài chục dòng. (Các app lớn dùng `RecyclerView` để hiển thị hàng nghìn dòng, project không cần.)

### 3.6. Vòng đời của Activity

Android tự gọi các hàm sau của Activity vào những lúc nhất định. Bạn chỉ cần viết `override` hàm nào cần dùng.

```mermaid
flowchart TD
    A[Mở màn hình] --> B[onCreate<br/>vẽ giao diện, gắn sự kiện<br/>CHỈ 1 LẦN]
    B --> C[onResume<br/>màn hình hiện ra<br/>tải dữ liệu, bắt đầu cập nhật mỗi giây]
    C --> D[Người dùng mở màn hình khác<br/>hoặc tắt màn hình]
    D --> E[onPause<br/>dừng cập nhật mỗi giây]
    E -- quay lại --> C
    E -- đóng hẳn / finish --> F[onDestroy<br/>giải phóng: đóng mô hình AI]
```

Vì sao trang chủ tải dữ liệu ở `onResume` mà không phải `onCreate`? Vì khi bạn check-in xong ở
`AttendanceActivity` rồi quay về, trang chủ **không** chạy lại `onCreate` mà chỉ chạy `onResume`. Tải ở
`onResume` thì ô CHECK-IN đổi sang màu "đã xong" ngay lập tức.

### 3.7. Mở màn hình khác: Intent

```kotlin
// Mở màn hình buổi học, gửi kèm mã lớp và ngày học (gọi là "extra")
val intent = Intent(activity, LessonActivity::class.java)
intent.putExtra("class_code", lesson.classCode)
intent.putExtra("lesson_date", lesson.lessonDate.toString())
activity.startActivity(intent)

// Ở LessonActivity.onCreate: đọc lại
classCode = intent.getStringExtra("class_code")!!
```

`finish()` đóng màn hình hiện tại, quay về màn hình trước. Android xếp các màn hình đang mở thành 1
**chồng** (giống chồng đĩa): mở màn hình mới = đặt lên trên; bấm nút quay lại hoặc `finish()` = nhấc ra.

Đôi khi cần "dọn" chồng màn hình bằng cờ (flag):

| Cờ | Dùng khi | Ở đâu |
|---|---|---|
| `FLAG_ACTIVITY_CLEAR_TOP or FLAG_ACTIVITY_SINGLE_TOP` | quay về trang chủ đang mở sẵn, đóng mọi màn hình nằm trên nó | nút "Trang chủ" ở thanh dưới, nút "Về trang chủ" sau khi điểm danh xong |
| `FLAG_ACTIVITY_NEW_TASK or FLAG_ACTIVITY_CLEAR_TASK` | xóa sạch mọi màn hình, chỉ còn màn hình mới | đăng xuất, token hết hạn |

### 3.8. Luồng giao diện và luồng phụ: `thread { }` + `runOnUiThread { }`

Đây là quy tắc **bắt buộc** của Android, hiểu nó là hiểu 50% code của project:

1. Mọi việc vẽ giao diện và xử lý bấm nút chạy trên **1 luồng duy nhất** gọi là **luồng giao diện** (main thread / UI thread).
2. Gọi mạng mất vài trăm mili-giây đến vài giây. Nếu chạy trên luồng giao diện thì màn hình **đứng hình**,
   nên Android **cấm hẳn** (báo lỗi `NetworkOnMainThreadException`).
3. Ngược lại, **chỉ** luồng giao diện được sửa giao diện. Sửa từ luồng khác thì app crash.

Vì vậy mọi lần gọi API trong project đều theo đúng 1 khuôn:

```kotlin
thread {                                   // 1. mở 1 luồng phụ
    try {
        val student = Api.getMe()          // 2. gọi mạng ở luồng phụ (được phép chờ lâu)
        runOnUiThread {                    // 3. quay về luồng giao diện...
            showStudent(student)           //    ...để vẽ kết quả
        }
    } catch (e: Exception) {
        runOnUiThread {
            showError(this, e)             // báo lỗi cũng là sửa giao diện -> phải ở luồng giao diện
        }
    }
}
```

> Các app chuyên nghiệp dùng **coroutine** (`suspend`, `launch`, `viewModelScope`) thay cho `thread`.
> Project cố tình dùng `thread` vì dễ hình dung hơn: "chạy đoạn này ở chỗ khác, xong thì quay về".

### 3.9. Hẹn giờ chạy lại: Handler

Hai ô CHECK-IN / CHECK-OUT phải tự đổi màu đúng lúc mở (vd 06:35:00) mà không cần tải lại. Cách làm: cứ mỗi
giây tính lại trạng thái 1 lần. `Handler` cho phép hẹn "1 giây nữa chạy đoạn code này" trên luồng giao diện:

```kotlin
private val handler = Handler(Looper.getMainLooper())

private fun startTicking() {
    handler.removeCallbacksAndMessages(null)   // hủy các lần hẹn cũ (tránh bị chạy 2 lần)
    handler.postDelayed({
        showClockAndLesson()                   // việc cần làm: đồng hồ, buổi học sắp tới, 2 ô
        startTicking()                         // tự hẹn lần tiếp theo -> lặp mãi mỗi giây
    }, 1000)
}
// onPause: handler.removeCallbacksAndMessages(null) để dừng lặp
```

### 3.10. Xin quyền lúc đang chạy

Từ Android 6, các quyền "nhạy cảm" (camera, vị trí, thông báo) ngoài việc khai báo trong Manifest còn phải
**hỏi người dùng** lúc dùng. Cách làm hiện nay là `registerForActivityResult` (xem đầu file `AttendanceActivity.kt`):

```kotlin
// 1. Đăng ký TRƯỚC (khai báo ở mức class, không phải trong hàm):
//    "khi nào có kết quả hỏi quyền camera thì chạy đoạn code này"
private val askCameraPermission =
    registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        if (granted) startCamera() else showStepError("Hãy cho phép app dùng camera ...")
    }

// 2. Lúc cần: đã có quyền thì dùng luôn, chưa có thì hỏi
val granted = ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) ==
    PackageManager.PERMISSION_GRANTED
if (granted) startCamera() else askCameraPermission.launch(Manifest.permission.CAMERA)
```

Cùng cơ chế `registerForActivityResult` này còn dùng để mở màn hình quét QR (`qrScanner` trong `AttendanceActivity.kt`)
hoặc hộp thoại xin quyền (camera, vị trí, thông báo): mở 1 màn hình/hộp thoại hệ thống rồi nhận kết quả trả về trong lambda.

### 3.11. Việc bất đồng bộ của thư viện Google: `addOnSuccessListener`

ML Kit (tìm khuôn mặt), dịch vụ vị trí, màn hình quét QR đều trả kết quả **sau**, theo cùng 1 kiểu:

```kotlin
client.getCurrentLocation(Priority.PRIORITY_HIGH_ACCURACY, null)   // bắt đầu lấy vị trí, trả về ngay
    .addOnSuccessListener { location -> ... }    // chạy khi lấy được vị trí
    .addOnFailureListener { error -> ... }       // chạy khi có lỗi
```

Khác với `thread { }`: ở đây thư viện **tự** chạy việc nặng ở luồng khác, rồi **tự** gọi lambda trên luồng
giao diện. Nên trong lambda được sửa giao diện luôn, không cần `runOnUiThread`.

### 3.12. Lưu dữ liệu nhỏ: SharedPreferences

Token đăng nhập và địa chỉ máy chủ phải còn sau khi tắt app. `SharedPreferences` là 1 file nhỏ dạng
"tên → giá trị" (giống `localStorage` của trình duyệt mà trang web dùng để lưu token):

```kotlin
prefs.edit().putString("token", token).apply()   // lưu
prefs.getString("token", null)                   // đọc, chưa có thì trả về null
prefs.edit().remove("token").apply()             // xóa (đăng xuất)
```

---

## 4. Gradle: build app và khai báo thư viện

Gradle là công cụ build của Android (giống `pip` + `requirements.txt` của backend và `npm` + `package.json`
của frontend gộp lại). Có 3 file cần biết:

| File | Nội dung |
|---|---|
| `android/settings.gradle.kts` | lấy thư viện ở đâu (`google()`, `mavenCentral()`), project gồm module nào (`:app`) |
| `android/build.gradle.kts` | phiên bản plugin Android (AGP) |
| `android/app/build.gradle.kts` | thông tin app (`applicationId`, `minSdk`...) và **danh sách thư viện** |

Phần thư viện trong `app/build.gradle.kts`, mỗi dòng 1 thư viện dạng `"nhóm:tên:phiên_bản"`:

| Thư viện | Dùng để |
|---|---|
| `androidx.appcompat`, `material` | Activity, nút, ô nhập, giao diện Material |
| `androidx.camera:camera-*` (CameraX) | mở camera trước, hiện hình lên `PreviewView` |
| `com.google.mlkit:face-detection` (ML Kit) | tìm khuôn mặt và vị trí 2 mắt |
| `com.google.ai.edge.litert:litert` (LiteRT, tên mới của TensorFlow Lite) | chạy mô hình `.tflite` |
| `play-services-location` | lấy vị trí GPS |
| `zxing-android-embedded` | màn hình quét QR (thư viện ZXing) |

Sửa file này xong phải bấm **Sync Now** (thanh vàng ở trên cùng) để Gradle tải thư viện mới.

> **Vì sao LiteRT dùng bản 1.4.2 mà không phải bản mới nhất?** Các bản 2.x được biên dịch bằng Kotlin 2.4,
> trong khi Kotlin có sẵn trong plugin Android của project là 2.2, build sẽ báo lỗi
> `Module was compiled with an incompatible version of Kotlin`. Bản 1.4.2 vẫn có đủ class
> `org.tensorflow.lite.Interpreter` mà app cần, và chạy được mọi phép toán của mô hình MobileFaceNet.

Build từ cửa sổ lệnh (không cần mở Android Studio), trong thư mục `android/`:

```bash
gradlew assembleDebug          # Windows (macOS/Linux: ./gradlew assembleDebug)
# File cài đặt tạo ra ở: android/app/build/outputs/apk/debug/app-debug.apk
```

---

## 5. Thứ tự học đề xuất

```mermaid
flowchart LR
    A[Bài 6<br/>Kotlin + Android cơ bản] --> B[Bài 7<br/>Đọc từng file của app]
    B --> C[Bài 8<br/>Nhận diện khuôn mặt]
    B --> D[Bài 9<br/>Nối app với backend<br/>chạy thử cả hệ thống]
    C --> E[Bài 10<br/>Tự xây dựng lại app<br/>bài tập, câu hỏi bảo vệ]
    D --> E
```

1. Đọc hết bài này 1 lượt, chưa cần nhớ. Sau đó **chạy app** trên máy ảo (bài 9 mục 7) và bấm thử mọi màn hình.
2. Đọc bài 7 theo đúng thứ tự file đã gợi ý, mở code song song. Gặp cú pháp lạ thì quay lại bài này tra.
3. Bài 8 và bài 9 đọc theo thứ tự nào cũng được.
4. Làm lộ trình tự viết lại ở bài 10. Đây là bước quan trọng nhất.

---

## Câu hỏi tự kiểm tra

1. `val` khác `var` thế nào? Vì sao `student` trong `AttendanceActivity` phải là `var student: Student? = null`?
2. Giải thích 4 cách viết: `x?.close()`, `x ?: "Chưa có"`, `x!!`, `if (x != null)`. Cách nào có thể làm app crash?
3. `R.id.login_button` từ đâu mà có? Nếu xóa `android:id="@+id/login_button"` trong XML thì chuyện gì xảy ra?
4. Vì sao không được gọi `Api.getMe()` trực tiếp trong `onCreate`? Vì sao trong `thread { }` lại không được viết
   `textView.text = ...`?
5. Trang chủ tải dữ liệu ở `onCreate` hay `onResume`? Vì sao?
6. `View.GONE` khác `View.INVISIBLE` thế nào? Tìm 1 chỗ trong project dùng `INVISIBLE` và giải thích vì sao.
7. Viết lại đoạn code sau theo cách "không bỏ ngoặc": `button.setOnClickListener { finish() }`.

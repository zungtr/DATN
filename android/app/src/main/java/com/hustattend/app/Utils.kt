package com.hustattend.app

import android.app.Activity
import android.content.Intent
import android.content.res.ColorStateList
import android.graphics.Color
import android.view.View
import android.view.ViewGroup
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import java.time.Instant
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import kotlin.concurrent.thread

/**
 * CÁC HÀM TIỆN ÍCH DÙNG CHUNG CHO NHIỀU MÀN HÌNH
 *   1. Đồng hồ theo giờ máy chủ
 *   2. Định dạng ngày giờ, tiết học
 *   3. Trạng thái điểm danh (chữ và màu)
 *   4. Các phần giao diện dùng chung: thanh trên, thanh dưới, thẻ buổi học, ô ngày, dòng thông tin
 *   5. Báo lỗi, tải ảnh
 */

// =====================================================================
// 1. ĐỒNG HỒ THEO GIỜ MÁY CHỦ
// =====================================================================
/**
 * Đồng hồ điện thoại có thể bị để sai giờ. Mỗi lần tải thời khóa biểu, backend gửi kèm giờ của máy chủ,
 * ta ghi lại độ lệch, rồi từ đó mọi chỗ trong app dùng Clock.now() thay cho giờ điện thoại.
 * (Giống file frontend/src/clock.ts của trang web.)
 */
object Clock {
    // Giờ máy chủ - giờ điện thoại (mili-giây)
    var offset: Long = 0

    fun syncWithServer(serverTime: Long) {
        offset = serverTime - System.currentTimeMillis()
    }

    // Thời điểm hiện tại theo giờ máy chủ
    fun now(): Long {
        return System.currentTimeMillis() + offset
    }

    // Ngày hôm nay theo giờ Việt Nam
    fun today(): LocalDate {
        return Instant.ofEpochMilli(now()).atZone(Config.VN_ZONE).toLocalDate()
    }
}

// =====================================================================
// 2. ĐỊNH DẠNG NGÀY GIỜ, TIẾT HỌC
// =====================================================================
// Vị trí 0 bỏ trống để WEEKDAY_NAMES[1] = "Thứ 2", khớp với weekday của backend (1 = thứ Hai)
val WEEKDAY_NAMES = arrayOf("", "Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật")
val WEEKDAY_SHORT_NAMES = arrayOf("", "T2", "T3", "T4", "T5", "T6", "T7", "CN")

// Số mili-giây -> "06:45" (giờ Việt Nam)
fun formatTime(moment: Long): String {
    return Instant.ofEpochMilli(moment).atZone(Config.VN_ZONE).format(DateTimeFormatter.ofPattern("HH:mm"))
}

// Ngày -> "07/12/2026"
fun formatDate(date: LocalDate): String {
    return date.format(DateTimeFormatter.ofPattern("dd/MM/yyyy"))
}

// Số mili-giây -> "06:45 07/12/2026"
fun formatDateTime(moment: Long): String {
    val date = Instant.ofEpochMilli(moment).atZone(Config.VN_ZONE).toLocalDate()
    return formatTime(moment) + " " + formatDate(date)
}

// "Thứ 2, 07/12/2026"
fun formatDateWithWeekday(date: LocalDate): String {
    return WEEKDAY_NAMES[date.dayOfWeek.value] + ", " + formatDate(date)
}

// Giờ bắt đầu và giờ kết thúc của từng tiết theo khung giờ của trường (giống frontend/src/utils.ts)
val PERIOD_STARTS = arrayOf("06:45", "07:30", "08:25", "09:20", "10:15", "11:00", "12:30", "13:15",
    "14:10", "15:05", "16:00", "16:45", "17:45", "18:30", "19:25", "20:10")
val PERIOD_ENDS = arrayOf("07:30", "08:15", "09:10", "10:05", "11:00", "11:45", "13:15", "14:00",
    "14:55", "15:50", "16:45", "17:30", "18:30", "19:15", "20:10", "20:55")
// Tiết 1-6 buổi sáng, 7-12 buổi chiều, 13-16 buổi tối. Mỗi buổi đánh số lại từ tiết 1.
val PERIOD_NUMBERS = arrayOf(1, 2, 3, 4, 5, 6, 1, 2, 3, 4, 5, 6, 1, 2, 3, 4)

// "06:45" -> "Sáng", "13:15" -> "Chiều", "18:30" -> "Tối"
fun partOfDay(startTime: String): String {
    val hour = startTime.substring(0, 2).toInt()
    val minute = startTime.substring(3, 5).toInt()
    val minutes = hour * 60 + minute
    if (minutes < 12 * 60) {
        return "Sáng"
    }
    if (minutes < 17 * 60 + 40) {
        return "Chiều"
    }
    return "Tối"
}

// "06:45", "10:05" -> "Tiết 1 - 4 (06:45 - 10:05)". Không khớp khung tiết thì chỉ hiện giờ.
fun periodText(startTime: String, endTime: String): String {
    val time = "$startTime - $endTime"
    val first = PERIOD_STARTS.indexOf(startTime)
    val last = PERIOD_ENDS.indexOf(endTime)
    if (first == -1 || last == -1 || last < first) {
        return time
    }
    return "Tiết " + PERIOD_NUMBERS[first] + " - " + PERIOD_NUMBERS[last] + " ($time)"
}

// "Sáng Thứ 2, Tiết 1 - 4 (06:45 - 10:05)"
fun lessonTimeText(weekday: Int, startTime: String, endTime: String): String {
    return partOfDay(startTime) + " " + WEEKDAY_NAMES[weekday] + ", " + periodText(startTime, endTime)
}

// =====================================================================
// 3. TRẠNG THÁI ĐIỂM DANH
// =====================================================================
// Trạng thái hiển thị thực tế trên app:
// Nếu đã quá giờ check-in mà sinh viên không check-in (và chưa xin nghỉ) thì hiện luôn là vắng không phép.
fun effectiveStatus(lesson: Lesson, now: Long = Clock.now()): String? {
    if (lesson.status == "CHECKED_IN" && lesson.checkOutTime == null && now > lesson.checkoutCloseAt) {
        return "ABSENT"
    }
    if (lesson.status != null) {
        return lesson.status
    }
    if (lesson.checkInTime == null && now > lesson.checkinCloseAt) {
        return "ABSENT"
    }
    return null
}

fun statusText(status: String?): String {
    if (status == "PRESENT") return "✓ Đúng giờ"
    if (status == "LATE") return "late"
    if (status == "ABSENT") return "✗ Vắng không phép"
    if (status == "EXCUSED") return "● Vắng có phép"
    if (status == "CHECKED_IN") return "Đã check-in, chờ check-out"
    return "Chưa điểm danh"
}

// Hiện trạng thái lên 1 ô chữ: có mặt = xanh lá, đi muộn = chữ "late" đỏ trên nền vàng,
// vắng không phép = đỏ, vắng có phép = vàng, đã check-in = xanh dương, chưa có = xám
fun showStatus(view: TextView, status: String?) {
    view.text = statusText(status)
    view.background = null
    var color = R.color.text_grey
    if (status == "PRESENT") color = R.color.green
    if (status == "LATE") {
        color = R.color.red
        view.setBackgroundResource(R.drawable.bg_late)
    }
    if (status == "ABSENT") color = R.color.red
    if (status == "EXCUSED") color = R.color.amber
    if (status == "CHECKED_IN") color = R.color.blue
    view.setTextColor(ContextCompat.getColor(view.context, color))
}

// =====================================================================
// 4. CÁC PHẦN GIAO DIỆN DÙNG CHUNG
// =====================================================================
/**
 * Từ Android 15, app vẽ tràn ra sau thanh trạng thái (giờ, pin) và thanh điều hướng của điện thoại.
 * Mỗi màn hình có 2 View trống: status_bar_space ở trên cùng và nav_bar_space ở dưới cùng.
 * Hàm này đặt chiều cao 2 View đó đúng bằng chiều cao 2 thanh hệ thống, để nội dung không bị che.
 * Gọi ngay sau setContentView(...) ở mọi màn hình.
 */
fun setupSystemBars(activity: ComponentActivity) {
    // Nền thanh trạng thái trong suốt, chữ/biểu tượng màu trắng (vì phía sau là phần đầu màu đỏ)
    activity.enableEdgeToEdge(statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT))

    val root = activity.findViewById<View>(android.R.id.content)
    ViewCompat.setOnApplyWindowInsetsListener(root) { view, insets ->
        // ime = bàn phím: khi bàn phím hiện lên thì khoảng trống dưới cùng cao bằng bàn phím
        val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime())

        val topSpace = activity.findViewById<View>(R.id.status_bar_space)
        if (topSpace != null) {
            topSpace.layoutParams.height = bars.top
            topSpace.requestLayout()
        }
        val bottomSpace = activity.findViewById<View>(R.id.nav_bar_space)
        if (bottomSpace != null) {
            bottomSpace.layoutParams.height = bars.bottom
            bottomSpace.requestLayout()
        }
        insets
    }
}

// Thanh tiêu đề đỏ (view_top_bar.xml): đặt tiêu đề, bấm mũi tên thì đóng màn hình hiện tại
fun setupTopBar(activity: Activity, title: String) {
    activity.findViewById<TextView>(R.id.top_bar_title).text = title
    activity.findViewById<View>(R.id.back_button).setOnClickListener {
        activity.finish()
    }
}

/**
 * Thanh điều hướng dưới đáy (view_bottom_bar.xml).
 * current: mục đang mở ("home", "timetable", "classes" hoặc "profile"), được tô màu đỏ.
 */
fun setupBottomBar(activity: Activity, current: String) {
    val home = activity.findViewById<TextView>(R.id.nav_home)
    val timetable = activity.findViewById<TextView>(R.id.nav_timetable)
    val classes = activity.findViewById<TextView>(R.id.nav_classes)
    val profile = activity.findViewById<TextView>(R.id.nav_profile)

    colorBottomBarItem(home, current == "home")
    colorBottomBarItem(timetable, current == "timetable")
    colorBottomBarItem(classes, current == "classes")
    colorBottomBarItem(profile, current == "profile")

    home.setOnClickListener {
        if (current != "home") {
            // Quay về trang chủ đang mở sẵn (CLEAR_TOP: đóng các màn hình nằm trên trang chủ)
            val intent = Intent(activity, MainActivity::class.java)
            intent.flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            activity.startActivity(intent)
        }
    }
    timetable.setOnClickListener {
        if (current != "timetable") {
            if (activity is TimetableActivity) {
                activity.showTab("calendar")
            } else {
                activity.startActivity(Intent(activity, TimetableActivity::class.java))
            }
        }
    }
    classes.setOnClickListener {
        if (current != "classes") {
            if (activity is TimetableActivity) {
                activity.showTab("classes")
            } else {
                val intent = Intent(activity, TimetableActivity::class.java)
                intent.putExtra("tab", "classes")
                activity.startActivity(intent)
            }
        }
    }
    profile.setOnClickListener {
        if (current != "profile") {
            activity.startActivity(Intent(activity, ProfileActivity::class.java))
        }
    }
}

private fun colorBottomBarItem(item: TextView, selected: Boolean) {
    var color = ContextCompat.getColor(item.context, R.color.text_grey)
    if (selected) {
        color = ContextCompat.getColor(item.context, R.color.red)
    }
    item.setTextColor(color)
    item.compoundDrawableTintList = ColorStateList.valueOf(color) // tô màu biểu tượng phía trên chữ
}

/**
 * Thêm 1 thẻ buổi học (item_lesson.xml) vào cuối khối `container`.
 * Bấm vào thẻ thì mở màn hình buổi học (LessonActivity).
 * Dùng ở trang chủ (các buổi hôm nay) và màn hình thời khóa biểu (các buổi của ngày đang chọn).
 */
fun addLessonCard(activity: Activity, container: LinearLayout, lesson: Lesson) {
    val card = activity.layoutInflater.inflate(R.layout.item_lesson, container, false)
    card.findViewById<TextView>(R.id.lesson_start).text = lesson.startTime
    card.findViewById<TextView>(R.id.lesson_end).text = lesson.endTime
    card.findViewById<TextView>(R.id.lesson_title).text = lesson.classCode + " - " + lesson.courseName
    card.findViewById<TextView>(R.id.lesson_course_code).text = "Mã học phần: " + lesson.courseCode
    card.findViewById<TextView>(R.id.lesson_room).text = "Phòng: " + lesson.roomCode
    card.findViewById<TextView>(R.id.lesson_time).text =
        lessonTimeText(lesson.lessonDate.dayOfWeek.value, lesson.startTime, lesson.endTime)
    card.findViewById<TextView>(R.id.lesson_week).text = "Tuần " + lesson.week
    card.findViewById<TextView>(R.id.lesson_instructor).text = "Giảng viên: " + lesson.instructorName
    showStatus(card.findViewById(R.id.lesson_status), effectiveStatus(lesson))

    card.setOnClickListener {
        openLesson(activity, lesson)
    }
    container.addView(card)
}

// Mở màn hình 1 buổi học. Chỉ cần gửi sang mã lớp và ngày học, màn hình đó tự tải lại dữ liệu mới nhất.
fun openLesson(activity: Activity, lesson: Lesson) {
    val intent = Intent(activity, LessonActivity::class.java)
    intent.putExtra("class_code", lesson.classCode)
    intent.putExtra("lesson_date", lesson.lessonDate.toString()) // dạng "2026-12-07"
    activity.startActivity(intent)
}

/**
 * Đổ dữ liệu vào 1 ô ngày (item_day.xml).
 * label: chữ thứ ở trên (vd "T2"), null thì ẩn.  isSelected: ngày đang chọn (nền tròn đen).
 * isFaded: ngày của tháng khác (chữ xám).  hasLesson: có lịch học (chấm đỏ).
 */
fun showDayCell(cell: View, date: LocalDate, label: String?, isSelected: Boolean, isFaded: Boolean, hasLesson: Boolean) {
    val labelView = cell.findViewById<TextView>(R.id.day_label)
    val numberView = cell.findViewById<TextView>(R.id.day_number)
    val dotView = cell.findViewById<View>(R.id.day_dot)

    if (label == null) {
        labelView.visibility = View.GONE
    } else {
        labelView.text = label
    }

    // "%02d" = viết số có 2 chữ số, vd 7 -> "07"
    numberView.text = String.format("%02d", date.dayOfMonth)
    if (isSelected) {
        numberView.setBackgroundResource(R.drawable.bg_circle_dark)
        numberView.setTextColor(Color.WHITE)
    } else if (isFaded) {
        numberView.setTextColor(ContextCompat.getColor(cell.context, R.color.text_grey))
    } else {
        numberView.setTextColor(ContextCompat.getColor(cell.context, R.color.text_main))
    }

    // INVISIBLE: ẩn nhưng vẫn giữ chỗ, để các ô cao bằng nhau
    if (hasLesson) {
        dotView.visibility = View.VISIBLE
    } else {
        dotView.visibility = View.INVISIBLE
    }
}

// Thêm 1 dòng "nhãn / giá trị" (item_info_row.xml) vào cuối khối `container`
fun addInfoRow(activity: Activity, container: ViewGroup, label: String, value: String) {
    val row = activity.layoutInflater.inflate(R.layout.item_info_row, container, false)
    row.findViewById<TextView>(R.id.info_label).text = label
    row.findViewById<TextView>(R.id.info_value).text = value
    container.addView(row)
}

// =====================================================================
// 5. BÁO LỖI, TẢI ẢNH
// =====================================================================
/**
 * Hiện lỗi cho người dùng bằng 1 dòng thông báo nhỏ (Toast).
 * Riêng lỗi 401 (token hết hạn) khi đang đăng nhập: đăng xuất và quay về màn hình đăng nhập.
 */
fun showError(activity: Activity, error: Exception) {
    if (error is ApiException && error.code == 401 && Api.isLoggedIn()) {
        cancelAllAlarms(activity)
        Api.logout()
        Toast.makeText(activity, error.message, Toast.LENGTH_LONG).show()
        val intent = Intent(activity, LoginActivity::class.java)
        // Xóa hết các màn hình đang mở, chỉ còn màn hình đăng nhập
        intent.flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
        activity.startActivity(intent)
        return
    }

    var message = error.message
    if (message == null) {
        message = "Có lỗi xảy ra"
    }
    Toast.makeText(activity, message, Toast.LENGTH_LONG).show()
}

// Tải ảnh từ máy chủ rồi hiện vào imageView. path = null thì giữ nguyên ảnh mặc định.
fun loadImage(activity: Activity, path: String?, imageView: ImageView) {
    if (path == null) {
        return
    }
    thread {
        val bitmap = Api.downloadImage(path)
        activity.runOnUiThread {
            if (bitmap != null) {
                imageView.setImageBitmap(bitmap)
            }
        }
    }
}

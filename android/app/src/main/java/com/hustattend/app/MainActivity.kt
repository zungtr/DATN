package com.hustattend.app

import android.Manifest
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.ImageView
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import java.time.Instant
import java.time.format.DateTimeFormatter
import kotlin.concurrent.thread

/**
 * TRANG CHỦ
 *   - Thẻ sinh viên (ảnh, họ tên, ngành, MSSV)
 *   - Đồng hồ (giờ máy chủ, chạy từng giây)
 *   - Buổi học: trạng thái theo thời gian và 2 ô CHECK-IN / CHECK-OUT
 *   - Thanh điều hướng dưới đáy: Trang chủ, Thời khóa biểu, Danh sách lớp, Cá nhân
 */
class MainActivity : AppCompatActivity() {

    private var allLessons: List<Lesson> = ArrayList() // mọi buổi học trong kỳ (đã xếp theo giờ)
    private var nextLesson: Lesson? = null // buổi học đang hiện ở trang chủ
    private var isLoaded = false // đã tải xong thời khóa biểu chưa

    // Handler giúp hẹn "1 giây nữa chạy đoạn code này" trên luồng giao diện
    private val handler = Handler(Looper.getMainLooper())

    // Xin quyền hiện thông báo (Android 13 trở lên). Người dùng chọn xong thì không cần làm gì thêm.
    private val askNotificationPermission =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        setupSystemBars(this)
        setupBottomBar(this, "home")

        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            askNotificationPermission.launch(Manifest.permission.POST_NOTIFICATIONS)
        }

        // Bấm 2 ô check-in / check-out
        findViewById<View>(R.id.tile_check_in).setOnClickListener {
            onTileClick(this, nextLesson, MODE_CHECK_IN)
        }
        findViewById<View>(R.id.tile_check_out).setOnClickListener {
            onTileClick(this, nextLesson, MODE_CHECK_OUT)
        }

        // Bấm vào tên buổi học: mở màn hình chi tiết buổi học (xin nghỉ, xem kết quả...)
        findViewById<View>(R.id.tile_lesson_text).setOnClickListener {
            val lesson = nextLesson
            if (lesson != null) {
                openLesson(this, lesson)
            }
        }

        findViewById<View>(R.id.student_card).setOnClickListener {
            startActivity(Intent(this, ProfileActivity::class.java))
        }
    }

    // onResume: chạy mỗi khi màn hình hiện lên (lần đầu, và khi quay lại từ màn hình khác).
    // Tải lại dữ liệu để thấy ngay kết quả vừa check-in.
    override fun onResume() {
        super.onResume()
        loadData()
        startTicking()
    }

    // onPause: màn hình bị che hoặc tắt -> dừng cập nhật mỗi giây cho đỡ tốn pin
    override fun onPause() {
        super.onPause()
        handler.removeCallbacksAndMessages(null)
    }

    // Mỗi giây: cập nhật đồng hồ, chọn lại buổi học sắp tới, cập nhật trạng thái và 2 ô điểm danh
    private fun startTicking() {
        handler.removeCallbacksAndMessages(null)
        showClockAndLesson()
        handler.postDelayed({
            startTicking() // hẹn lần tiếp theo
        }, 1000)
    }

    private fun loadData() {
        thread {
            try {
                val student = Api.getMe()
                val timetable = Api.getTimetable(null)
                runOnUiThread {
                    showStudent(student)
                    allLessons = timetable.lessons
                    isLoaded = true
                    showClockAndLesson()
                    // Hẹn giờ thông báo khi mở check-in / check-out
                    scheduleLessonAlarms(this, timetable.lessons)
                }
            } catch (e: Exception) {
                runOnUiThread {
                    showError(this, e)
                }
            }
        }
    }

    private fun showStudent(student: Student) {
        findViewById<TextView>(R.id.student_name).text = student.fullName
        findViewById<TextView>(R.id.student_major).text = student.major
        findViewById<TextView>(R.id.student_code_text).text = student.studentCode + " | " + student.trainingClass
        loadImage(this, student.photoUrl, findViewById<ImageView>(R.id.avatar))
    }

    // Vẽ đồng hồ và buổi học sắp tới theo giờ hiện tại. Được gọi mỗi giây.
    private fun showClockAndLesson() {
        val now = Clock.now()

        // 1. Đồng hồ: "06:42:15" và "Thứ 2, 08/12/2026"
        val time = Instant.ofEpochMilli(now).atZone(Config.VN_ZONE)
        findViewById<TextView>(R.id.clock_text).text = time.format(DateTimeFormatter.ofPattern("HH:mm:ss"))
        findViewById<TextView>(R.id.clock_date).text = formatDateWithWeekday(time.toLocalDate())

        // 2. Chọn buổi học sắp tới
        nextLesson = chooseNextLesson(now)
        val lesson = nextLesson

        // 3. Ngày của buổi học, tiêu đề theo thời gian, trạng thái nghỉ / vắng (nếu có)
        val headerText = findViewById<TextView>(R.id.next_lesson_header)
        val dayText = findViewById<TextView>(R.id.next_lesson_day)
        val phaseText = findViewById<TextView>(R.id.lesson_phase)
        val leaveReasonText = findViewById<TextView>(R.id.leave_reason_text)
        if (lesson == null) {
            headerText.text = "Buổi học sắp tới"
            headerText.setTextColor(ContextCompat.getColor(this, R.color.text_main))
            dayText.visibility = View.GONE
            phaseText.visibility = View.GONE
            leaveReasonText.visibility = View.GONE
        } else {
            dayText.visibility = View.VISIBLE
            dayText.text = dayName(lesson)
            showLessonHeader(headerText, lesson, now)

            if (lesson.status == "EXCUSED") {
                phaseText.visibility = View.VISIBLE
                phaseText.text = "Đã xin nghỉ"
                phaseText.setTextColor(ContextCompat.getColor(this, R.color.amber))
                if (!lesson.leaveReason.isNullOrBlank()) {
                    leaveReasonText.visibility = View.VISIBLE
                    leaveReasonText.text = "Lý do xin nghỉ: " + lesson.leaveReason
                } else {
                    leaveReasonText.visibility = View.GONE
                }
            } else if (now > lesson.checkinCloseAt && lesson.checkInTime == null) {
                phaseText.visibility = View.VISIBLE
                phaseText.text = "Vắng không phép"
                phaseText.setTextColor(ContextCompat.getColor(this, R.color.red))
                leaveReasonText.visibility = View.GONE
            } else {
                phaseText.visibility = View.GONE
                leaveReasonText.visibility = View.GONE
            }
        }

        // 4. Tên buổi học + 2 ô check-in / check-out
        updateTiles(this, lesson)
        if (!isLoaded) {
            findViewById<TextView>(R.id.tile_lesson_text).text = "Đang tải..."
        }
    }

    // Buổi học hiện ở trang chủ = buổi đầu tiên (theo giờ) CHƯA HẾT giờ học (endAt).
    // Hết giờ học là tự chuyển sang buổi sắp tới; sinh viên chưa kịp check-out (trong 5 phút sau giờ học)
    // sẽ vào Thời khóa biểu hoặc Danh sách lớp -> mở buổi học đó để check-out.
    private fun chooseNextLesson(now: Long): Lesson? {
        for (lesson in allLessons) {
            if (now <= lesson.endAt) {
                return lesson
            }
        }
        return null
    }

    // "Hôm nay", "Ngày mai" hoặc "Thứ 4, 10/12/2026"
    private fun dayName(lesson: Lesson): String {
        val today = Clock.today()
        if (lesson.lessonDate == today) {
            return "Hôm nay"
        }
        if (lesson.lessonDate == today.plusDays(1)) {
            return "Ngày mai"
        }
        return formatDateWithWeekday(lesson.lessonDate)
    }
}

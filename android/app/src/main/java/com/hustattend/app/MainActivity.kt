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
 *   - Buổi học sắp tới: CHỈ 1 buổi gần nhất, kèm trạng thái, đếm ngược và 2 ô CHECK-IN / CHECK-OUT
 *   - Lối tắt sang Thời khóa biểu, Danh sách lớp, Cá nhân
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

        // Các lối tắt ở mục "Học tập"
        findViewById<View>(R.id.menu_calendar).setOnClickListener {
            startActivity(Intent(this, TimetableActivity::class.java))
        }
        findViewById<View>(R.id.menu_classes).setOnClickListener {
            val intent = Intent(this, TimetableActivity::class.java)
            intent.putExtra("tab", "classes") // mở thẳng tab "Danh sách lớp"
            startActivity(intent)
        }
        findViewById<View>(R.id.menu_profile).setOnClickListener {
            startActivity(Intent(this, ProfileActivity::class.java))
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

        // 3. Ngày của buổi học, trạng thái, đếm ngược
        val dayText = findViewById<TextView>(R.id.next_lesson_day)
        val phaseText = findViewById<TextView>(R.id.lesson_phase)
        val countdownText = findViewById<TextView>(R.id.lesson_countdown)
        if (lesson == null) {
            dayText.visibility = View.GONE
            phaseText.visibility = View.GONE
            countdownText.visibility = View.GONE
        } else {
            dayText.visibility = View.VISIBLE
            dayText.text = dayName(lesson)

            phaseText.visibility = View.VISIBLE
            showLessonPhase(phaseText, lesson, now)

            val countdown = getCountdownText(lesson, now)
            if (countdown == "") {
                countdownText.visibility = View.GONE
            } else {
                countdownText.visibility = View.VISIBLE
                countdownText.text = countdown
            }
        }

        // 4. Tên buổi học + 2 ô check-in / check-out
        updateTiles(this, lesson)
        if (!isLoaded) {
            findViewById<TextView>(R.id.tile_lesson_text).text = "Đang tải..."
        }
    }

    // Buổi học sắp tới = buổi đầu tiên (theo giờ) CHƯA HẾT giờ check-out.
    // Vì check-out mở đến 5 phút sau giờ tan học, nên 5 phút sau giờ tan học trang chủ tự chuyển sang buổi tiếp theo.
    // Nếu không còn buổi nào trong kỳ thì trả về null.
    private fun chooseNextLesson(now: Long): Lesson? {
        for (lesson in allLessons) {
            if (now <= lesson.checkoutCloseAt) {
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

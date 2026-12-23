package com.hustattend.app

import android.os.Bundle
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import kotlin.concurrent.thread

/**
 * CHI TIẾT 1 LỚP HỌC: thông tin lớp, lịch học, số buổi vắng, và các buổi học (mỗi tuần 1 buổi) kèm kết quả.
 * Bấm vào 1 buổi để mở màn hình buổi học.
 */
class ClassDetailActivity : AppCompatActivity() {

    private var classCode = ""
    private var termCode: String? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_class_detail)
        setupSystemBars(this)
        setupTopBar(this, "Thông tin chi tiết lớp")

        // Màn hình trước gửi sang mã lớp và mã kỳ (xem TimetableActivity.showClasses)
        classCode = intent.getStringExtra("class_code")!!
        termCode = intent.getStringExtra("term_code")
    }

    // Tải lại mỗi khi quay về màn hình này (vd vừa xin nghỉ 1 buổi xong)
    override fun onResume() {
        super.onResume()
        thread {
            try {
                val timetable = Api.getTimetable(termCode)
                runOnUiThread { showClass(timetable) }
            } catch (e: Exception) {
                runOnUiThread { showError(this, e) }
            }
        }
    }

    private fun showClass(timetable: Timetable) {
        // Tìm lớp và các buổi học của lớp trong thời khóa biểu cả kỳ
        var classInfo: ClassInfo? = null
        for (item in timetable.classes) {
            if (item.classCode == classCode) {
                classInfo = item
            }
        }
        if (classInfo == null) {
            return
        }
        val lessons = ArrayList<Lesson>()
        for (lesson in timetable.lessons) {
            if (lesson.classCode == classCode) {
                lessons.add(lesson)
            }
        }

        // Tên học phần, kỳ, loại lớp
        findViewById<TextView>(R.id.course_name).text = classInfo.courseName
        findViewById<TextView>(R.id.course_code).text = "Mã học phần: " + classInfo.courseCode
        findViewById<TextView>(R.id.term_chip).text = "Kỳ " + timetable.term?.code
        findViewById<TextView>(R.id.type_chip).text = classInfo.classType

        // Thông tin chi tiết: xóa các dòng cũ (giữ lại dòng tiêu đề ở vị trí 0) rồi thêm lại
        val detailBox = findViewById<LinearLayout>(R.id.detail_box)
        detailBox.removeViews(1, detailBox.childCount - 1)
        addInfoRow(this, detailBox, "Mã lớp", classInfo.classCode)
        addInfoRow(this, detailBox, "Giảng viên", classInfo.instructorName)
        addInfoRow(this, detailBox, "Số tín chỉ", classInfo.credits.toString())
        addInfoRow(this, detailBox, "Số lượng sinh viên", classInfo.studentCount.toString())

        // Lịch học
        val scheduleBox = findViewById<LinearLayout>(R.id.schedule_box)
        scheduleBox.removeViews(1, scheduleBox.childCount - 1)
        findViewById<TextView>(R.id.lesson_count_chip).text = lessons.size.toString() + " buổi"
        addInfoRow(this, scheduleBox, "Thời gian", lessonTimeText(classInfo.weekday, classInfo.startTime, classInfo.endTime))
        addInfoRow(this, scheduleBox, "Tuần", "1-" + lessons.size)
        addInfoRow(this, scheduleBox, "Địa điểm", classInfo.roomCode)

        // Đếm số buổi theo từng trạng thái
        val now = Clock.now()
        var present = 0
        var late = 0
        var absent = 0
        var excused = 0
        for (lesson in lessons) {
            val status = effectiveStatus(lesson, now)
            if (status == "PRESENT") present++
            if (status == "LATE") late++
            if (status == "ABSENT") absent++
            if (status == "EXCUSED") excused++
        }
        findViewById<TextView>(R.id.absent_chip).text = (absent + excused).toString() + " buổi vắng"
        findViewById<TextView>(R.id.count_text).text =
            "Đúng giờ: $present\nĐi muộn: $late\nVắng không phép: $absent\nVắng có phép: $excused"

        // Các buổi học: xóa các dòng cũ (giữ dòng tiêu đề) rồi thêm lại từng buổi
        val rows = findViewById<LinearLayout>(R.id.lesson_rows)
        rows.removeViews(1, rows.childCount - 1)
        for (lesson in lessons) {
            val row = layoutInflater.inflate(R.layout.item_lesson_row, rows, false)
            row.findViewById<TextView>(R.id.row_week).text = "Tuần " + lesson.week
            row.findViewById<TextView>(R.id.row_date).text =
                formatDateWithWeekday(lesson.lessonDate) + " · " + lesson.startTime + " - " + lesson.endTime
            showStatus(row.findViewById(R.id.row_status), effectiveStatus(lesson, now))
            row.setOnClickListener { openLesson(this, lesson) }
            rows.addView(row)
        }
    }
}

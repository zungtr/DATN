package com.hustattend.app

import android.content.Intent
import android.graphics.Paint
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import kotlin.concurrent.thread

/**
 * 1 BUỔI HỌC: thông tin buổi học, kết quả điểm danh, 2 ô check-in / check-out,
 * nút xin nghỉ có phép (hoặc sửa / hủy đơn nếu đã xin nghỉ).
 * Sinh viên có thể vào thẳng đây để điểm danh, không cần chờ thông báo ở trang chủ.
 */
class LessonActivity : AppCompatActivity() {

    private var classCode = ""
    private var lessonDate = "" // dạng "2026-12-07"
    private var lesson: Lesson? = null
    private val handler = Handler(Looper.getMainLooper())

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_lesson)
        setupSystemBars(this)
        setupTopBar(this, "Buổi học")

        classCode = intent.getStringExtra("class_code")!!
        lessonDate = intent.getStringExtra("lesson_date")!!

        findViewById<View>(R.id.tile_check_in).setOnClickListener {
            onTileClick(this, lesson, MODE_CHECK_IN)
        }
        findViewById<View>(R.id.tile_check_out).setOnClickListener {
            onTileClick(this, lesson, MODE_CHECK_OUT)
        }
        findViewById<View>(R.id.leave_button).setOnClickListener {
            val intent = Intent(this, LeaveActivity::class.java)
            intent.putExtra("class_code", classCode)
            intent.putExtra("lesson_date", lessonDate)
            startActivity(intent)
        }

        // Sửa đơn: mở lại màn hình xin nghỉ, gửi kèm lý do và ảnh cũ để điền sẵn
        findViewById<View>(R.id.leave_edit_button).setOnClickListener {
            val current = lesson
            if (current != null) {
                val intent = Intent(this, LeaveActivity::class.java)
                intent.putExtra("class_code", classCode)
                intent.putExtra("lesson_date", lessonDate)
                intent.putExtra("edit", true)
                intent.putExtra("reason", current.leaveReason)
                intent.putExtra("evidence_url", current.leaveEvidenceUrl)
                startActivity(intent)
            }
        }

        // Hủy đơn: hỏi lại cho chắc rồi mới hủy
        findViewById<View>(R.id.leave_cancel_button).setOnClickListener {
            AlertDialog.Builder(this)
                .setTitle("Hủy xin nghỉ")
                .setMessage("Bạn có chắc muốn hủy đơn xin nghỉ buổi học này? Khi đi học bạn sẽ check-in như bình thường.")
                .setPositiveButton("Hủy đơn") { _, _ -> cancelLeave() }
                .setNegativeButton("Không", null)
                .show()
        }
    }

    private fun cancelLeave() {
        thread {
            try {
                val loaded = Api.cancelLeave(classCode, lessonDate)
                runOnUiThread {
                    Toast.makeText(this, "Đã hủy đơn xin nghỉ", Toast.LENGTH_SHORT).show()
                    lesson = loaded
                    showLesson(loaded)
                }
            } catch (e: Exception) {
                runOnUiThread { showError(this, e) }
            }
        }
    }

    override fun onResume() {
        super.onResume()
        loadLesson()
        startTicking()
    }

    override fun onPause() {
        super.onPause()
        handler.removeCallbacksAndMessages(null)
    }

    // Mỗi giây cập nhật 2 ô check-in / check-out, trạng thái và các nút xin nghỉ
    private fun startTicking() {
        handler.removeCallbacksAndMessages(null)
        handler.postDelayed({
            updateLiveStatus(lesson)
            startTicking()
        }, 1000)
    }

    private fun loadLesson() {
        thread {
            try {
                val loaded = Api.getLesson(classCode, lessonDate)
                runOnUiThread {
                    lesson = loaded
                    showLesson(loaded)
                }
            } catch (e: Exception) {
                runOnUiThread { showError(this, e) }
            }
        }
    }

    private fun showLesson(lesson: Lesson) {
        // Thông tin buổi học (xóa các dòng cũ, giữ dòng tiêu đề ở vị trí 0)
        findViewById<TextView>(R.id.lesson_title).text = lesson.classCode + " - " + lesson.courseName
        val infoBox = findViewById<LinearLayout>(R.id.info_box)
        infoBox.removeViews(1, infoBox.childCount - 1)
        addInfoRow(this, infoBox, "Ngày học", formatDateWithWeekday(lesson.lessonDate) + " (tuần " + lesson.week + ")")
        addInfoRow(this, infoBox, "Thời gian", periodText(lesson.startTime, lesson.endTime))
        addInfoRow(this, infoBox, "Phòng học", lesson.roomCode)
        addInfoRow(this, infoBox, "Mã học phần", lesson.courseCode + " (" + lesson.classType + ")")
        addInfoRow(this, infoBox, "Giảng viên", lesson.instructorName)

        // Kết quả điểm danh
        val now = Clock.now()
        val status = effectiveStatus(lesson, now)
        val rows = findViewById<LinearLayout>(R.id.result_rows)
        rows.removeAllViews()
        if (lesson.checkInTime != null) {
            addInfoRow(this, rows, "Giờ check-in", formatDateTime(lesson.checkInTime))
        } else if (status != "EXCUSED" && now > lesson.checkinCloseAt) {
            addInfoRow(this, rows, "Giờ check-in", "Không thực hiện")
        }
        if (lesson.checkOutTime != null) {
            addInfoRow(this, rows, "Giờ check-out", formatDateTime(lesson.checkOutTime))
        } else if (status != "EXCUSED" && (now > lesson.checkoutCloseAt || (lesson.checkInTime == null && now > lesson.checkinCloseAt))) {
            addInfoRow(this, rows, "Giờ check-out", "Không thực hiện")
        }
        if (lesson.leaveReason != null) {
            addInfoRow(this, rows, "Lý do xin nghỉ", lesson.leaveReason)
        }
        val evidenceLink = findViewById<TextView>(R.id.evidence_link)
        val evidenceUrl = lesson.leaveEvidenceUrl
        if (!evidenceUrl.isNullOrBlank()) {
            evidenceLink.visibility = View.VISIBLE
            evidenceLink.paintFlags = evidenceLink.paintFlags or Paint.UNDERLINE_TEXT_FLAG
            evidenceLink.setOnClickListener {
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(evidenceUrl)))
                } catch (e: Exception) {
                    Toast.makeText(this, "Không mở được đường link này", Toast.LENGTH_SHORT).show()
                }
            }
        } else {
            evidenceLink.visibility = View.GONE
        }

        // 2 ô check-in / check-out, trạng thái và các nút xin nghỉ
        updateLiveStatus(lesson)
    }

    // Cập nhật phần phụ thuộc thời gian: trạng thái điểm danh, 2 ô check-in/out và nút xin nghỉ
    private fun updateLiveStatus(current: Lesson?) {
        updateTiles(this, current)
        if (current == null) {
            return
        }
        val now = Clock.now()
        showStatus(findViewById(R.id.status_text), effectiveStatus(current, now))

        // Trước giờ vào học:
        //   - chưa có kết quả điểm danh -> hiện nút "Xin nghỉ có phép"
        //   - đã xin nghỉ               -> hiện 2 nút "Sửa đơn" và "Hủy xin nghỉ"
        val beforeStart = now < current.startAt
        val leaveButton = findViewById<View>(R.id.leave_button)
        val leaveActions = findViewById<View>(R.id.leave_actions)
        if (beforeStart && current.status == null) {
            leaveButton.visibility = View.VISIBLE
        } else {
            leaveButton.visibility = View.GONE
        }
        if (beforeStart && current.status == "EXCUSED") {
            leaveActions.visibility = View.VISIBLE
        } else {
            leaveActions.visibility = View.GONE
        }
    }
}

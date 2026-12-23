package com.hustattend.app

import android.os.Bundle
import android.util.Patterns
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import java.time.LocalDate
import kotlin.concurrent.thread

/**
 * XIN NGHỈ CÓ PHÉP 1 BUỔI HỌC: nhập lý do và đường link minh chứng (Google Drive, OneDrive... nếu có).
 *
 * Màn hình này dùng cho 2 việc:
 *   - Gửi đơn mới  (mở từ nút "Xin nghỉ có phép")
 *   - Sửa đơn cũ   (mở từ nút "Sửa đơn", Intent có thêm "edit" = true, lý do cũ và link cũ để điền sẵn)
 */
class LeaveActivity : AppCompatActivity() {

    private var classCode = ""
    private var lessonDate = ""
    private var isEdit = false // true = đang sửa đơn đã gửi

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_leave)
        setupSystemBars(this)

        classCode = intent.getStringExtra("class_code")!!
        lessonDate = intent.getStringExtra("lesson_date")!!
        isEdit = intent.getBooleanExtra("edit", false)
        findViewById<TextView>(R.id.lesson_text).text =
            "Lớp " + classCode + " - " + formatDateWithWeekday(LocalDate.parse(lessonDate))

        if (isEdit) {
            setupTopBar(this, "Sửa đơn xin nghỉ")
            findViewById<Button>(R.id.send_button).text = "Lưu thay đổi"
            findViewById<EditText>(R.id.reason_input).setText(intent.getStringExtra("reason"))
            findViewById<EditText>(R.id.evidence_input).setText(intent.getStringExtra("evidence_url") ?: "")
        } else {
            setupTopBar(this, "Xin nghỉ có phép")
        }

        findViewById<Button>(R.id.send_button).setOnClickListener {
            sendRequest()
        }
    }

    private fun sendRequest() {
        val reason = findViewById<EditText>(R.id.reason_input).text.toString().trim()
        if (reason.isEmpty()) {
            Toast.makeText(this, "Hãy nhập lý do xin nghỉ", Toast.LENGTH_SHORT).show()
            return
        }

        val rawUrl = findViewById<EditText>(R.id.evidence_input).text.toString().trim()
        var evidenceUrl: String? = null
        if (rawUrl.isNotEmpty()) {
            // Nếu dán link thiếu https:// thì tự thêm vào để mở được bằng trình duyệt
            val normalized = if (rawUrl.contains("://")) rawUrl else "https://" + rawUrl
            val isHttp = normalized.startsWith("http://") || normalized.startsWith("https://")
            if (!isHttp || !Patterns.WEB_URL.matcher(normalized).matches()) {
                Toast.makeText(this, "Đường link minh chứng không hợp lệ", Toast.LENGTH_LONG).show()
                return
            }
            evidenceUrl = normalized
        }

        val sendButton = findViewById<Button>(R.id.send_button)
        val progress = findViewById<ProgressBar>(R.id.progress)
        sendButton.isEnabled = false
        progress.visibility = View.VISIBLE

        thread {
            try {
                var message = ""
                if (isEdit) {
                    Api.updateLeave(classCode, lessonDate, reason, evidenceUrl)
                    message = "Đã lưu đơn xin nghỉ"
                } else {
                    Api.requestLeave(classCode, lessonDate, reason, evidenceUrl)
                    cancelLessonAlarms(this, classCode, lessonDate)
                    message = "Đã gửi đơn xin nghỉ"
                }
                runOnUiThread {
                    Toast.makeText(this, message, Toast.LENGTH_LONG).show()
                    finish() // quay lại màn hình buổi học, màn hình đó tự tải lại kết quả
                }
            } catch (e: Exception) {
                runOnUiThread {
                    sendButton.isEnabled = true
                    progress.visibility = View.GONE
                    showError(this, e)
                }
            }
        }
    }
}

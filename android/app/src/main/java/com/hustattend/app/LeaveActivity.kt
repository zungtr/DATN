package com.hustattend.app

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Bundle
import android.util.Base64
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import java.io.ByteArrayOutputStream
import java.time.LocalDate
import kotlin.concurrent.thread

/**
 * XIN NGHỈ CÓ PHÉP 1 BUỔI HỌC: nhập lý do, chọn ảnh minh chứng (nếu có), gửi lên máy chủ.
 * Ảnh minh chứng được thu nhỏ, nén thành JPG rồi đổi thành chuỗi chữ (base64) để gửi chung trong JSON.
 *
 * Màn hình này dùng cho 2 việc:
 *   - Gửi đơn mới  (mở từ nút "Xin nghỉ có phép")
 *   - Sửa đơn cũ   (mở từ nút "Sửa đơn xin nghỉ", Intent có thêm "edit" = true, lý do cũ và ảnh cũ)
 *     Khi sửa: không chọn ảnh mới thì máy chủ giữ ảnh cũ.
 */
class LeaveActivity : AppCompatActivity() {

    private var classCode = ""
    private var lessonDate = ""
    private var evidenceBase64: String? = null // ảnh minh chứng dạng base64, null = chưa chọn ảnh
    private var isEdit = false // true = đang sửa đơn đã gửi

    // Mở trình chọn ảnh của Android. Chọn xong thì Android gọi lại hàm trong { }, uri là "địa chỉ" của ảnh.
    private val pickImage = registerForActivityResult(ActivityResultContracts.PickVisualMedia()) { uri ->
        if (uri != null) {
            onImagePicked(uri)
        }
    }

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
            // Điền sẵn lý do cũ và hiện ảnh cũ (nếu có)
            findViewById<EditText>(R.id.reason_input).setText(intent.getStringExtra("reason"))
            val oldImageUrl = intent.getStringExtra("evidence_url")
            if (oldImageUrl != null) {
                val preview = findViewById<ImageView>(R.id.evidence_preview)
                preview.visibility = View.VISIBLE
                loadImage(this, oldImageUrl, preview)
                findViewById<Button>(R.id.pick_image_button).text = "Chọn ảnh khác"
            }
        } else {
            setupTopBar(this, "Xin nghỉ có phép")
        }

        findViewById<Button>(R.id.pick_image_button).setOnClickListener {
            val request = PickVisualMediaRequest.Builder()
                .setMediaType(ActivityResultContracts.PickVisualMedia.ImageOnly)
                .build()
            pickImage.launch(request)
        }

        findViewById<Button>(R.id.send_button).setOnClickListener {
            sendRequest()
        }
    }

    // Xử lý ảnh vừa chọn. Ảnh điện thoại thường rất lớn (vài MB), đọc và nén mất 1-2 giây,
    // nên làm ở luồng phụ (thread) để màn hình không bị đứng, xong mới quay về luồng giao diện.
    private fun onImagePicked(uri: Uri) {
        thread {
            // Đọc ảnh gốc
            val input = contentResolver.openInputStream(uri)
            val original = BitmapFactory.decodeStream(input)
            input?.close()

            if (original == null) {
                runOnUiThread {
                    Toast.makeText(this, "Không đọc được ảnh", Toast.LENGTH_SHORT).show()
                }
            } else {
                // Thu nhỏ để cạnh dài nhất không quá 1280 điểm ảnh (gửi lên cho nhanh)
                var image = original
                val longestSide = maxOf(original.width, original.height)
                if (longestSide > 1280) {
                    val scale = 1280f / longestSide
                    image = Bitmap.createScaledBitmap(original, (original.width * scale).toInt(), (original.height * scale).toInt(), true)
                }

                // Nén thành JPG chất lượng 80%, rồi đổi các byte của file thành chuỗi chữ base64
                val output = ByteArrayOutputStream()
                image.compress(Bitmap.CompressFormat.JPEG, 80, output)
                val base64 = Base64.encodeToString(output.toByteArray(), Base64.NO_WRAP)

                runOnUiThread {
                    evidenceBase64 = base64
                    val preview = findViewById<ImageView>(R.id.evidence_preview)
                    preview.setImageBitmap(image)
                    preview.visibility = View.VISIBLE
                }
            }
        }
    }

    private fun sendRequest() {
        val reason = findViewById<EditText>(R.id.reason_input).text.toString().trim()
        if (reason.isEmpty()) {
            Toast.makeText(this, "Hãy nhập lý do xin nghỉ", Toast.LENGTH_SHORT).show()
            return
        }

        val sendButton = findViewById<Button>(R.id.send_button)
        val progress = findViewById<ProgressBar>(R.id.progress)
        sendButton.isEnabled = false
        progress.visibility = View.VISIBLE

        thread {
            try {
                var message = ""
                if (isEdit) {
                    Api.updateLeave(classCode, lessonDate, reason, evidenceBase64)
                    message = "Đã lưu đơn xin nghỉ"
                } else {
                    Api.requestLeave(classCode, lessonDate, reason, evidenceBase64)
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

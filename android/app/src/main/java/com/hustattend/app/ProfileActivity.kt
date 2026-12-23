package com.hustattend.app

import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView
import androidx.appcompat.app.AppCompatActivity
import kotlin.concurrent.thread

/**
 * THÔNG TIN CÁ NHÂN (chỉ xem, không sửa vì đây là dữ liệu gốc của trường) và nút đăng xuất.
 */
class ProfileActivity : AppCompatActivity() {

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_profile)
        setupSystemBars(this)
        setupTopBar(this, "Thông tin cá nhân")
        setupBottomBar(this, "profile")

        findViewById<Button>(R.id.logout_button).setOnClickListener {
            cancelAllAlarms(this)
            Api.logout()
            val intent = Intent(this, LoginActivity::class.java)
            intent.flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK
            startActivity(intent)
        }

        thread {
            try {
                val student = Api.getMe()
                runOnUiThread { showStudent(student) }
            } catch (e: Exception) {
                runOnUiThread { showError(this, e) }
            }
        }
    }

    private fun showStudent(student: Student) {
        findViewById<TextView>(R.id.full_name).text = student.fullName
        findViewById<TextView>(R.id.student_code_text).text = "MSSV: " + student.studentCode
        loadImage(this, student.photoUrl, findViewById<ImageView>(R.id.avatar))

        val box = findViewById<LinearLayout>(R.id.info_box)
        box.removeAllViews()
        addInfoRow(this, box, "Email trường cấp", student.schoolEmail)
        addInfoRow(this, box, "Số điện thoại", student.phone)
        addInfoRow(this, box, "Ngày sinh", formatDate(student.dateOfBirth))
        addInfoRow(this, box, "Giới tính", student.gender)
        addInfoRow(this, box, "Email cá nhân", student.personalEmail ?: "Chưa có") // ?: = nếu null thì dùng giá trị bên phải
        addInfoRow(this, box, "Đơn vị đào tạo", student.trainingUnit)
        addInfoRow(this, box, "Hệ đào tạo", student.educationProgram)
        addInfoRow(this, box, "Ngành", student.major)
        addInfoRow(this, box, "Lớp đào tạo", student.trainingClass)
        addInfoRow(this, box, "Khóa", student.cohort)

        var faceText = "Chưa có (liên hệ phòng đào tạo)"
        if (student.faceVector != null) {
            faceText = "Đã có"
        }
        addInfoRow(this, box, "Dữ liệu khuôn mặt gốc", faceText)
    }
}

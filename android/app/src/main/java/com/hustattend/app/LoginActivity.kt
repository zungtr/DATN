package com.hustattend.app

import android.content.Intent
import android.os.Bundle
import android.text.method.HideReturnsTransformationMethod
import android.text.method.PasswordTransformationMethod
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.appcompat.app.AppCompatActivity
import kotlin.concurrent.thread

/**
 * MÀN HÌNH ĐĂNG NHẬP: mã số sinh viên + mật khẩu (mặc định là số CCCD 12 chữ số).
 * Đây là màn hình mở đầu tiên (xem AndroidManifest.xml). Nếu đã đăng nhập từ trước thì vào thẳng trang chủ.
 */
class LoginActivity : AppCompatActivity() {

    // onCreate: Android gọi hàm này khi tạo màn hình. Mọi việc chuẩn bị giao diện đặt ở đây.
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        if (Api.isLoggedIn()) {
            openHome()
            return
        }

        setContentView(R.layout.activity_login) // vẽ giao diện từ file res/layout/activity_login.xml
        setupSystemBars(this)

        // Lấy các ô trên giao diện theo id đã đặt trong file XML
        val usernameInput = findViewById<EditText>(R.id.username_input)
        val passwordInput = findViewById<EditText>(R.id.password_input)
        val togglePassword = findViewById<TextView>(R.id.toggle_password)
        val loginButton = findViewById<Button>(R.id.login_button)
        val progress = findViewById<ProgressBar>(R.id.progress)

        // Bấm chữ "Hiện" / "Ẩn" để bật/tắt hiển thị mật khẩu
        var showPassword = false
        togglePassword.setOnClickListener {
            showPassword = !showPassword
            if (showPassword) {
                passwordInput.transformationMethod = HideReturnsTransformationMethod.getInstance()
                togglePassword.text = "Ẩn"
            } else {
                passwordInput.transformationMethod = PasswordTransformationMethod.getInstance()
                togglePassword.text = "Hiện"
            }
            passwordInput.setSelection(passwordInput.text.length)
        }

        // Bấm nút "Đăng nhập"
        loginButton.setOnClickListener {
            val username = usernameInput.text.toString().trim()
            val password = passwordInput.text.toString()

            if (username.isEmpty() || password.isEmpty()) {
                Toast.makeText(this, "Hãy nhập mã số sinh viên và mật khẩu", Toast.LENGTH_SHORT).show()
            } else {
                loginButton.isEnabled = false
                progress.visibility = View.VISIBLE

                // Gọi API phải chạy ở luồng phụ (thread), không được chạy ở luồng giao diện
                thread {
                    try {
                        Api.login(username, password)
                        // Quay về luồng giao diện để chuyển màn hình
                        runOnUiThread {
                            openHome()
                        }
                    } catch (e: Exception) {
                        runOnUiThread {
                            loginButton.isEnabled = true
                            progress.visibility = View.GONE
                            showError(this, e)
                        }
                    }
                }
            }
        }
    }

    private fun openHome() {
        startActivity(Intent(this, MainActivity::class.java))
        finish() // đóng màn hình đăng nhập, bấm "quay lại" ở trang chủ sẽ thoát app chứ không về đây
    }
}

package com.hustattend.app

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.location.Location
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.view.View
import android.view.inputmethod.InputMethodManager
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.TextView
import androidx.activity.result.IntentSenderRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import androidx.camera.core.CameraSelector
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.core.content.ContextCompat
import com.google.android.gms.common.api.ResolvableApiException
import com.google.android.gms.location.LocationRequest
import com.google.android.gms.location.LocationServices
import com.google.android.gms.location.LocationSettingsRequest
import com.google.android.gms.location.Priority
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import kotlin.concurrent.thread

/**
 * MÀN HÌNH CHECK-IN / CHECK-OUT
 *
 * Check-in  (3 bước): nhập MSSV -> xác thực khuôn mặt -> kiểm tra vị trí GPS -> xong
 * Check-out (4 bước): quét mã QR -> nhập MSSV -> xác thực khuôn mặt -> kiểm tra vị trí GPS -> xong
 *
 * Mỗi bước là 1 khối (panel) trong activity_attendance.xml, hàm showStep(...) chỉ hiện đúng 1 khối.
 * Bước 2 (khuôn mặt) khớp thì hiện kết quả và nút "Tiếp tục"; bấm "Tiếp tục" sẽ tắt camera rồi sang bước 3 (vị trí). Bấm "Hoàn tất điểm danh" ở bước 3 mới gửi lên máy chủ.
 * Kết quả của từng bước được nhớ trong các biến bên dưới, đến bước cuối mới gửi tất cả lên máy chủ.
 * Máy chủ kiểm tra lại mọi thứ 1 lần nữa (khung giờ, MSSV, khoảng cách, độ giống khuôn mặt, vé QR).
 */
class AttendanceActivity : AppCompatActivity() {

    // Thông tin màn hình trước gửi sang
    private var mode = MODE_CHECK_IN // MODE_CHECK_IN hoặc MODE_CHECK_OUT
    private var classCode = ""
    private var lessonDate = "" // dạng "2026-12-07"

    // Dữ liệu tải từ máy chủ
    private var student: Student? = null
    private var lesson: Lesson? = null

    // Kết quả từng bước
    private var ticket = "" // bước quét QR: "vé check-out" máy chủ cấp
    private var enteredCode = "" // bước 1: MSSV đã nhập
    private var faceScore = 0f // bước 2: độ giống khuôn mặt
    private var latitude = 0.0 // bước 3: vị trí
    private var longitude = 0.0

    private var faceRecognizer: FaceRecognizer? = null
    private var cameraProvider: ProcessCameraProvider? = null
    private var totalSteps = 3 // check-in 3 bước, check-out 4 bước

    // Xin quyền vị trí. Android hiện hộp thoại hỏi người dùng, chọn xong thì gọi lại hàm trong { }.
    // Phải xin cả 2 quyền cùng lúc; người dùng chọn "Chính xác" thì mới có quyền FINE.
    private val askLocationPermission =
        registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { result ->
            if (result[Manifest.permission.ACCESS_FINE_LOCATION] == true) {
                checkGpsIsOn()
            } else {
                showStepError("Hãy cho phép app dùng vị trí CHÍNH XÁC để điểm danh")
            }
        }

    // Hộp thoại "Bật vị trí" của Google. Người dùng bấm "OK" thì resultCode = RESULT_OK.
    private val askToTurnOnGps =
        registerForActivityResult(ActivityResultContracts.StartIntentSenderForResult()) { result ->
            if (result.resultCode == Activity.RESULT_OK) {
                getLocation() // vừa bật vị trí xong
            } else {
                showGpsRequiredDialog() // từ chối -> hiện lại yêu cầu bật vị trí
            }
        }

    // Mở trang Cài đặt vị trí của điện thoại (dùng khi máy không hiện được hộp thoại của Google).
    // Quay lại app thì kiểm tra lại xem đã bật chưa.
    private val openGpsSettings =
        registerForActivityResult(ActivityResultContracts.StartActivityForResult()) {
            checkGpsIsOn()
        }

    // Xin quyền camera
    private val askCameraPermission =
        registerForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
            if (granted) {
                startCamera()
            } else {
                showStepError("Hãy cho phép app dùng camera để xác thực khuôn mặt")
            }
        }

    // Mở màn hình quét QR (thư viện ZXing). Quét xong thì gọi lại hàm trong { }.
    // result.contents = chuỗi trong mã QR, null nếu người dùng bấm quay lại.
    private val qrScanner =
        registerForActivityResult(ScanContract()) { result ->
            if (result.contents == null) {
                showStepError("Chưa quét được mã QR, hãy thử lại")
            } else {
                verifyQr(result.contents)
            }
        }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_attendance)
        setupSystemBars(this)

        mode = intent.getStringExtra("mode")!!
        classCode = intent.getStringExtra("class_code")!!
        lessonDate = intent.getStringExtra("lesson_date")!!
        if (mode == MODE_CHECK_IN) {
            setupTopBar(this, "Check-in")
            totalSteps = 3
        } else {
            setupTopBar(this, "Check-out")
            totalSteps = 4
        }

        // Nạp mô hình nhận diện khuôn mặt ngay từ đầu (mất khoảng nửa giây)
        faceRecognizer = FaceRecognizer(this)

        // Gắn việc cho các nút của từng bước
        findViewById<Button>(R.id.qr_scan_button).setOnClickListener { scanQr() }
        findViewById<Button>(R.id.code_button).setOnClickListener { checkStudentCode() }
        findViewById<Button>(R.id.location_retry_button).setOnClickListener { askForLocation() }
        findViewById<Button>(R.id.location_next_button).setOnClickListener { sendResult() }
        findViewById<Button>(R.id.capture_button).setOnClickListener { captureFace() }
        findViewById<Button>(R.id.face_next_button).setOnClickListener { goToLocationStep() }
        findViewById<Button>(R.id.home_button).setOnClickListener {
            val intent = Intent(this, MainActivity::class.java)
            intent.flags = Intent.FLAG_ACTIVITY_CLEAR_TOP or Intent.FLAG_ACTIVITY_SINGLE_TOP
            startActivity(intent)
            finish()
        }

        loadData()
    }

    override fun onDestroy() {
        super.onDestroy()
        faceRecognizer?.close() // ?. = chỉ gọi khi khác null
    }

    // =====================================================================
    // HIỆN TỪNG BƯỚC
    // =====================================================================
    // Ẩn tất cả các khối, chỉ hiện khối panelId, đổi tiêu đề bước, xóa lỗi cũ
    private fun showStep(panelId: Int, title: String) {
        val panels = arrayOf(R.id.panel_loading, R.id.panel_qr, R.id.panel_code,
            R.id.panel_face, R.id.panel_location, R.id.panel_done)
        for (id in panels) {
            findViewById<View>(id).visibility = View.GONE
        }
        findViewById<View>(panelId).visibility = View.VISIBLE
        findViewById<TextView>(R.id.step_title).text = title
        findViewById<View>(R.id.error_text).visibility = View.GONE
    }

    private fun showStepError(message: String) {
        val errorText = findViewById<TextView>(R.id.error_text)
        errorText.text = message
        errorText.visibility = View.VISIBLE
    }

    // Số thứ tự bước: check-out có thêm bước quét QR ở đầu nên các bước sau lùi xuống 1
    private fun stepNumber(stepOfCheckIn: Int): String {
        var number = stepOfCheckIn
        if (mode == MODE_CHECK_OUT) {
            number = stepOfCheckIn + 1
        }
        return "Bước $number/$totalSteps: "
    }

    // =====================================================================
    // TẢI DỮ LIỆU: hồ sơ (có vector khuôn mặt gốc) và buổi học (có tọa độ phòng học)
    // =====================================================================
    private fun loadData() {
        showStep(R.id.panel_loading, "Đang tải dữ liệu...")
        thread {
            try {
                val loadedStudent = Api.getMe()
                val loadedLesson = Api.getLesson(classCode, lessonDate)
                runOnUiThread {
                    student = loadedStudent
                    lesson = loadedLesson
                    findViewById<TextView>(R.id.lesson_text).text =
                        loadedLesson.classCode + " - " + loadedLesson.courseName + "\n" +
                            loadedLesson.startTime + " - " + loadedLesson.endTime + " · Phòng " + loadedLesson.roomCode

                    if (loadedStudent.faceVector == null) {
                        findViewById<TextView>(R.id.step_title).text = "Không điểm danh được"
                        showStepError("Chưa có dữ liệu khuôn mặt gốc của bạn, hãy liên hệ phòng đào tạo")
                    } else if (mode == MODE_CHECK_OUT) {
                        showStep(R.id.panel_qr, "Bước 1/4: Quét mã QR")
                    } else {
                        showCodeStep()
                    }
                }
            } catch (e: Exception) {
                runOnUiThread { showError(this, e) }
            }
        }
    }

    // =====================================================================
    // BƯỚC QUÉT MÃ QR (chỉ có ở check-out)
    // =====================================================================
    private fun scanQr() {
        val options = ScanOptions()
        options.setDesiredBarcodeFormats(ScanOptions.QR_CODE) // chỉ đọc mã QR
        options.setPrompt("Đưa mã QR vào giữa khung để check-out") // dòng chữ hiện trên màn hình quét
        options.setBeepEnabled(false)
        options.setOrientationLocked(true)
        qrScanner.launch(options)
    }

    private fun verifyQr(code: String) {
        showStep(R.id.panel_loading, "Đang kiểm tra mã QR...")
        thread {
            try {
                val receivedTicket = Api.verifyQr(classCode, lessonDate, code)
                runOnUiThread {
                    ticket = receivedTicket // nhớ vé lại để gửi kèm ở bước cuối
                    showCodeStep()
                }
            } catch (e: Exception) {
                runOnUiThread {
                    showStep(R.id.panel_qr, "Bước 1/4: Quét mã QR")
                    showStepError(e.message ?: "Mã QR không hợp lệ")
                }
            }
        }
    }

    // =====================================================================
    // BƯỚC 1: NHẬP MÃ SỐ SINH VIÊN
    // =====================================================================
    private fun showCodeStep() {
        showStep(R.id.panel_code, stepNumber(1) + "Nhập mã số sinh viên")
    }

    private fun checkStudentCode() {
        val code = findViewById<EditText>(R.id.code_input).text.toString().trim()
        if (code != student!!.studentCode) {
            showStepError("Mã số sinh viên không đúng với tài khoản đang đăng nhập")
            return
        }
        enteredCode = code
        // Ẩn bàn phím số sau khi nhập xong MSSV để khỏi che khung camera ở bước 2
        val codeInput = findViewById<EditText>(R.id.code_input)
        codeInput.clearFocus()
        getSystemService(InputMethodManager::class.java)?.hideSoftInputFromWindow(codeInput.windowToken, 0)
        showFaceStep()
    }

    // =====================================================================
    // BƯỚC 2: XÁC THỰC KHUÔN MẶT
    // =====================================================================
    private fun showFaceStep() {
        showStep(R.id.panel_face, stepNumber(2) + "Xác thực khuôn mặt")
        val faceText = findViewById<TextView>(R.id.face_text)
        faceText.text = "Nhìn thẳng vào camera, giữ đầu thẳng"
        faceText.setTextColor(ContextCompat.getColor(this, R.color.text_main))
        val captureButton = findViewById<Button>(R.id.capture_button)
        captureButton.visibility = View.VISIBLE
        captureButton.isEnabled = true
        captureButton.text = "Chụp và xác thực"
        findViewById<View>(R.id.face_next_button).visibility = View.GONE
        val granted = ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) ==
            PackageManager.PERMISSION_GRANTED
        if (granted) {
            startCamera()
        } else {
            askCameraPermission.launch(Manifest.permission.CAMERA)
        }
    }

    // Mở camera trước và hiện hình lên khung PreviewView (thư viện CameraX)
    private fun startCamera() {
        val previewView = findViewById<PreviewView>(R.id.preview_view)
        // COMPATIBLE: vẽ hình camera bằng TextureView, để lúc sau lấy được ảnh bằng previewView.bitmap
        previewView.implementationMode = PreviewView.ImplementationMode.COMPATIBLE

        val future = ProcessCameraProvider.getInstance(this)
        future.addListener({
            val provider = future.get()
            val preview = Preview.Builder().build()
            preview.setSurfaceProvider(previewView.surfaceProvider)
            provider.unbindAll()
            // Gắn camera với vòng đời màn hình: màn hình đóng thì camera tự tắt
            provider.bindToLifecycle(this, CameraSelector.DEFAULT_FRONT_CAMERA, preview)
            cameraProvider = provider
        }, ContextCompat.getMainExecutor(this))
    }

    private fun captureFace() {
        // Lấy đúng hình đang hiện trên khung camera làm ảnh chụp
        val photo = findViewById<PreviewView>(R.id.preview_view).bitmap
        if (photo == null) {
            showStepError("Camera chưa sẵn sàng, hãy thử lại")
            return
        }

        val recognizer = faceRecognizer!!
        val faceText = findViewById<TextView>(R.id.face_text)
        val captureButton = findViewById<Button>(R.id.capture_button)
        faceText.text = "Đang xác thực khuôn mặt..."
        faceText.setTextColor(ContextCompat.getColor(this, R.color.text_main))
        captureButton.isEnabled = false
        findViewById<View>(R.id.face_next_button).visibility = View.GONE
        findViewById<View>(R.id.error_text).visibility = View.GONE

        // Bước 1 của nhận diện: tìm khuôn mặt (ML Kit trả kết quả qua hàm trong { })
        recognizer.findFace(photo) { face, error ->
            if (face == null) {
                faceText.text = "Nhìn thẳng vào camera, giữ đầu thẳng"
                captureButton.isEnabled = true
                showStepError(error ?: "Không tìm thấy khuôn mặt")
            } else {
                // Bước 2: cắt khuôn mặt 112 x 112
                val faceImage = recognizer.cropFace(photo, face)
                if (faceImage == null) {
                    faceText.text = "Nhìn thẳng vào camera, giữ đầu thẳng"
                    captureButton.isEnabled = true
                    showStepError("Hãy đưa khuôn mặt vào giữa khung hình, lùi ra xa hơn một chút")
                } else {
                    findViewById<ImageView>(R.id.face_image).setImageBitmap(faceImage)

                    // Bước 3, 4: tính vector và so với vector gốc
                    val currentStudent = student!!
                    val vector = recognizer.getFaceVector(faceImage)
                    val score = recognizer.compare(vector, currentStudent.faceVector!!)
                    val scoreText = "Độ giống: " + String.format("%.2f", score) +
                        " (cần từ " + String.format("%.2f", currentStudent.faceThreshold) + ")"

                    if (score < currentStudent.faceThreshold) {
                        // KHÔNG KHỚP: hiện kết quả, cho chụp lại
                        faceText.text = "✗ Khuôn mặt KHÔNG khớp\n" + scoreText
                        faceText.setTextColor(ContextCompat.getColor(this, R.color.red))
                        captureButton.isEnabled = true
                        captureButton.text = "Chụp lại"
                        showStepError("Khuôn mặt không khớp với dữ liệu gốc, hãy thử lại")
                    } else {
                        // KHỚP: giữ kết quả trên màn hình, chờ sinh viên bấm "Tiếp tục"
                        faceScore = score
                        faceText.text = "✓ Khuôn mặt khớp\n" + scoreText
                        faceText.setTextColor(ContextCompat.getColor(this, R.color.green))
                        captureButton.isEnabled = true
                        captureButton.text = "Chụp lại"
                        findViewById<View>(R.id.face_next_button).visibility = View.VISIBLE
                    }
                }
            }
        }
    }

    // Bấm "Tiếp tục" sau khi khuôn mặt khớp: tắt camera rồi sang bước 3
    private fun goToLocationStep() {
        cameraProvider?.unbindAll()
        showLocationStep()
    }

    // =====================================================================
    // BƯỚC 3: KIỂM TRA VỊ TRÍ GPS
    // =====================================================================
    // Hiện khung vị trí và bắt đầu xin quyền / bật GPS / lấy tọa độ
    private fun showLocationStep() {
        showStep(R.id.panel_location, stepNumber(3) + "Kiểm tra vị trí")
        askForLocation()
    }

    private fun askForLocation() {
        findViewById<View>(R.id.location_next_button).visibility = View.GONE
        findViewById<View>(R.id.error_text).visibility = View.GONE

        val granted = ContextCompat.checkSelfPermission(this, Manifest.permission.ACCESS_FINE_LOCATION) ==
            PackageManager.PERMISSION_GRANTED
        if (granted) {
            checkGpsIsOn()
        } else {
            askLocationPermission.launch(
                arrayOf(Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION)
            )
        }
    }

    // Có quyền vị trí rồi nhưng nút "Vị trí" của điện thoại có thể đang TẮT.
    // Hỏi dịch vụ vị trí của Google: đã bật chưa? Bật rồi thì lấy vị trí, chưa bật thì hiện hộp thoại bật vị trí.
    private fun checkGpsIsOn() {
        val locationRequest = LocationRequest.Builder(Priority.PRIORITY_HIGH_ACCURACY, 1000).build()
        val settingsRequest = LocationSettingsRequest.Builder()
            .addLocationRequest(locationRequest)
            .setAlwaysShow(true) // luôn hiện hộp thoại, không có lựa chọn "Không bao giờ hỏi lại"
            .build()

        LocationServices.getSettingsClient(this)
            .checkLocationSettings(settingsRequest)
            .addOnSuccessListener {
                getLocation() // vị trí đang bật
            }
            .addOnFailureListener { error ->
                if (error is ResolvableApiException) {
                    // Vị trí đang tắt, Google có sẵn hộp thoại để bật bằng 1 nút bấm
                    askToTurnOnGps.launch(IntentSenderRequest.Builder(error.resolution).build())
                } else {
                    // Máy không hiện được hộp thoại đó: mở thẳng trang Cài đặt vị trí
                    openGpsSettings.launch(Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS))
                }
            }
    }

    // Popup yêu cầu bật vị trí: có nút "Bật vị trí" để mở lại hộp thoại, hoặc "Hủy" để thoát màn hình điểm danh.
    private fun showGpsRequiredDialog() {
        AlertDialog.Builder(this)
            .setTitle("Cần bật vị trí")
            .setMessage("Bạn phải bật vị trí của điện thoại để kiểm tra bạn có đang ở phòng học hay không.")
            .setCancelable(false)
            .setPositiveButton("Bật vị trí") { _, _ -> checkGpsIsOn() }
            .setNegativeButton("Hủy") { _, _ -> finish() }
            .show()
    }

    @SuppressLint("MissingPermission") // hàm này chỉ được gọi sau khi đã có quyền vị trí
    private fun getLocation() {
        val locationText = findViewById<TextView>(R.id.location_text)
        locationText.text = "Đang lấy vị trí..."

        // Lấy vị trí hiện tại, độ chính xác cao (dùng GPS)
        val client = LocationServices.getFusedLocationProviderClient(this)
        client.getCurrentLocation(Priority.PRIORITY_HIGH_ACCURACY, null)
            .addOnSuccessListener { location ->
                if (location == null) {
                    locationText.text = "Không lấy được vị trí"
                    showStepError("Hãy bật định vị (GPS) rồi bấm \"Lấy lại vị trí\"")
                } else {
                    checkLocation(location)
                }
            }
            .addOnFailureListener { error ->
                locationText.text = "Không lấy được vị trí"
                showStepError(error.message ?: "Lỗi định vị")
            }
    }

    private fun checkLocation(location: Location) {
        val currentLesson = lesson!!
        val locationText = findViewById<TextView>(R.id.location_text)

        // Chặn vị trí giả (do app "Fake GPS" tạo ra)
        var isFake = location.isFromMockProvider
        if (Build.VERSION.SDK_INT >= 31) {
            isFake = location.isMock
        }
        if (isFake) {
            locationText.text = "Phát hiện vị trí giả"
            showStepError("Hãy tắt các app giả lập vị trí rồi thử lại")
            return
        }

        // Khoảng cách (mét) từ chỗ đang đứng tới phòng học. Android có sẵn hàm tính.
        val result = FloatArray(1)
        Location.distanceBetween(location.latitude, location.longitude,
            currentLesson.roomLatitude, currentLesson.roomLongitude, result)
        val distance = result[0].toInt()

        locationText.text = "Bạn đang cách phòng " + currentLesson.roomCode + " khoảng " + distance +
            " m\n(cho phép " + currentLesson.roomRadiusM + " m)"
        if (distance > currentLesson.roomRadiusM) {
            showStepError("Bạn đang ở quá xa phòng học")
            return
        }

        latitude = location.latitude
        longitude = location.longitude
        val nextButton = findViewById<Button>(R.id.location_next_button)
        nextButton.visibility = View.VISIBLE
        nextButton.isEnabled = true
    }

    // =====================================================================
    // BƯỚC CUỐI: GỬI KẾT QUẢ LÊN MÁY CHỦ
    // =====================================================================
    // Gửi đủ MSSV, độ giống khuôn mặt, tọa độ GPS (và vé QR nếu check-out) lên máy chủ
    private fun sendResult() {
        val nextButton = findViewById<Button>(R.id.location_next_button)
        nextButton.isEnabled = false
        findViewById<View>(R.id.error_text).visibility = View.GONE
        thread {
            try {
                val updatedLesson: Lesson
                if (mode == MODE_CHECK_IN) {
                    updatedLesson = Api.checkIn(classCode, lessonDate, enteredCode, latitude, longitude, faceScore)
                } else {
                    updatedLesson = Api.checkOut(classCode, lessonDate, enteredCode, latitude, longitude, faceScore, ticket)
                }
                runOnUiThread { showDone(updatedLesson) }
            } catch (e: Exception) {
                runOnUiThread {
                    nextButton.isEnabled = true
                    showStepError(e.message ?: "Có lỗi xảy ra")
                }
            }
        }
    }

    private fun showDone(updatedLesson: Lesson) {
        cameraProvider?.unbindAll() // tắt camera
        showStep(R.id.panel_done, "Hoàn thành")

        var text: String
        if (mode == MODE_CHECK_IN) {
            text = "Check-in thành công lúc " + formatTime(updatedLesson.checkInTime!!)
        } else {
            text = "Check-out thành công lúc " + formatTime(updatedLesson.checkOutTime!!)
            if (updatedLesson.status == "LATE") {
                text = text + "\nKết quả điểm danh: Đi muộn"
            } else if (updatedLesson.status == "PRESENT") {
                text = text + "\nKết quả điểm danh: Đúng giờ"
            }
        }
        findViewById<TextView>(R.id.done_text).text = text
    }
}

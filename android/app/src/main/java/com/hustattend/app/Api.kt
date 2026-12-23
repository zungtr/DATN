package com.hustattend.app

import android.content.Context
import android.content.SharedPreferences
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

/**
 * GỌI API CỦA BACKEND (danh sách API: backend/app/routers/student_app.py)
 *
 * - Dùng HttpURLConnection có sẵn trong Android và JSONObject để đọc/ghi JSON, không cần thư viện ngoài.
 * - Địa chỉ máy chủ lấy từ Config.SERVER_URL.
 * - Token đăng nhập được lưu trong SharedPreferences (1 file nhỏ trong máy),
 *   tắt app mở lại vẫn còn.
 *
 * LƯU Ý: Android CẤM gọi mạng trên luồng giao diện (main thread) vì sẽ làm treo màn hình.
 * Vì vậy các hàm ở đây phải gọi bên trong thread { ... }, rồi dùng runOnUiThread { ... }
 * để vẽ kết quả lên màn hình. Xem ví dụ trong LoginActivity.kt.
 */

// Lỗi khi gọi API. code = mã HTTP (400, 401, 403...), hoặc 0 nếu không kết nối được máy chủ.
// message = câu báo lỗi tiếng Việt do backend gửi về (trường "detail" trong JSON).
class ApiException(val code: Int, message: String) : Exception(message)

object Api {
    private lateinit var prefs: SharedPreferences

    // Gọi 1 lần khi mở app (App.kt)
    fun init(context: Context) {
        prefs = context.getSharedPreferences("hustattend", Context.MODE_PRIVATE)
    }

    // =====================================================================
    // ĐỊA CHỈ MÁY CHỦ VÀ TOKEN ĐĂNG NHẬP
    // =====================================================================
    fun getServerUrl(): String {
        return Config.SERVER_URL
    }

    fun getToken(): String? {
        return prefs.getString("token", null)
    }

    fun isLoggedIn(): Boolean {
        return getToken() != null
    }

    // Đăng xuất = xóa token đã lưu (giống trang web, backend không cần biết)
    fun logout() {
        prefs.edit().remove("token").apply()
    }

    // =====================================================================
    // GỬI REQUEST
    // =====================================================================
    /**
     * Gửi 1 request tới backend và trả về nội dung backend trả lời (chuỗi JSON).
     * method: "GET", "POST", "PUT" hoặc "DELETE".  path: vd "/api/student/me".  body: nội dung gửi lên (null nếu không có).
     */
    private fun sendRequest(method: String, path: String, body: String?, contentType: String?): String {
        try {
            val connection = URL(getServerUrl() + path).openConnection() as HttpURLConnection
            connection.requestMethod = method
            connection.connectTimeout = 10000 // chờ kết nối tối đa 10 giây
            connection.readTimeout = 30000 // chờ trả lời tối đa 30 giây

            // Gửi kèm token để backend biết ai đang gọi (giống trang web)
            val token = getToken()
            if (token != null) {
                connection.setRequestProperty("Authorization", "Bearer $token")
            }

            // Ghi nội dung gửi lên (nếu có)
            if (body != null) {
                connection.doOutput = true
                connection.setRequestProperty("Content-Type", contentType)
                val output = connection.outputStream
                output.write(body.toByteArray(Charsets.UTF_8))
                output.close()
            }

            // Mã 2xx là thành công, đọc ở inputStream. Các mã khác là lỗi, đọc ở errorStream.
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            var text = ""
            if (stream != null) {
                text = stream.bufferedReader(Charsets.UTF_8).readText()
                stream.close()
            }
            connection.disconnect()

            if (code !in 200..299) {
                throw ApiException(code, readErrorMessage(text, code))
            }
            return text
        } catch (e: IOException) {
            // Không có mạng, sai địa chỉ máy chủ, máy chủ chưa chạy...
            throw ApiException(0, "Không kết nối được máy chủ " + getServerUrl())
        }
    }

    // Backend FastAPI báo lỗi dạng {"detail": "Câu báo lỗi"}. Lấy câu đó ra.
    private fun readErrorMessage(text: String, code: Int): String {
        try {
            val detail = JSONObject(text).opt("detail")
            if (detail is String) {
                return detail
            }
        } catch (e: Exception) {
            // Nội dung không phải JSON: bỏ qua, dùng câu báo lỗi chung ở dưới
        }
        return "Máy chủ báo lỗi (mã $code)"
    }

    private fun getJson(path: String): JSONObject {
        return JSONObject(sendRequest("GET", path, null, null))
    }

    private fun postJson(path: String, body: JSONObject): JSONObject {
        return JSONObject(sendRequest("POST", path, body.toString(), "application/json; charset=utf-8"))
    }

    // Đường dẫn của 1 buổi học, vd "/api/student/lessons/158201/2026-12-07"
    private fun lessonPath(classCode: String, lessonDate: String): String {
        return "/api/student/lessons/$classCode/$lessonDate"
    }

    // =====================================================================
    // CÁC API CỦA APP (mỗi hàm ứng với 1 API trong backend/app/routers/student_app.py)
    // =====================================================================

    // POST /api/student/login: gửi dạng form username=...&password=... (giống trang web), nhận về token
    fun login(username: String, password: String) {
        val form = "username=" + URLEncoder.encode(username, "UTF-8") +
            "&password=" + URLEncoder.encode(password, "UTF-8")
        val text = sendRequest("POST", "/api/student/login", form, "application/x-www-form-urlencoded")
        val token = JSONObject(text).getString("access_token")
        prefs.edit().putString("token", token).apply()
    }

    // GET /api/student/me: hồ sơ sinh viên + vector khuôn mặt gốc
    fun getMe(): Student {
        return parseStudent(getJson("/api/student/me"))
    }

    // GET /api/student/terms: các kỳ học
    fun getTerms(): List<Term> {
        val array = JSONArray(sendRequest("GET", "/api/student/terms", null, null))
        val terms = ArrayList<Term>()
        for (i in 0 until array.length()) {
            terms.add(parseTerm(array.getJSONObject(i)))
        }
        return terms
    }

    // GET /api/student/timetable: các lớp và mọi buổi học của 1 kỳ (termCode = null: kỳ hiện tại)
    fun getTimetable(termCode: String?): Timetable {
        var path = "/api/student/timetable"
        if (termCode != null) {
            path = "$path?term_code=$termCode"
        }
        val json = getJson(path)
        // Chỉnh đồng hồ của app cho khớp với giờ máy chủ (xem Clock trong Utils.kt)
        Clock.syncWithServer(parseMoment(json.getString("server_time")))
        return parseTimetable(json)
    }

    // GET /api/student/lessons/{mã lớp}/{ngày học}: 1 buổi học
    fun getLesson(classCode: String, lessonDate: String): Lesson {
        return parseLesson(getJson(lessonPath(classCode, lessonDate)))
    }

    // POST .../check-in
    fun checkIn(classCode: String, lessonDate: String, studentCode: String,
                latitude: Double, longitude: Double, faceScore: Float): Lesson {
        val body = JSONObject()
        body.put("student_code", studentCode)
        body.put("latitude", latitude)
        body.put("longitude", longitude)
        body.put("face_score", faceScore.toDouble())
        return parseLesson(postJson(lessonPath(classCode, lessonDate) + "/check-in", body))
    }

    // POST .../verify-qr: gửi mã đọc được từ QR, nhận về "vé check-out"
    fun verifyQr(classCode: String, lessonDate: String, code: String): String {
        val body = JSONObject()
        body.put("code", code)
        val result = postJson(lessonPath(classCode, lessonDate) + "/verify-qr", body)
        return result.getString("ticket")
    }

    // POST .../check-out: giống check-in, thêm vé check-out
    fun checkOut(classCode: String, lessonDate: String, studentCode: String,
                 latitude: Double, longitude: Double, faceScore: Float, ticket: String): Lesson {
        val body = JSONObject()
        body.put("student_code", studentCode)
        body.put("latitude", latitude)
        body.put("longitude", longitude)
        body.put("face_score", faceScore.toDouble())
        body.put("ticket", ticket)
        return parseLesson(postJson(lessonPath(classCode, lessonDate) + "/check-out", body))
    }

    // POST .../leave: xin nghỉ có phép. evidenceUrl = đường link minh chứng http/https (null nếu không có)
    fun requestLeave(classCode: String, lessonDate: String, reason: String, evidenceUrl: String?): Lesson {
        val body = JSONObject()
        body.put("reason", reason)
        if (evidenceUrl != null) {
            body.put("evidence_url", evidenceUrl)
        }
        return parseLesson(postJson(lessonPath(classCode, lessonDate) + "/leave", body))
    }

    // Sửa đơn xin nghỉ (PUT): đổi lý do và đường link minh chứng (null thì xóa link).
    fun updateLeave(classCode: String, lessonDate: String, reason: String, evidenceUrl: String?): Lesson {
        val body = JSONObject()
        body.put("reason", reason)
        if (evidenceUrl != null) {
            body.put("evidence_url", evidenceUrl)
        } else {
            body.put("evidence_url", JSONObject.NULL)
        }
        val text = sendRequest("PUT", lessonPath(classCode, lessonDate) + "/leave", body.toString(), "application/json; charset=utf-8")
        return parseLesson(JSONObject(text))
    }

    // Hủy đơn xin nghỉ (DELETE): buổi học trở lại "chưa điểm danh"
    fun cancelLeave(classCode: String, lessonDate: String): Lesson {
        val text = sendRequest("DELETE", lessonPath(classCode, lessonDate) + "/leave", null, null)
        return parseLesson(JSONObject(text))
    }

    // Tải 1 ảnh (ảnh sinh viên, ảnh minh chứng), vd path = "/images/students/20210012.jpg"
    fun downloadImage(path: String): Bitmap? {
        try {
            val connection = URL(getServerUrl() + path).openConnection() as HttpURLConnection
            connection.connectTimeout = 10000
            connection.readTimeout = 30000
            if (connection.responseCode != 200) {
                return null
            }
            val stream = connection.inputStream
            val bitmap = BitmapFactory.decodeStream(stream)
            stream.close()
            connection.disconnect()
            return bitmap
        } catch (e: IOException) {
            return null
        }
    }
}

package com.hustattend.app

import org.json.JSONObject
import java.time.LocalDate
import java.time.OffsetDateTime

/**
 * DỮ LIỆU CỦA APP
 *
 * Mỗi class dưới đây ứng với 1 dạng JSON backend trả về (xem backend/app/schemas.py).
 * Các hàm parse... ở cuối file đổi JSON thành đối tượng Kotlin để dùng cho tiện.
 *
 * Quy ước: mọi THỜI ĐIỂM (giờ vào học, giờ check-in...) đều lưu dạng Long = số mili-giây tính từ
 * 0 giờ ngày 1/1/1970 (giờ quốc tế). So sánh trước / sau chỉ cần dùng dấu < >.
 * Muốn hiện ra màn hình thì dùng formatTime / formatDateTime (Utils.kt).
 */

// Hồ sơ sinh viên (GET /api/student/me)
class Student(
    val studentCode: String,
    val fullName: String,
    val gender: String,
    val dateOfBirth: LocalDate,
    val phone: String,
    val schoolEmail: String,
    val personalEmail: String?, // dấu ? nghĩa là có thể null (không có)
    val trainingUnit: String,
    val educationProgram: String,
    val major: String,
    val trainingClass: String,
    val cohort: String,
    val photoUrl: String?,
    val faceVector: FloatArray?, // vector khuôn mặt gốc 128 số, null = chưa có
    val faceThreshold: Float // độ giống tối thiểu để coi là cùng 1 người
)

// Kỳ học, vd 20261
class Term(
    val code: String,
    val name: String,
    val startDate: LocalDate,
    val endDate: LocalDate,
    val totalWeeks: Int,
    val isCurrent: Boolean
)

// 1 lớp học (lịch cố định hằng tuần)
class ClassInfo(
    val classCode: String,
    val classType: String,
    val courseCode: String,
    val courseName: String,
    val credits: Int,
    val roomCode: String,
    val weekday: Int, // 1 = thứ Hai ... 7 = Chủ nhật
    val startTime: String, // "06:45"
    val endTime: String, // "10:05"
    val instructorName: String,
    val studentCount: Int
)

// 1 buổi học (1 lớp ở 1 ngày cụ thể) + kết quả điểm danh của mình
class Lesson(
    val classCode: String,
    val classType: String,
    val courseCode: String,
    val courseName: String,
    val instructorName: String,
    val roomCode: String,
    val roomLatitude: Double,
    val roomLongitude: Double,
    val roomRadiusM: Int,
    val week: Int,
    val lessonDate: LocalDate,
    val startTime: String,
    val endTime: String,
    val startAt: Long,
    val endAt: Long,
    val checkinOpenAt: Long, // khung giờ check-in
    val checkinCloseAt: Long,
    val checkoutOpenAt: Long, // khung giờ check-out
    val checkoutCloseAt: Long,
    val status: String?, // PRESENT, LATE, ABSENT, EXCUSED, CHECKED_IN hoặc null (chưa có kết quả)
    val checkInTime: Long?,
    val checkOutTime: Long?,
    val leaveReason: String?,
    val leaveEvidenceUrl: String?
)

// Thời khóa biểu 1 kỳ (GET /api/student/timetable)
class Timetable(
    val term: Term?,
    val currentWeek: Int?,
    val classes: List<ClassInfo>,
    val lessons: List<Lesson>
)

// =====================================================================
// CÁC HÀM ĐỌC JSON
// =====================================================================

// Đổi thời điểm dạng chữ của backend, vd "2026-12-07T06:45:00+07:00", thành số mili-giây
fun parseMoment(text: String): Long {
    return OffsetDateTime.parse(text).toInstant().toEpochMilli()
}

// json.getString(...) báo lỗi nếu giá trị là null, nên viết 2 hàm riêng cho các trường có thể null
fun getStringOrNull(json: JSONObject, name: String): String? {
    if (json.isNull(name)) {
        return null
    }
    return json.getString(name)
}

fun getMomentOrNull(json: JSONObject, name: String): Long? {
    if (json.isNull(name)) {
        return null
    }
    return parseMoment(json.getString(name))
}

fun parseStudent(json: JSONObject): Student {
    // Vector khuôn mặt: mảng JSON 128 số -> FloatArray
    var faceVector: FloatArray? = null
    if (!json.isNull("main_vector_image")) {
        val array = json.getJSONArray("main_vector_image")
        val vector = FloatArray(array.length())
        for (i in 0 until array.length()) {
            vector[i] = array.getDouble(i).toFloat()
        }
        faceVector = vector
    }

    return Student(
        studentCode = json.getString("student_code"),
        fullName = json.getString("full_name"),
        gender = json.getString("gender"),
        dateOfBirth = LocalDate.parse(json.getString("date_of_birth")),
        phone = json.getString("phone"),
        schoolEmail = json.getString("school_email"),
        personalEmail = getStringOrNull(json, "personal_email"),
        trainingUnit = json.getString("training_unit"),
        educationProgram = json.getString("education_program"),
        major = json.getString("major"),
        trainingClass = json.getString("training_class"),
        cohort = json.getString("cohort"),
        photoUrl = getStringOrNull(json, "photo_url"),
        faceVector = faceVector,
        faceThreshold = json.getDouble("face_threshold").toFloat()
    )
}

fun parseTerm(json: JSONObject): Term {
    return Term(
        code = json.getString("code"),
        name = json.getString("name"),
        startDate = LocalDate.parse(json.getString("start_date")),
        endDate = LocalDate.parse(json.getString("end_date")),
        totalWeeks = json.getInt("total_weeks"),
        isCurrent = json.getBoolean("is_current")
    )
}

fun parseClass(json: JSONObject): ClassInfo {
    return ClassInfo(
        classCode = json.getString("class_code"),
        classType = json.getString("class_type"),
        courseCode = json.getString("course_code"),
        courseName = json.getString("course_name"),
        credits = json.getInt("credits"),
        roomCode = json.getString("room_code"),
        weekday = json.getInt("weekday"),
        startTime = json.getString("start_time").substring(0, 5), // "06:45:00" -> "06:45"
        endTime = json.getString("end_time").substring(0, 5),
        instructorName = json.getString("instructor_name"),
        studentCount = json.getInt("student_count")
    )
}

fun parseLesson(json: JSONObject): Lesson {
    return Lesson(
        classCode = json.getString("class_code"),
        classType = json.getString("class_type"),
        courseCode = json.getString("course_code"),
        courseName = json.getString("course_name"),
        instructorName = json.getString("instructor_name"),
        roomCode = json.getString("room_code"),
        roomLatitude = json.getDouble("room_latitude"),
        roomLongitude = json.getDouble("room_longitude"),
        roomRadiusM = json.getInt("room_radius_m"),
        week = json.getInt("week"),
        lessonDate = LocalDate.parse(json.getString("lesson_date")),
        startTime = json.getString("start_time").substring(0, 5),
        endTime = json.getString("end_time").substring(0, 5),
        startAt = parseMoment(json.getString("start_at")),
        endAt = parseMoment(json.getString("end_at")),
        checkinOpenAt = parseMoment(json.getString("checkin_open_at")),
        checkinCloseAt = parseMoment(json.getString("checkin_close_at")),
        checkoutOpenAt = parseMoment(json.getString("checkout_open_at")),
        checkoutCloseAt = parseMoment(json.getString("checkout_close_at")),
        status = getStringOrNull(json, "status"),
        checkInTime = getMomentOrNull(json, "check_in_time"),
        checkOutTime = getMomentOrNull(json, "check_out_time"),
        leaveReason = getStringOrNull(json, "leave_reason"),
        leaveEvidenceUrl = getStringOrNull(json, "leave_evidence_url")
    )
}

fun parseTimetable(json: JSONObject): Timetable {
    var term: Term? = null
    if (!json.isNull("term")) {
        term = parseTerm(json.getJSONObject("term"))
    }

    var currentWeek: Int? = null
    if (!json.isNull("current_week")) {
        currentWeek = json.getInt("current_week")
    }

    val classes = ArrayList<ClassInfo>()
    val classArray = json.getJSONArray("classes")
    for (i in 0 until classArray.length()) {
        classes.add(parseClass(classArray.getJSONObject(i)))
    }

    val lessons = ArrayList<Lesson>()
    val lessonArray = json.getJSONArray("lessons")
    for (i in 0 until lessonArray.length()) {
        lessons.add(parseLesson(lessonArray.getJSONObject(i)))
    }

    return Timetable(term, currentWeek, classes, lessons)
}

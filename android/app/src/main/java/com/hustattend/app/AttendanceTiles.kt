package com.hustattend.app

import android.app.Activity
import android.content.Intent
import android.view.View
import android.view.animation.AlphaAnimation
import android.view.animation.Animation
import android.widget.TextView
import android.widget.Toast
import androidx.core.content.ContextCompat

/**
 * 2 Ô CHECK-IN / CHECK-OUT (view_tiles.xml), dùng chung cho trang chủ và màn hình buổi học.
 *
 * Mỗi ô có 3 trạng thái:
 *   TILE_WAITING  chưa đến giờ mở, hoặc đã hết giờ:  chữ đen, phông mờ
 *   TILE_OPEN     đang trong khung giờ, chưa làm:   nhấp nháy đỏ (không có tiếng)
 *   TILE_DONE     đã làm xong, còn trong khung giờ: chữ xanh, nền vàng
 * Hết khung giờ thì ô trở về như ban đầu (TILE_WAITING).
 *
 * Màn hình gọi updateTiles(...) MỖI GIÂY để ô tự đổi trạng thái đúng lúc mà không cần tải lại.
 *
 * Cuối file có thêm các hàm tính TRẠNG THÁI CỦA BUỔI HỌC (Chưa đến giờ học, Xin check-in...) và
 * dòng ĐẾM NGƯỢC, dùng cho phần "Buổi học sắp tới" ở trang chủ.
 */
const val TILE_WAITING = 0
const val TILE_OPEN = 1
const val TILE_DONE = 2

const val MODE_CHECK_IN = "checkin"
const val MODE_CHECK_OUT = "checkout"

// Trạng thái của 1 ô (mode = check-in hoặc check-out) tại thời điểm now
fun getTileState(lesson: Lesson, mode: String, now: Long): Int {
    // Đã xin nghỉ buổi này thì không điểm danh nữa
    if (lesson.status == "EXCUSED") {
        return TILE_WAITING
    }

    if (mode == MODE_CHECK_IN) {
        if (now < lesson.checkinOpenAt || now > lesson.checkinCloseAt) {
            return TILE_WAITING
        }
        if (lesson.checkInTime != null) {
            return TILE_DONE
        }
        return TILE_OPEN
    }

    // Check-out
    if (now < lesson.checkoutOpenAt || now > lesson.checkoutCloseAt) {
        return TILE_WAITING
    }
    if (lesson.checkOutTime != null) {
        return TILE_DONE
    }
    if (lesson.checkInTime == null) {
        return TILE_WAITING // chưa check-in thì không check-out được
    }
    return TILE_OPEN
}

// Dòng chữ nhỏ dưới tên ô, vd "Mở lúc 06:35", "Đang mở đến 06:55", "Đã check-in 06:40"
fun getTileNote(lesson: Lesson?, mode: String, now: Long): String {
    if (lesson == null) {
        return "Không có buổi học"
    }
    if (lesson.status == "EXCUSED") {
        return "Đã xin nghỉ"
    }

    if (mode == MODE_CHECK_IN) {
        if (lesson.checkInTime != null) {
            return "Đã check-in " + formatTime(lesson.checkInTime)
        }
        if (now < lesson.checkinOpenAt) {
            return "Mở lúc " + formatTime(lesson.checkinOpenAt)
        }
        if (now <= lesson.checkinCloseAt) {
            return "Đang mở đến " + formatTime(lesson.checkinCloseAt)
        }
        return "Không thực hiện"
    }

    if (lesson.checkOutTime != null) {
        return "Đã check-out " + formatTime(lesson.checkOutTime)
    }
    if (now > lesson.checkinCloseAt && lesson.checkInTime == null) {
        return "Không thực hiện"
    }
    if (now < lesson.checkoutOpenAt) {
        return "Mở lúc " + formatTime(lesson.checkoutOpenAt)
    }
    if (now <= lesson.checkoutCloseAt) {
        if (lesson.checkInTime == null) {
            return "Chưa check-in"
        }
        return "Đang mở đến " + formatTime(lesson.checkoutCloseAt)
    }
    return "Không thực hiện"
}

// Cập nhật cả 2 ô theo giờ hiện tại. lesson = null: không có buổi học.
fun updateTiles(activity: Activity, lesson: Lesson?) {
    val now = Clock.now()

    val lessonText = activity.findViewById<TextView>(R.id.tile_lesson_text)
    if (lesson == null) {
        lessonText.text = "Không còn buổi học nào trong kỳ này"
    } else {
        lessonText.text = lesson.classCode + " - " + lesson.courseName + "\n" +
            lesson.startTime + " - " + lesson.endTime + " · Phòng " + lesson.roomCode
    }

    var checkInState = TILE_WAITING
    var checkOutState = TILE_WAITING
    if (lesson != null) {
        checkInState = getTileState(lesson, MODE_CHECK_IN, now)
        checkOutState = getTileState(lesson, MODE_CHECK_OUT, now)
    }

    showTile(
        activity.findViewById(R.id.tile_check_in),
        activity.findViewById(R.id.tile_check_in_title),
        activity.findViewById(R.id.tile_check_in_note),
        checkInState,
        getTileNote(lesson, MODE_CHECK_IN, now)
    )
    showTile(
        activity.findViewById(R.id.tile_check_out),
        activity.findViewById(R.id.tile_check_out_title),
        activity.findViewById(R.id.tile_check_out_note),
        checkOutState,
        getTileNote(lesson, MODE_CHECK_OUT, now)
    )
}

// Đổi màu, chữ và hiệu ứng nhấp nháy của 1 ô theo trạng thái
private fun showTile(tile: View, title: TextView, note: TextView, state: Int, noteText: String) {
    note.text = noteText
    val context = tile.context

    if (state == TILE_OPEN) {
        tile.setBackgroundResource(R.drawable.bg_tile_open)
        title.setTextColor(ContextCompat.getColor(context, R.color.white))
        note.setTextColor(ContextCompat.getColor(context, R.color.white))
        tile.alpha = 1f
        // Nhấp nháy: độ đậm đi từ 1 (rõ) xuống 0.25 (mờ) rồi ngược lại, lặp mãi, mỗi lượt nửa giây.
        // Chỉ bắt đầu khi ô chưa nhấp nháy, vì hàm này được gọi mỗi giây.
        if (tile.animation == null) {
            val blink = AlphaAnimation(1f, 0.25f)
            blink.duration = 500
            blink.repeatMode = Animation.REVERSE
            blink.repeatCount = Animation.INFINITE
            tile.startAnimation(blink)
        }
        return
    }

    tile.clearAnimation() // dừng nhấp nháy
    if (state == TILE_DONE) {
        tile.setBackgroundResource(R.drawable.bg_tile_done)
        title.setTextColor(ContextCompat.getColor(context, R.color.green))
        note.setTextColor(ContextCompat.getColor(context, R.color.green))
        tile.alpha = 1f
    } else {
        tile.setBackgroundResource(R.drawable.bg_tile_waiting)
        title.setTextColor(ContextCompat.getColor(context, R.color.text_main))
        note.setTextColor(ContextCompat.getColor(context, R.color.text_main))
        tile.alpha = 0.4f // phông mờ
    }
}

// Bấm vào 1 ô: đang mở thì vào màn hình điểm danh, còn lại thì báo lý do
fun onTileClick(activity: Activity, lesson: Lesson?, mode: String) {
    if (lesson == null) {
        Toast.makeText(activity, "Không có buổi học", Toast.LENGTH_SHORT).show()
        return
    }

    val state = getTileState(lesson, mode, Clock.now())
    if (state == TILE_OPEN) {
        val intent = Intent(activity, AttendanceActivity::class.java)
        intent.putExtra("mode", mode)
        intent.putExtra("class_code", lesson.classCode)
        intent.putExtra("lesson_date", lesson.lessonDate.toString())
        activity.startActivity(intent)
    } else {
        Toast.makeText(activity, getTileNote(lesson, mode, Clock.now()), Toast.LENGTH_SHORT).show()
    }
}

// =====================================================================
// TIÊU ĐỀ BUỔI HỌC Ở TRANG CHỦ (chỉ theo đúng mốc thời gian)
// =====================================================================
fun showLessonHeader(view: TextView, lesson: Lesson, now: Long) {
    val text: String
    val color: Int
    if (now < lesson.checkinOpenAt) {
        text = "Buổi học sắp tới"
        color = R.color.text_main
    } else if (now < lesson.startAt) {
        text = "Buổi học sắp diễn ra"
        color = R.color.orange
    } else {
        text = "Buổi học đang diễn ra"
        color = R.color.blue
    }
    view.text = text
    view.setTextColor(ContextCompat.getColor(view.context, color))
}

package com.hustattend.app

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat

/**
 * THÔNG BÁO ĐIỂM DANH
 *
 * Khi đến giờ mở check-in / check-out của 1 buổi học, điện thoại hiện thông báo "Đã mở check-in".
 * Cách làm đơn giản, không cần máy chủ gửi thông báo đẩy:
 *   1. Mỗi lần tải thời khóa biểu, app HẸN GIỜ (AlarmManager) đúng các thời điểm mở check-in / check-out.
 *   2. Đến giờ, Android gọi AlarmReceiver.onReceive -> hiện thông báo.
 * Hẹn giờ bị xóa khi tắt nguồn điện thoại, nhưng mỗi lần mở app sẽ được hẹn lại.
 */
const val CHANNEL_ID = "diem_danh"

// Android 8 trở lên bắt buộc thông báo phải thuộc 1 "kênh". Tạo 1 lần khi mở app (App.kt).
fun createNotificationChannel(context: Context) {
    val channel = NotificationChannel(CHANNEL_ID, "Điểm danh", NotificationManager.IMPORTANCE_HIGH)
    channel.description = "Báo khi mở check-in, check-out"
    channel.setSound(null, null) // không phát tiếng (đang ở trên lớp)
    val manager = context.getSystemService(NotificationManager::class.java)
    manager.createNotificationChannel(channel)
}

private const val ALARM_PREFS = "alarms"
private const val ALARM_KEYS = "keys"

// Hẹn giờ thông báo cho các buổi học trong 2 ngày tới.
// Chỉ hẹn "Đã mở check-in" khi chưa check-in, chỉ hẹn "Đã mở check-out" khi ĐÃ check-in và chưa check-out.
// Buổi đã xin nghỉ hoặc không còn đủ điều kiện sẽ hủy báo thức cũ (nếu có).
fun scheduleLessonAlarms(context: Context, lessons: List<Lesson>) {
    val now = Clock.now()
    val twoDaysLater = now + 2 * 24 * 60 * 60 * 1000L
    for (lesson in lessons) {
        val inKey = lesson.classCode + lesson.lessonDate + "in"
        val outKey = lesson.classCode + lesson.lessonDate + "out"
        if (lesson.status == "EXCUSED") {
            cancelAlarm(context, inKey)
            cancelAlarm(context, outKey)
            continue
        }

        val name = lesson.classCode + " - " + lesson.courseName + " (phòng " + lesson.roomCode + ")"
        if (lesson.checkInTime == null && lesson.checkinOpenAt > now && lesson.checkinOpenAt < twoDaysLater) {
            scheduleAlarm(context, lesson.checkinOpenAt, "Đã mở check-in", name, inKey)
        } else {
            cancelAlarm(context, inKey)
        }
        if (lesson.checkInTime != null && lesson.checkOutTime == null &&
            lesson.checkoutOpenAt > now && lesson.checkoutOpenAt < twoDaysLater
        ) {
            scheduleAlarm(context, lesson.checkoutOpenAt, "Đã mở check-out", name, outKey)
        } else {
            cancelAlarm(context, outKey)
        }
    }
}

// Hủy 2 báo thức check-in / check-out của 1 buổi học (dùng khi sinh viên vừa xin nghỉ)
fun cancelLessonAlarms(context: Context, classCode: String, lessonDate: String) {
    cancelAlarm(context, classCode + lessonDate + "in")
    cancelAlarm(context, classCode + lessonDate + "out")
}

// Hủy toàn bộ báo thức đã hẹn (dùng khi đăng xuất)
fun cancelAllAlarms(context: Context) {
    val prefs = context.getSharedPreferences(ALARM_PREFS, Context.MODE_PRIVATE)
    val keys = HashSet(prefs.getStringSet(ALARM_KEYS, emptySet()) ?: emptySet())
    for (key in keys) {
        cancelAlarmPendingIntent(context, key)
    }
    prefs.edit().remove(ALARM_KEYS).apply()
}

private fun cancelAlarm(context: Context, key: String) {
    cancelAlarmPendingIntent(context, key)
    val prefs = context.getSharedPreferences(ALARM_PREFS, Context.MODE_PRIVATE)
    val keys = HashSet(prefs.getStringSet(ALARM_KEYS, emptySet()) ?: emptySet())
    if (keys.remove(key)) {
        prefs.edit().putStringSet(ALARM_KEYS, keys).apply()
    }
}

private fun cancelAlarmPendingIntent(context: Context, key: String) {
    val intent = Intent(context, AlarmReceiver::class.java)
    val pendingIntent = PendingIntent.getBroadcast(
        context, key.hashCode(), intent,
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
    )
    context.getSystemService(AlarmManager::class.java).cancel(pendingIntent)
}

// Hẹn 1 thông báo vào thời điểm `time` (giờ máy chủ). key: chuỗi phân biệt các lần hẹn với nhau.
private fun scheduleAlarm(context: Context, time: Long, title: String, text: String, key: String) {
    val intent = Intent(context, AlarmReceiver::class.java)
    intent.putExtra("title", title)
    intent.putExtra("text", text)
    // Cùng key thì Android coi là cùng 1 lần hẹn, hẹn lại sẽ ghi đè chứ không bị trùng thông báo
    val pendingIntent = PendingIntent.getBroadcast(
        context, key.hashCode(), intent,
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
    )

    // Lưu lại key để có thể hủy khi đăng xuất
    val prefs = context.getSharedPreferences(ALARM_PREFS, Context.MODE_PRIVATE)
    val keys = HashSet(prefs.getStringSet(ALARM_KEYS, emptySet()) ?: emptySet())
    keys.add(key)
    prefs.edit().putStringSet(ALARM_KEYS, keys).apply()

    // AlarmManager dùng giờ điện thoại, nên đổi từ giờ máy chủ về giờ điện thoại
    val phoneTime = time - Clock.offset
    val alarmManager = context.getSystemService(AlarmManager::class.java)
    if (Build.VERSION.SDK_INT >= 31 && !alarmManager.canScheduleExactAlarms()) {
        // Không được phép hẹn giờ chính xác: hẹn giờ gần đúng (có thể trễ vài phút)
        alarmManager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, phoneTime, pendingIntent)
    } else {
        alarmManager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, phoneTime, pendingIntent)
    }
}

// Đến giờ hẹn, Android gọi hàm onReceive của lớp này (đã khai báo <receiver> trong AndroidManifest.xml)
class AlarmReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        // Android 13 trở lên: người dùng chưa cho phép hiện thông báo thì thôi
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(context, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            return
        }

        // Bấm vào thông báo thì mở trang chủ
        val openApp = Intent(context, MainActivity::class.java)
        openApp.flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
        val pendingIntent = PendingIntent.getActivity(context, 0, openApp, PendingIntent.FLAG_IMMUTABLE)

        val notification = NotificationCompat.Builder(context, CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_bell)
            .setContentTitle(intent.getStringExtra("title"))
            .setContentText(intent.getStringExtra("text"))
            .setContentIntent(pendingIntent)
            .setAutoCancel(true) // bấm vào thì thông báo tự biến mất
            .build()

        NotificationManagerCompat.from(context).notify(System.currentTimeMillis().toInt(), notification)
    }
}

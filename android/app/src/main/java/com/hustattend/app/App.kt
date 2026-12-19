package com.hustattend.app

import android.app.Application

/**
 * LỚP ỨNG DỤNG
 *
 * Android tạo đối tượng App ĐẦU TIÊN mỗi khi mở app (trước mọi màn hình), kể cả khi app được mở
 * từ 1 thông báo. Ta dùng nó để chuẩn bị những thứ cả app cần dùng.
 * Muốn Android dùng lớp này thì phải khai báo android:name=".App" trong AndroidManifest.xml.
 */
class App : Application() {
    override fun onCreate() {
        super.onCreate()
        Api.init(this) // mở bộ nhớ lưu token đăng nhập
        createNotificationChannel(this) // tạo kênh thông báo "Điểm danh" (Notifications.kt)
    }
}

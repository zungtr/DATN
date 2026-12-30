package com.hustattend.app

import java.time.ZoneId

/**
 * CẤU HÌNH CỦA APP
 */
object Config {
    // Địa chỉ máy chủ backend.
    // Điện thoại cắm cáp USB vào máy tính, rồi chạy lệnh (mỗi lần cắm lại cáp):
    //     adb reverse tcp:8000 tcp:8000
    // Lệnh này nối cổng 8000 của điện thoại sang cổng 8000 của máy tính,
    // nên trên điện thoại gọi 127.0.0.1:8000 là gọi tới backend đang chạy trên máy tính.
    // const val SERVER_URL = "http://127.0.0.1:8000"
    // const val SERVER_URL = "http://157.66.25.37"
    const val SERVER_URL = "https://hustdiemdanh.duckdns.org"

    // Tên file mô hình MobileFaceNet trong thư mục app/src/main/assets
    const val FACE_MODEL_FILE = "face_recognizer.tflite"

    // Múi giờ Việt Nam: mọi giờ học đều hiển thị theo giờ này
    val VN_ZONE: ZoneId = ZoneId.of("Asia/Ho_Chi_Minh")
}

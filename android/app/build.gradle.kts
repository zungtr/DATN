// FILE BUILD CỦA APP: thông tin app và danh sách thư viện dùng trong app
plugins {
    id("com.android.application")
}

android {
    namespace = "com.hustattend.app" // tên gói của các file Kotlin
    compileSdk = 37 // biên dịch với Android 17 (API 37)

    defaultConfig {
        applicationId = "com.hustattend.app" // mã định danh của app trên điện thoại
        minSdk = 26 // chạy được từ Android 8.0 trở lên
        targetSdk = 37
        versionCode = 1
        versionName = "1.0"
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    // Giao diện cơ bản: AppCompatActivity, các nút, ô nhập theo phong cách Material
    implementation("androidx.appcompat:appcompat:1.7.1")
    implementation("com.google.android.material:material:1.13.0")

    // CameraX: mở camera trước và hiện hình lên màn hình (PreviewView)
    implementation("androidx.camera:camera-camera2:1.5.2")
    implementation("androidx.camera:camera-lifecycle:1.5.2")
    implementation("androidx.camera:camera-view:1.5.2")

    // ML Kit: tìm khuôn mặt và vị trí 2 mắt trong ảnh (chạy ngay trên điện thoại, không cần mạng)
    implementation("com.google.mlkit:face-detection:16.1.7")

    // LiteRT (tên mới của TensorFlow Lite): chạy mô hình MobileFaceNet (.tflite)
    // (dùng bản 1.4.2 vì các bản 2.x được biên dịch bằng Kotlin mới hơn Kotlin có sẵn trong Android Studio)
    implementation("com.google.ai.edge.litert:litert:1.4.2")

    // Lấy vị trí GPS
    implementation("com.google.android.gms:play-services-location:21.3.0")

    // Quét mã QR bằng màn hình quét của thư viện ZXing (không có chữ của Google, tự đặt dòng hướng dẫn)
    implementation("com.journeyapps:zxing-android-embedded:4.3.0")
}

// File build của cả project. Chỉ khai báo phiên bản plugin Android (AGP).
// Từ AGP 9, Kotlin đã có sẵn trong plugin Android nên không cần khai báo plugin Kotlin riêng.
plugins {
    id("com.android.application") version "9.5.3" apply false
}

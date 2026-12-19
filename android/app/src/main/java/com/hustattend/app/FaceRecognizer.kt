package com.hustattend.app

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.face.Face
import com.google.mlkit.vision.face.FaceDetection
import com.google.mlkit.vision.face.FaceDetector
import com.google.mlkit.vision.face.FaceDetectorOptions
import com.google.mlkit.vision.face.FaceLandmark
import org.tensorflow.lite.Interpreter
import java.nio.ByteBuffer
import java.nio.ByteOrder
import kotlin.math.abs
import kotlin.math.sqrt

/**
 * NHẬN DIỆN KHUÔN MẶT NGAY TRÊN ĐIỆN THOẠI (ảnh KHÔNG gửi lên máy chủ)
 *
 * 4 bước:
 *   1. findFace:      ML Kit tìm khuôn mặt và đủ 5 điểm mốc (2 mắt, mũi, 2 khóe miệng)
 *   2. cropFace:      căn chỉnh khuôn mặt (xoay, thu phóng, dịch chuyển) về 112 x 112 điểm ảnh
 *   3. getFaceVector: mô hình MobileFaceNet biến ảnh 112 x 112 thành 1 vector 128 số
 *   4. compare:       so vector đó với vector gốc (tải từ máy chủ) -> độ giống từ -1 đến 1
 *
 * RẤT QUAN TRỌNG: vector gốc trên máy chủ được tính bằng script backend/app/build_face_vectors.py.
 * Bước 2, 3 ở đây phải làm Y HỆT script đó (cùng file mô hình, cùng 5 tọa độ chuẩn bên dưới),
 * nếu không 2 vector sẽ không so sánh được với nhau.
 */
class FaceRecognizer(context: Context) {

    // Kích thước và 5 tọa độ chuẩn trên ảnh 112 x 112 (theo bài báo MobileFaceNet / ArcFace),
    // PHẢI GIỐNG HỆT trong build_face_vectors.py.
    // Thứ tự: mắt trái, mắt phải, đầu mũi, khóe miệng trái, khóe miệng phải (x từ trái qua phải).
    private val faceSize = 112
    private val targetX = floatArrayOf(38.2946f, 73.5318f, 56.0252f, 41.5493f, 70.7299f)
    private val targetY = floatArrayOf(51.6963f, 51.5014f, 71.7366f, 92.3655f, 92.2041f)

    private val interpreter: Interpreter // "bộ chạy" mô hình .tflite của LiteRT
    private val detector: FaceDetector // bộ tìm khuôn mặt của ML Kit

    // init chạy 1 lần khi tạo đối tượng: FaceRecognizer(this)
    init {
        // Đọc toàn bộ file mô hình trong thư mục assets vào bộ nhớ rồi đưa cho LiteRT
        val modelBytes = context.assets.open(Config.FACE_MODEL_FILE).readBytes()
        val modelBuffer = ByteBuffer.allocateDirect(modelBytes.size)
        modelBuffer.order(ByteOrder.nativeOrder())
        modelBuffer.put(modelBytes)
        interpreter = Interpreter(modelBuffer)

        // ML Kit: chế độ chính xác, có tìm các điểm mốc (mắt, mũi, miệng)
        val options = FaceDetectorOptions.Builder()
            .setPerformanceMode(FaceDetectorOptions.PERFORMANCE_MODE_ACCURATE)
            .setLandmarkMode(FaceDetectorOptions.LANDMARK_MODE_ALL)
            .build()
        detector = FaceDetection.getClient(options)
    }

    /**
     * BƯỚC 1: tìm khuôn mặt trong ảnh.
     * ML Kit chạy "bất đồng bộ": gọi xong chưa có kết quả ngay, khi nào xong nó mới gọi lại hàm onDone.
     * onDone(face, error): tìm được thì face khác null; không được thì face = null và error là lý do.
     */
    fun findFace(photo: Bitmap, onDone: (Face?, String?) -> Unit) {
        val image = InputImage.fromBitmap(photo, 0)
        detector.process(image)
            .addOnSuccessListener { faces ->
                if (faces.isEmpty()) {
                    onDone(null, "Không tìm thấy khuôn mặt")
                } else if (faces.size > 1) {
                    onDone(null, "Chỉ được có 1 khuôn mặt trong khung hình")
                } else {
                    val face = faces[0]
                    // headEulerAngleY: quay trái/phải.  headEulerAngleZ: nghiêng đầu.  Đơn vị: độ.
                    if (abs(face.headEulerAngleY) > 15 || abs(face.headEulerAngleZ) > 15) {
                        onDone(null, "Hãy nhìn thẳng vào camera và giữ đầu thẳng")
                    } else if (face.getLandmark(FaceLandmark.LEFT_EYE) == null ||
                        face.getLandmark(FaceLandmark.RIGHT_EYE) == null ||
                        face.getLandmark(FaceLandmark.NOSE_BASE) == null ||
                        face.getLandmark(FaceLandmark.MOUTH_LEFT) == null ||
                        face.getLandmark(FaceLandmark.MOUTH_RIGHT) == null
                    ) {
                        onDone(null, "Không thấy rõ khuôn mặt (2 mắt, mũi, miệng)")
                    } else {
                        onDone(face, null)
                    }
                }
            }
            .addOnFailureListener { error ->
                onDone(null, "Lỗi tìm khuôn mặt: " + error.message)
            }
    }

    /**
     * BƯỚC 2: căn chỉnh khuôn mặt (xoay, thu phóng, dịch chuyển) theo 5 điểm mốc -> ảnh 112 x 112.
     * Sắp xếp 2 mắt và 2 khóe miệng theo tọa độ x từ trái qua phải để không bị nhầm trái/phải.
     */
    fun cropFace(photo: Bitmap, face: Face): Bitmap? {
        val eye1 = face.getLandmark(FaceLandmark.LEFT_EYE)!!.position
        val eye2 = face.getLandmark(FaceLandmark.RIGHT_EYE)!!.position
        val nose = face.getLandmark(FaceLandmark.NOSE_BASE)!!.position
        val mouth1 = face.getLandmark(FaceLandmark.MOUTH_LEFT)!!.position
        val mouth2 = face.getLandmark(FaceLandmark.MOUTH_RIGHT)!!.position

        val eyeLeft = if (eye1.x <= eye2.x) eye1 else eye2
        val eyeRight = if (eye1.x <= eye2.x) eye2 else eye1
        val mouthLeft = if (mouth1.x <= mouth2.x) mouth1 else mouth2
        val mouthRight = if (mouth1.x <= mouth2.x) mouth2 else mouth1

        val srcX = floatArrayOf(eyeLeft.x, eyeRight.x, nose.x, mouthLeft.x, mouthRight.x)
        val srcY = floatArrayOf(eyeLeft.y, eyeRight.y, nose.y, mouthLeft.y, mouthRight.y)

        // Tính ma trận biến đổi đồng dạng 2D đưa 5 điểm mốc về 5 tọa độ chuẩn
        var sMx = 0f
        var sMy = 0f
        var dMx = 0f
        var dMy = 0f
        for (i in 0 until 5) {
            sMx += srcX[i]
            sMy += srcY[i]
            dMx += targetX[i]
            dMy += targetY[i]
        }
        sMx /= 5f
        sMy /= 5f
        dMx /= 5f
        dMy /= 5f

        var denom = 0f
        var sumA = 0f
        var sumB = 0f
        for (i in 0 until 5) {
            val ux = srcX[i] - sMx
            val uy = srcY[i] - sMy
            val vx = targetX[i] - dMx
            val vy = targetY[i] - dMy
            denom += ux * ux + uy * uy
            sumA += ux * vx + uy * vy
            sumB += ux * vy - uy * vx
        }
        if (denom < 1e-6f) return null

        val a = sumA / denom
        val b = sumB / denom
        val tx = dMx - (a * sMx - b * sMy)
        val ty = dMy - (b * sMx + a * sMy)

        val matrix = Matrix()
        matrix.setValues(floatArrayOf(a, -b, tx, b, a, ty, 0f, 0f, 1f))

        val aligned = Bitmap.createBitmap(faceSize, faceSize, Bitmap.Config.ARGB_8888)
        val canvas = Canvas(aligned)
        canvas.drawColor(Color.BLACK)
        canvas.drawBitmap(photo, matrix, Paint(Paint.FILTER_BITMAP_FLAG))
        return aligned
    }

    /**
     * BƯỚC 3: ảnh khuôn mặt 112 x 112 -> vector 128 số.
     *
     * Mô hình của Qualcomm nhận 2 ảnh (img1, img2), mỗi ảnh là mảng 4 chiều [1][3][112][112]:
     *   1 ảnh, 3 kênh màu (đỏ, xanh lá, xanh dương), 112 dòng, 112 cột; mỗi số từ 0 đến 1.
     * Kết quả là mảng [2][128]: vector của ảnh 1 và vector của ảnh 2.
     * Ta chỉ có 1 ảnh nên đưa cùng 1 ảnh vào cả 2 chỗ và lấy vector đầu tiên.
     */
    fun getFaceVector(face: Bitmap): FloatArray {
        val input = Array(1) { Array(3) { Array(faceSize) { FloatArray(faceSize) } } }
        for (y in 0 until faceSize) {
            for (x in 0 until faceSize) {
                val pixel = face.getPixel(x, y) // màu của 1 điểm ảnh, gồm 3 số đỏ/xanh lá/xanh dương từ 0 đến 255
                input[0][0][y][x] = Color.red(pixel) / 255f
                input[0][1][y][x] = Color.green(pixel) / 255f
                input[0][2][y][x] = Color.blue(pixel) / 255f
            }
        }

        val output = Array(2) { FloatArray(128) }
        val outputs = HashMap<Int, Any>()
        outputs[0] = output // kết quả số 0 của mô hình ghi vào mảng output
        interpreter.runForMultipleInputsOutputs(arrayOf(input, input), outputs)
        return output[0]
    }

    /**
     * BƯỚC 4: độ giống cosine giữa 2 vector = (a · b) / (|a| x |b|), từ -1 đến 1.
     * Càng gần 1 càng giống. Cùng 1 người thường khoảng 0.65 - 0.80, 2 người khác nhau dưới 0.30.
     */
    fun compare(a: FloatArray, b: FloatArray): Float {
        var dot = 0f // tích vô hướng a · b
        var lengthA = 0f // |a| bình phương
        var lengthB = 0f
        for (i in a.indices) {
            dot += a[i] * b[i]
            lengthA += a[i] * a[i]
            lengthB += b[i] * b[i]
        }
        return dot / (sqrt(lengthA) * sqrt(lengthB))
    }

    // Giải phóng bộ nhớ khi không dùng nữa (gọi trong onDestroy của màn hình)
    fun close() {
        interpreter.close()
        detector.close()
    }
}

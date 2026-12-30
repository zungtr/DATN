# Bài 8. Nhận diện khuôn mặt bằng MobileFaceNet

Mục tiêu của bài: hiểu **bản chất** của việc so khớp khuôn mặt trong project. Học xong, bạn giải thích được:
vector khuôn mặt là gì, vì sao phải căn chỉnh ảnh theo 5 điểm mốc, độ giống 0.72 nghĩa là gì, ngưỡng 0.6 từ đâu ra,
và cách hệ thống này có thể bị qua mặt như thế nào.

Không cần biết trước về trí tuệ nhân tạo. Chỉ cần nhớ phép nhân vector (tích vô hướng) ở môn Đại số.

---

## 1. Ý tưởng: biến khuôn mặt thành 1 dãy số

Máy tính không "nhìn" được khuôn mặt. Cách làm phổ biến hiện nay là dùng 1 **mô hình học sâu** (mạng nơ-ron) đã
được huấn luyện sẵn trên hàng triệu ảnh, để biến 1 ảnh khuôn mặt thành 1 **vector** (dãy số), gọi là
*embedding* (đặc trưng khuôn mặt). Mô hình được huấn luyện sao cho:

- 2 ảnh **cùng 1 người** (khác góc, khác ánh sáng, khác ngày chụp) → 2 vector **gần nhau**;
- 2 ảnh **2 người khác nhau** → 2 vector **xa nhau**.

Hãy hình dung vector như "dấu vân tay bằng số" của khuôn mặt. Việc so khớp chỉ còn là **so 2 dãy số**, rất nhanh,
chạy được ngay trên điện thoại.

Project dùng **MobileFaceNet**: mô hình nhỏ (khoảng 4 MB), được thiết kế riêng để chạy trên điện thoại. Bản dùng
trong project là bản của Qualcomm AI Hub, đã đổi sang định dạng **`.tflite`** (TensorFlow Lite, nay gọi là LiteRT),
nằm ở `mobile_facenet-tflite-float/face_recognizer.tflite`.

### 1.1. Đầu vào và đầu ra của mô hình

| | Tên | Kích thước | Ý nghĩa |
|---|---|---|---|
| Đầu vào 1 | `img1` | `[1, 3, 112, 112]` | 1 ảnh, 3 kênh màu (R, G, B), 112 dòng, 112 cột; mỗi số từ 0 đến 1 |
| Đầu vào 2 | `img2` | `[1, 3, 112, 112]` | ảnh thứ 2, cùng dạng |
| Đầu ra | | `[2, 128]` | 2 vector, mỗi vector 128 số: vector của `img1` và vector của `img2` |

Qualcomm xuất mô hình dạng "nhận 2 ảnh cùng lúc" (để so 2 ảnh trong 1 lần chạy). Project chỉ cần vector của
**1** ảnh, nên đưa **cùng 1 ảnh** vào cả 2 chỗ rồi lấy vector đầu tiên. Cách này lãng phí 1 nửa phép tính
(khoảng vài chục mili-giây trên điện thoại), đổi lại không phải sửa file mô hình.

Bạn có thể tự xem thông tin này bằng trang https://netron.app (kéo thả file `.tflite` vào).

---

## 2. Sơ đồ toàn bộ quá trình

Có **2 nơi** tính vector, phải làm **y hệt** nhau:

```mermaid
flowchart TD
    subgraph PC["Máy chủ: 1 lần, khi có ảnh gốc (build_face_vectors.py)"]
        P1["Ảnh gốc image/students/MSSV.jpg"] --> P2["YuNet (OpenCV)<br/>tìm mặt + 5 điểm mốc"]
        P2 --> P3["Căn chỉnh 5 điểm mốc<br/>-> 112 x 112"]
        P3 --> P4["MobileFaceNet<br/>-> 128 số"]
        P4 --> P5["Chuẩn hóa, lưu vào<br/>students.main_vector_image"]
    end
    subgraph PHONE["Điện thoại: mỗi lần điểm danh (FaceRecognizer.kt)"]
        A1["Ảnh chụp từ camera trước"] --> A2["ML Kit<br/>tìm mặt + 5 điểm mốc"]
        A2 --> A3["Căn chỉnh 5 điểm mốc<br/>-> 112 x 112"]
        A3 --> A4["MobileFaceNet<br/>-> 128 số"]
    end
    P5 -- "GET /api/student/me" --> C
    A4 --> C["So sánh cosine<br/>-> độ giống"]
    C --> D{"≥ 0.6 ?"}
    D -- có --> E["Gửi face_score lên máy chủ"]
    D -- không --> F["Báo không khớp, chụp lại"]
```

Vì sao 2 bên dùng 2 bộ tìm mặt khác nhau (YuNet và ML Kit)? Vì mỗi nền tảng có công cụ sẵn tiện nhất: trên máy tính
Python có OpenCV, trên Android có ML Kit. Điều quan trọng là **cả 2 đều trả về đủ 5 điểm mốc (2 mắt, mũi, 2 khóe miệng)**,
và việc căn chỉnh chỉ dựa vào 5 điểm mốc này về cùng 5 tọa độ chuẩn ArcFace, nên kết quả gần như giống hệt nhau (mục 3).

> **Nguyên tắc vàng:** 2 vector chỉ so sánh được với nhau khi được tạo ra bởi **cùng 1 mô hình** và **cùng 1 cách
> tiền xử lý ảnh** (cắt, thu nhỏ, đổi màu). Sai 1 chi tiết nhỏ (vd quên đổi BGR sang RGB) là độ giống tụt hẳn.

---

## 3. Bước căn chỉnh ảnh theo 5 điểm mốc (bước dễ sai nhất)

### 3.1. Vì sao không cắt theo "khung mặt"?

Bộ tìm mặt nào cũng trả về 1 khung chữ nhật quanh mặt. Nhưng mỗi bộ vẽ khung **khác nhau** (bộ thì gồm cả trán,
bộ thì chỉ từ lông mày), và ngay cả 1 bộ cũng vẽ lệch đi chút ít giữa 2 lần chụp. Khi thử nghiệm, chỉ cần khung lệch
xuống 8% là độ giống của cùng 1 người tụt xuống khoảng 0.29, tức là bị coi như người lạ.

Theo đúng bài báo **MobileFaceNet (mục 3.1)**, cách chuẩn là tìm **5 điểm mốc trên khuôn mặt** (2 mắt, đầu mũi,
2 khóe miệng) rồi dùng phép **biến đổi đồng dạng** (xoay, thu phóng, dịch chuyển) đưa 5 điểm đó về đúng 5 tọa độ
chuẩn trên ảnh 112 × 112. Cách này vừa giữ tỷ lệ ổn định, vừa tự xoay thẳng đầu nếu hơi nghiêng.

### 3.2. 5 tọa độ chuẩn ArcFace / MobileFaceNet

Trên ảnh 112 × 112 (tính từ góc trên trái), 5 điểm đích cố định là:

1. Mắt trái (theo chiều ảnh): `(38.2946, 51.6963)`
2. Mắt phải (theo chiều ảnh): `(73.5318, 51.5014)`
3. Đầu mũi: `(56.0252, 71.7366)`
4. Khóe miệng trái: `(41.5493, 92.3655)`
5. Khóe miệng phải: `(70.7299, 92.2041)`

Cả Python và Android đều sắp xếp 2 mắt và 2 khóe miệng theo tọa độ `x` tăng dần để tránh nhầm trái/phải khi
dùng camera trước (bị lật gương).

### 3.3. Code 2 bên đặt cạnh nhau

| Python (`tools/build_face_vectors.py`) | Kotlin (`FaceRecognizer.kt`) |
|---|---|
| `find_landmarks`: YuNet trả về 5 điểm mốc (số 4..13) | `findFace`: ML Kit kiểm tra đủ 5 landmark (`LEFT_EYE`, `RIGHT_EYE`, `NOSE_BASE`, `MOUTH_LEFT`, `MOUTH_RIGHT`) |
| `compute_similarity_matrix`: tính ma trận 2×3 `(a, -b, tx; b, a, ty)` | `cropFace`: tính đúng công thức ma trận 2×3 đó |
| `cv2.warpAffine(image, matrix, (112, 112), ...)` | `Canvas.drawBitmap(photo, matrix, Paint(FILTER_BITMAP_FLAG))` |

Hai bên dùng **cùng 1 công thức toán và cùng 5 điểm đích**, nên ảnh 112 × 112 tạo ra khớp nhau gần như tuyệt đối.

### 3.4. Ảnh camera trước bị lật gương thì sao?

Camera trước hiện hình như soi gương (trái phải đổi chỗ), còn ảnh gốc thì không. Khi thử nghiệm, so 1 ảnh với
chính nó bị lật gương vẫn cho độ giống rất cao (khuôn mặt người gần như đối xứng), nên project không cần lật lại ảnh.

---

## 4. Bước biến ảnh thành vector

### 4.1. Ảnh → mảng số `[1][3][112][112]`

Mỗi điểm ảnh có 3 số đỏ / xanh lá / xanh dương từ 0 đến 255. Mô hình cần:

1. thứ tự màu **R, G, B** (OpenCV đọc ảnh theo thứ tự B, G, R nên Python phải đổi bằng `cv2.cvtColor`);
2. mỗi số chia cho 255 để nằm trong khoảng 0..1;
3. xếp theo kiểu **"kênh trước"** (NCHW): toàn bộ 112 × 112 số màu đỏ, rồi toàn bộ số màu xanh lá, rồi xanh dương.

Kotlin làm bằng 2 vòng `for` lồng nhau, dễ hình dung nhất:

```kotlin
val input = Array(1) { Array(3) { Array(faceSize) { FloatArray(faceSize) } } }   // mảng 4 chiều toàn số 0
for (y in 0 until faceSize) {                  // từng dòng
    for (x in 0 until faceSize) {              // từng cột
        val pixel = face.getPixel(x, y)        // màu của điểm ảnh (x, y)
        input[0][0][y][x] = Color.red(pixel) / 255f     // kênh 0: đỏ
        input[0][1][y][x] = Color.green(pixel) / 255f   // kênh 1: xanh lá
        input[0][2][y][x] = Color.blue(pixel) / 255f    // kênh 2: xanh dương
    }
}
```

`Array(1) { ... }` nghĩa là "tạo mảng 1 phần tử, mỗi phần tử là kết quả của đoạn `{ ... }`". Lồng 4 lần ra mảng
4 chiều `[1][3][112][112]`, đúng kích thước mô hình cần.

Python làm cùng việc bằng các hàm của numpy: `astype(float32) / 255` rồi `transpose(2, 0, 1)` (đổi `[112, 112, 3]`
thành `[3, 112, 112]`) rồi `reshape(1, 3, 112, 112)`.

### 4.2. Chạy mô hình

```kotlin
val output = Array(2) { FloatArray(128) }      // chỗ trống để mô hình ghi kết quả [2][128]
val outputs = HashMap<Int, Any>()
outputs[0] = output                            // "đầu ra số 0 của mô hình, ghi vào mảng output"
interpreter.runForMultipleInputsOutputs(arrayOf(input, input), outputs)   // 2 đầu vào: cùng 1 ảnh
return output[0]                               // vector của ảnh thứ nhất
```

`interpreter` là đối tượng `Interpreter` của LiteRT, tạo 1 lần trong khối `init` từ các byte của file mô hình đọc trong
thư mục `assets`. Mô hình chạy hoàn toàn trên điện thoại, **không cần mạng**.

---

## 5. Bước so sánh: độ giống cosine

### 5.1. Công thức

Coi 2 vector `a`, `b` (128 số) như 2 mũi tên trong không gian 128 chiều. Độ giống là **cos của góc** giữa 2 mũi tên:

```
              a · b              a1*b1 + a2*b2 + ... + a128*b128
cos(a, b) = ---------  =  -----------------------------------------
            |a| × |b|      căn(a1² + ... + a128²) × căn(b1² + ... + b128²)
```

- 2 mũi tên cùng hướng → góc 0° → cos = **1** (giống hệt);
- vuông góc → cos = **0** (không liên quan);
- ngược hướng → cos = **-1**.

Chỉ quan tâm **hướng**, không quan tâm độ dài. Code Kotlin (hàm `compare`) tính đúng công thức trên bằng 1 vòng `for`.

### 5.2. Chuẩn hóa vector

Script Python chia vector cho độ dài của nó trước khi lưu (`vector / numpy.linalg.norm(vector)`), để vector gốc có độ
dài bằng 1. Bên Kotlin thì **không** cần chuẩn hóa vì công thức cosine đã tự chia cho độ dài. Kết quả như nhau.

### 5.3. Ngưỡng 0.6 từ đâu ra?

Bài báo MobileFaceNet không quy định một con số ngưỡng cosine cố định (vì ngưỡng phụ thuộc vào bộ trọng số cụ thể và
điều kiện camera thực tế). Khi thử nghiệm thực tế trên app:

| Cặp ảnh | Độ giống |
|---|---|
| Cùng 1 người, 2 ảnh khác nhau | khoảng **0.66 đến 0.80** |
| 2 người khác nhau | thường **dưới 0.30** (nhưng với ngưỡng cũ `0.45` vẫn có trường hợp nhận nhầm) |

Vì vậy ngưỡng được nâng lên `0.6` để giảm nhận nhầm người lạ mà vẫn giữ được độ ổn định cho chính chủ. Đây là bài toán đánh đổi:

| Ngưỡng | Hệ quả |
|---|---|
| Cao (vd 0.70) | khó bị người khác điểm danh hộ, nhưng **chính chủ** chụp hơi tối / hơi nghiêng cũng bị từ chối |
| Thấp (vd 0.25) | chính chủ dễ qua, nhưng **người khác** giống giống cũng có thể qua |

Ngưỡng đặt ở **1 chỗ duy nhất**: `FACE_MATCH_THRESHOLD = 0.6` trong `backend/app/config.py`. Backend gửi nó cho app
qua `GET /api/student/me` (trường `face_threshold`) và dùng chính nó để kiểm tra lại `face_score` khi check-in. Đổi
ngưỡng chỉ cần sửa 1 dòng, không phải build lại app.

---

## 6. Tính vector gốc trên máy chủ: `build_face_vectors.py`

Cột `students.main_vector_image` ban đầu trống. Cách điền:

1. Đặt ảnh chân dung rõ mặt, nhìn thẳng của sinh viên vào `image/students/<MSSV>.jpg`.
2. Ở thư mục gốc `hustattend/` (đã cài thư viện trong `tools/requirements.txt`), chạy:

   ```bash
   python tools/build_face_vectors.py
   ```

   Kết quả in ra từng sinh viên: `xong`, `bỏ qua: chưa có ảnh`, hoặc `LỖI: không tìm thấy khuôn mặt`.

Script đã được tách sang thư mục `tools/` (không còn nằm trong `backend/`), cần các thư viện trong `tools/requirements.txt`: `numpy`, `opencv-python-headless` (đọc ảnh, YuNet),
`ai-edge-litert` (chạy `.tflite` trên máy tính). File mô hình YuNet nằm ở `tools/face_models/`.

Đọc file theo thứ tự hàm: `read_image` → `find_landmarks` → `crop_face` → `get_face_vector` → `main`. Vài chi tiết:

- `read_image` dùng `numpy.fromfile` + `cv2.imdecode` thay vì `cv2.imread`, vì `imread` trên Windows lỗi khi đường dẫn
  có dấu tiếng Việt.
- `find_landmarks` dò mặt trên bản **thu nhỏ** (cạnh dài 640) vì YuNet dò kém với mặt quá to trong ảnh độ phân giải cao,
  rồi chia tọa độ cho `scale` để trả về tọa độ trên ảnh gốc. Mỗi khuôn mặt YuNet trả về là 15 số; số thứ 4 đến 13 là
  tọa độ 5 điểm mốc (2 mắt, mũi, 2 khóe miệng).
- Nếu ảnh có nhiều mặt thì lấy mặt **to nhất**.

**Thử nghiệm tự làm** (ở thư mục gốc `hustattend/`, chạy `python`):

```python
import numpy
from tools.build_face_vectors import load_model, get_face_vector_from_file

model = load_model()
a = get_face_vector_from_file(model, "D:/anh/toi_1.jpg")
b = get_face_vector_from_file(model, "D:/anh/toi_2.jpg")
c = get_face_vector_from_file(model, "D:/anh/ban_toi.jpg")
print("cùng người:", numpy.dot(a, b))    # 2 vector đã chuẩn hóa: tích vô hướng = cosine
print("khác người:", numpy.dot(a, c))
```

---

## 7. Phía điện thoại: `FaceRecognizer.kt` và ML Kit

`FaceRecognizer` gói 4 bước thành 4 hàm, được `AttendanceActivity.captureFace` gọi lần lượt (bài 7 mục 16.7).

**Bước 1, `findFace`**, dùng ML Kit:

```kotlin
val options = FaceDetectorOptions.Builder()
    .setPerformanceMode(FaceDetectorOptions.PERFORMANCE_MODE_ACCURATE)   // ưu tiên chính xác hơn tốc độ
    .setLandmarkMode(FaceDetectorOptions.LANDMARK_MODE_ALL)              // tìm cả điểm mốc: mắt, mũi, miệng
    .build()
```

Sau khi tìm, hàm kiểm tra theo thứ tự và trả về lý do bằng tiếng Việt:

| Kiểm tra | Lý do |
|---|---|
| không có mặt nào | "Không tìm thấy khuôn mặt" |
| hơn 1 mặt | "Chỉ được có 1 khuôn mặt trong khung hình" (tránh nhầm người đứng sau) |
| `headEulerAngleY` (quay trái/phải) hoặc `headEulerAngleZ` (nghiêng đầu) quá 15 độ | "Hãy nhìn thẳng vào camera..." (mặt nghiêng làm vector kém chính xác) |
| không thấy đủ 5 điểm mốc | "Không thấy rõ khuôn mặt (2 mắt, mũi, miệng)" |

ML Kit chạy **bất đồng bộ** nên `findFace` không `return` kết quả mà gọi lại lambda `onDone(face, error)`.

Mô hình tìm mặt của ML Kit được đóng gói sẵn trong app (thư viện `face-detection`), không cần mạng.

---

## 8. Giới hạn và rủi ro (hội đồng rất hay hỏi)

### 8.1. Máy chủ tin con số `face_score` do điện thoại gửi lên

Theo yêu cầu, ảnh **không** gửi lên máy chủ: việc so khớp làm hết trên điện thoại, máy chủ chỉ nhận về 1 con số.
Hệ quả: người rành kỹ thuật có thể sửa app (hoặc tự gọi API bằng Postman với token của mình) để luôn gửi
`face_score = 0.99`. Máy chủ **không** phát hiện được.

Những gì hệ thống **vẫn** chặn được dù app bị sửa: phải đăng nhập đúng tài khoản; đúng khung giờ; MSSV đúng; tọa độ
gửi lên phải trong bán kính (có thể bị giả nếu sửa app, nhưng phải cố ý); check-out phải có mã QR thật đang chiếu
trên lớp trong 20 giây.

Hướng cải tiến (để trả lời hội đồng):

1. **Gửi vector thay vì điểm số**: app gửi vector 128 số vừa tính, máy chủ tự so với vector gốc. Vẫn không gửi ảnh,
   nhưng kẻ gian phải tạo được vector giống vector gốc (khó hơn nhiều so với sửa 1 con số, dù vẫn làm được nếu lấy
   được vector gốc).
2. **Play Integrity API** của Google: máy chủ kiểm tra request đến từ app thật, chưa bị sửa, chạy trên máy thật.
3. **Ký số trên thiết bị**: mỗi máy đăng ký 1 khóa riêng lúc cài app (thiết kế ban đầu có bảng `devices`, đã được
   lược bỏ cho đơn giản).

### 8.2. Không chống ảnh giả (liveness)

Đưa **ảnh chụp** hoặc **video** khuôn mặt của bạn khác lên trước camera có thể qua được bước khuôn mặt, vì mô hình chỉ
so "trông có giống không", không biết đó là người thật hay ảnh. Hướng cải tiến:

- Yêu cầu **nháy mắt**: ML Kit có `setClassificationMode(CLASSIFICATION_MODE_ALL)` trả về `leftEyeOpenProbability`;
  chụp liên tục vài khung hình, phải thấy mắt nhắm rồi mở.
- Yêu cầu **quay đầu** sang trái rồi phải (theo `headEulerAngleY`).
- Dùng mô hình chống giả mạo chuyên dụng (anti-spoofing).

Bài tập B6 ở bài 10 hướng dẫn làm cách "nháy mắt".

### 8.3. Chất lượng ảnh gốc

Ảnh gốc mờ, tối, đeo kính râm, hoặc chụp từ quá lâu thì độ giống của chính chủ sẽ thấp. Ảnh gốc nên chụp thẳng, đủ
sáng, không che mặt. Khi đổi ảnh gốc phải chạy lại `python tools/build_face_vectors.py <MSSV>`.

---

## Câu hỏi tự kiểm tra

1. Vector khuôn mặt là gì? Vì sao so 2 vector thay vì so trực tiếp 2 ảnh từng điểm ảnh?
2. Vì sao căn chỉnh ảnh theo 5 điểm mốc (xoay, thu phóng, dịch chuyển) mà không cắt theo khung mặt? 5 tọa độ chuẩn `TARGET_LANDMARKS` từ đâu ra?
3. Nếu script Python quên đổi BGR sang RGB thì chuyện gì xảy ra với độ giống? Vì sao?
4. Tính tay độ giống cosine của `a = (1, 0)` và `b = (1, 1)`.
5. Vì sao Kotlin không chuẩn hóa vector mà kết quả vẫn giống Python?
6. Muốn giảm khả năng bị điểm danh hộ thì tăng hay giảm ngưỡng? Cái giá phải trả là gì?
7. Kể 2 cách để vượt qua bước khuôn mặt của hệ thống hiện tại, và cách phòng chống từng cách.
8. Vì sao mô hình Qualcomm có 2 đầu vào? Project xử lý việc này thế nào?

"""
TÍNH VECTOR KHUÔN MẶT GỐC CHO SINH VIÊN (cột students.main_vector_image)

Chạy (trong thư mục backend, sau khi đã chạy python -m app.seed và đặt ảnh vào image/students):
    python -m app.build_face_vectors

Cần cài thêm 3 thư viện (đã có trong requirements.txt):
    numpy, opencv-python-headless (đọc ảnh, dò khuôn mặt), ai-edge-litert (chạy mô hình .tflite)

Với mỗi sinh viên, script làm 5 bước:
    1. Đọc ảnh gốc image/students/<MSSV>.jpg
    2. Tìm khuôn mặt và 5 điểm mốc (2 mắt, mũi, 2 khóe miệng) bằng bộ dò YuNet của OpenCV
    3. Căn chỉnh khuôn mặt (xoay, thu phóng, dịch chuyển) theo 5 điểm mốc chuẩn ArcFace về 112 x 112
    4. Đưa ảnh 112 x 112 vào mô hình MobileFaceNet -> được 1 vector 128 số ("dấu vân tay" của khuôn mặt)
    5. Chuẩn hóa vector (chia cho độ dài để độ dài = 1) rồi lưu vào database

RẤT QUAN TRỌNG: app Android làm y hệt bước 3, 4, 5 (file FaceRecognizer.kt), dùng CÙNG 1 file mô hình
và CÙNG 5 tọa độ chuẩn. Nếu 2 bên căn chỉnh khác nhau thì 2 vector không so sánh được với nhau.
"""
import sys

import cv2
import numpy
from ai_edge_litert.interpreter import Interpreter

from app.config import FACE_DETECTOR_FILE, FACE_MODEL_FILE, IMAGE_DIR
from app.database import SessionLocal
from app.models import Student

# ---- Kích thước và 5 điểm mốc chuẩn trên ảnh 112 x 112 (theo bài báo MobileFaceNet / ArcFace) ----
# PHẢI GIỐNG HỆT trong FaceRecognizer.kt của app Android.
# Thứ tự: mắt trái, mắt phải, đầu mũi, khóe miệng trái, khóe miệng phải (x từ trái qua phải).
FACE_SIZE = 112
TARGET_LANDMARKS = [
    (38.2946, 51.6963),
    (73.5318, 51.5014),
    (56.0252, 71.7366),
    (41.5493, 92.3655),
    (70.7299, 92.2041),
]


def read_image(path):
    """Đọc ảnh thành mảng điểm ảnh BGR của OpenCV.
    Không dùng cv2.imread(path) vì trên Windows hàm đó lỗi khi đường dẫn có dấu tiếng Việt."""
    file_bytes = numpy.fromfile(str(path), dtype=numpy.uint8)
    return cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)


def find_landmarks(image):
    """Tìm khuôn mặt lớn nhất trong ảnh, trả về 5 điểm mốc (x, y):
    [mắt trái, mắt phải, mũi, khóe miệng trái, khóe miệng phải]. Không thấy mặt thì trả về None.

    YuNet chỉ dò tốt khuôn mặt cỡ vừa, nên ta dò trên 1 bản THU NHỎ của ảnh (cạnh dài 640 điểm ảnh)
    rồi nhân tọa độ ngược lại cho đúng với ảnh gốc.
    """
    height, width = image.shape[:2]
    scale = 640 / max(height, width)
    small_image = cv2.resize(image, (round(width * scale), round(height * scale)), interpolation=cv2.INTER_AREA)

    detector = cv2.FaceDetectorYN.create(str(FACE_DETECTOR_FILE), "", (small_image.shape[1], small_image.shape[0]))
    result, faces = detector.detect(small_image)
    if faces is None or len(faces) == 0:
        return None

    # Mỗi khuôn mặt là 1 dòng 15 số: x, y, rộng, cao, mắt 1 (x, y), mắt 2 (x, y), mũi, 2 khóe miệng, điểm tin cậy
    biggest_face = faces[0]
    for face in faces:
        if face[2] * face[3] > biggest_face[2] * biggest_face[3]:
            biggest_face = face

    eyes = sorted([
        (float(biggest_face[4] / scale), float(biggest_face[5] / scale)),
        (float(biggest_face[6] / scale), float(biggest_face[7] / scale)),
    ], key=lambda p: p[0])
    nose = (float(biggest_face[8] / scale), float(biggest_face[9] / scale))
    mouth = sorted([
        (float(biggest_face[10] / scale), float(biggest_face[11] / scale)),
        (float(biggest_face[12] / scale), float(biggest_face[13] / scale)),
    ], key=lambda p: p[0])
    return [eyes[0], eyes[1], nose, mouth[0], mouth[1]]


def compute_similarity_matrix(src_points, dst_points):
    """Tính ma trận biến đổi đồng dạng 2x3 (xoay, thu phóng, dịch chuyển) từ 5 điểm nguồn về 5 điểm đích."""
    n = len(src_points)
    s_mx = sum(p[0] for p in src_points) / n
    s_my = sum(p[1] for p in src_points) / n
    d_mx = sum(p[0] for p in dst_points) / n
    d_my = sum(p[1] for p in dst_points) / n

    denom = 0.0
    sum_num_a = 0.0
    sum_num_b = 0.0
    for (sx, sy), (dx, dy) in zip(src_points, dst_points):
        ux, uy = sx - s_mx, sy - s_my
        vx, vy = dx - d_mx, dy - d_my
        denom += ux * ux + uy * uy
        sum_num_a += ux * vx + uy * vy
        sum_num_b += ux * vy - uy * vx

    if denom < 1e-6:
        return None

    a = sum_num_a / denom
    b = sum_num_b / denom
    tx = d_mx - (a * s_mx - b * s_my)
    ty = d_my - (b * s_mx + a * s_my)
    return numpy.array([[a, -b, tx], [b, a, ty]], dtype=numpy.float32)


def crop_face(image, landmarks):
    """Căn chỉnh (xoay, thu phóng, dịch chuyển) khuôn mặt theo 5 điểm mốc về ảnh 112 x 112."""
    matrix = compute_similarity_matrix(landmarks, TARGET_LANDMARKS)
    if matrix is None:
        return None
    return cv2.warpAffine(image, matrix, (FACE_SIZE, FACE_SIZE), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))


def load_model():
    """Nạp mô hình MobileFaceNet (.tflite)."""
    interpreter = Interpreter(model_path=str(FACE_MODEL_FILE))
    interpreter.allocate_tensors()
    return interpreter


def get_face_vector(interpreter, face):
    """Ảnh khuôn mặt 112x112 (BGR) -> vector 128 số đã chuẩn hóa (dạng list để lưu vào database).

    Mô hình của Qualcomm nhận 2 ảnh cùng lúc (img1, img2), mỗi ảnh có dạng [1, 3, 112, 112]:
        1 ảnh, 3 kênh màu R-G-B, 112 dòng, 112 cột, mỗi số từ 0 đến 1.
    Ta chỉ có 1 ảnh nên đưa cùng 1 ảnh vào cả 2 chỗ, rồi lấy dòng đầu tiên của kết quả [2, 128].
    """
    rgb = cv2.cvtColor(face, cv2.COLOR_BGR2RGB)  # OpenCV đọc ảnh theo thứ tự B-G-R, mô hình cần R-G-B
    pixels = rgb.astype(numpy.float32) / 255.0  # đổi 0..255 thành 0..1, dạng [112, 112, 3]
    pixels = numpy.transpose(pixels, (2, 0, 1))  # đổi thành [3, 112, 112]: kênh màu lên trước
    pixels = pixels.reshape(1, 3, FACE_SIZE, FACE_SIZE)  # thêm chiều "số ảnh" = 1

    inputs = interpreter.get_input_details()
    interpreter.set_tensor(inputs[0]["index"], pixels)
    interpreter.set_tensor(inputs[1]["index"], pixels)
    interpreter.invoke()
    output = interpreter.get_tensor(interpreter.get_output_details()[0]["index"])

    vector = output[0]
    length = numpy.linalg.norm(vector)  # độ dài vector = căn(tổng bình phương các số)
    vector = vector / length
    return [float(number) for number in vector]


def get_face_vector_from_file(interpreter, path):
    """Gộp các bước: đọc ảnh -> tìm 5 điểm mốc -> căn chỉnh 112x112 -> vector. Trả về None nếu không tìm thấy khuôn mặt."""
    image = read_image(path)
    if image is None:
        return None
    landmarks = find_landmarks(image)
    if landmarks is None:
        return None
    face = crop_face(image, landmarks)
    if face is None:
        return None
    return get_face_vector(interpreter, face)


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # để cửa sổ lệnh Windows in được tiếng Việt có dấu

    interpreter = load_model()
    db = SessionLocal()
    try:
        students = db.query(Student).order_by(Student.student_code).all()
        done = 0
        for student in students:
            photo = IMAGE_DIR / "students" / (student.photo_file or "")
            if not student.photo_file or not photo.is_file():
                print(f"  {student.student_code}  bỏ qua: chưa có ảnh {photo.name}")
                continue

            vector = get_face_vector_from_file(interpreter, photo)
            if vector is None:
                print(f"  {student.student_code}  LỖI: không tìm thấy khuôn mặt trong ảnh {photo.name}")
                continue

            student.main_vector_image = vector
            done += 1
            print(f"  {student.student_code}  xong ({student.full_name})")

        db.commit()
        print(f"\nĐã tính vector khuôn mặt cho {done}/{len(students)} sinh viên.")
    finally:
        db.close()


if __name__ == "__main__":
    main()

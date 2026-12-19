# Thư mục ảnh

```
image/
├── students/   ảnh gốc của sinh viên (ảnh đại diện, cũng là ảnh để trích vector khuôn mặt)
└── evidence/   ảnh minh chứng xin nghỉ có phép (app Android gửi lên, tên file <mã lớp>_<ngày học>_<MSSV>.jpg)
```

## Đặt ảnh sinh viên

Mỗi sinh viên 1 file, **tên file = mã số sinh viên + `.jpg`**. Ví dụ với 10 sinh viên mẫu:

| MSSV | Họ tên | Tên file |
|---|---|---|
| 20210012 | Nguyễn Văn An | `students/20210012.jpg` |
| 20210087 | Trần Thị Bình | `students/20210087.jpg` |
| 20210145 | Lê Hoàng Cường | `students/20210145.jpg` |
| 20220031 | Phạm Thu Dung | `students/20220031.jpg` |
| 20220056 | Hoàng Minh Đức | `students/20220056.jpg` |
| 20220103 | Vũ Ngọc Hà | `students/20220103.jpg` |
| 20220178 | Đặng Quang Huy | `students/20220178.jpg` |
| 20230024 | Bùi Thanh Lan | `students/20230024.jpg` |
| 20230091 | Đỗ Tuấn Minh | `students/20230091.jpg` |
| 20230150 | Ngô Phương Thảo | `students/20230150.jpg` |

Tên file được lưu ở cột `students.photo_file`. Backend phục vụ ảnh tại địa chỉ
`http://localhost:8000/images/students/20210012.jpg`. Khi chưa có file ảnh, trang web hiện chữ cái đầu của tên.

Nên dùng ảnh chân dung chụp thẳng, rõ mặt, đủ sáng, tỉ lệ khoảng 3:4, vì ảnh này được dùng để tính
vector khuôn mặt gốc (`students.main_vector_image`) bằng MobileFaceNet. Mỗi lần thêm hoặc đổi ảnh, chạy lại
(trong thư mục `backend`):

```bash
python -m app.build_face_vectors
```

Sinh viên chưa có vector khuôn mặt gốc thì không check-in / check-out được trên app. Xem [docs/08](../docs/08-nhan-dien-khuon-mat.md).

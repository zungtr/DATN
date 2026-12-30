# Hướng dẫn triển khai HUSTAttend lên VPS bằng Docker (tối đa ~1.000 SV)

> **Dự án:** HUSTAttend — Điểm danh sinh viên (Web Giảng viên + App Android + FastAPI + PostgreSQL)  
> **Kho mã nguồn:** `https://github.com/zungtr/DATN`  
> **VPS mục tiêu:** VPS VN3 (110.000 đ/tháng) — `2 vCore` • `2 GB RAM` • `25 GB SSD Enterprise` • `5 TB BW`  
> **Quy mô mục tiêu:** Phục vụ ổn định từ vài lớp đến **tối đa ~1.000 sinh viên cùng ca học** *(không cần Redis, không cần `async/await`)*  
> **Kiến trúc:** Full-Docker — `Nginx (Reverse Proxy + Vue tĩnh)` → `FastAPI` → `PostgreSQL 18 (container riêng)`  
> **Cập nhật:** 28/12/2026 *(đã tách `tools/build_face_vectors.py` ra khỏi `backend/`)*

> **Cách đọc tài liệu (tránh gõ nhầm nơi):**
> - Trong tài liệu này chỉ dùng **2 loại cửa sổ lệnh**:
>   1. **PowerShell trên máy cá nhân** (Windows) — mọi khối lệnh `powershell`.
>   2. **Cửa sổ SSH đã đăng nhập vào server** (dấu nhắc `root@...:~#`) — mọi khối lệnh `bash`.
> - Mọi chỗ ghi `<...>` (vd `<IP_VPS>`, `<MAT_KHAU_DB_MANH>`, `<PASSWORD_HASH>`) phải **thay bằng giá trị thật và xóa luôn dấu `<` `>`**.

---

## Mục lục

1. [Hiểu đúng bản chất Docker & Kiến trúc Full-Docker](#phần-1-hiểu-đúng-bản-chất-docker--kiến-trúc-full-docker)
2. [Chuẩn bị VPS Ubuntu](#phần-2-chuẩn-bị-vps-ubuntu)
3. [Tạo các file cấu hình Docker & Nginx (0 sửa logic chính)](#phần-3-tạo-các-file-cấu-hình-docker--nginx)
4. [Thiết lập file `.env` kết nối DB – Backend – Frontend](#phần-4-thiết-lập-file-env-kết-nối-db--backend--frontend)
5. [Khởi chạy Docker, chuyển Database & tạo Index PostgreSQL](#phần-5-khởi-chạy-docker-chuyển-database--tạo-index)
6. [Cập nhật dữ liệu & ảnh từ máy cá nhân lên DB Docker](#phần-6-cập-nhật-dữ-liệu--ảnh-từ-máy-cá-nhân-lên-db-docker)
7. [Bật HTTPS (SSL miễn phí) khi có tên miền](#phần-7-bật-https-ssl-miễn-phí-khi-có-tên-miền)
8. [Cấu hình App Android trỏ về Backend trên VPS](#phần-8-cấu-hình-app-android-trỏ-về-backend-trên-vps)
9. [Tổng hợp tối ưu đa truy cập cho quy mô tối đa ~1.000 SV](#phần-9-tổng-hợp-tối-ưu-đa-truy-cập-cho-quy-mô-tối-đa-1000-sv)
10. [Sổ tay vận hành & Xử lý lỗi thường gặp](#phần-10-sổ-tay-vận-hành--xử-lý-lỗi-thường-gặp)

---

## Phần 1. Hiểu đúng bản chất Docker & Kiến trúc Full-Docker

### 1.1. Nguyên tắc chốt: Full-Docker (3 container độc lập)

Khi đã dùng Docker trên VPS, ta đóng gói **tất cả** thành phần máy chủ vào **3 container riêng biệt**, nối với nhau qua mạng nội bộ Docker (`hustattend_net`) và quản lý chung bằng `docker compose`:

- **Container `nginx` (Reverse Proxy + Web Frontend):** cổng duy nhất mở ra Internet (`80` / `443`). Phục vụ giao diện Vue 3 tĩnh (`dist/`) và chuyển tiếp `/api/*`, `/images/*` vào Backend. *(Vue sau khi build chỉ còn HTML/CSS/JS tĩnh nên không cần container Node.js chạy riêng.)*
- **Container `backend` (FastAPI + Uvicorn):** xử lý API, kiểm tra JWT, khung giờ, GPS, trả JSON và phục vụ ảnh gốc sinh viên.
- **Container `db` (PostgreSQL 18 — chạy container riêng biệt):** lưu dữ liệu bền vững bằng Docker Volume (`pgdata`), cập nhật hay xóa container Backend/Web vẫn **không mất dữ liệu**.

*(Công cụ tính vector khuôn mặt gốc đã tách sang thư mục `tools/` để chạy ngoại tuyến trên máy cá nhân, nên `backend/` hoàn toàn sạch OpenCV / LiteRT / NumPy.)*

### 1.2. Năm khái niệm Docker cốt lõi

| Khái niệm | Hiểu theo đời thường | Áp dụng trong HUSTAttend |
|---|---|---|
| **Dockerfile** | Công thức nấu ăn (các bước cài đặt) | `backend/Dockerfile` cài Python + API; `frontend/Dockerfile` build Vue + Nginx |
| **Image** | Bản đóng gói sẵn từ công thức (chỉ đọc) | `hustattend-backend`, `hustattend-nginx`, `postgres:18` |
| **Container** | Một "hộp" đang chạy thực tế từ Image | 3 container song song: `db`, `backend`, `nginx` |
| **Volume** | Ổ cứng gắn ngoài — xóa hộp vẫn còn dữ liệu | `pgdata` giữ toàn bộ dữ liệu PostgreSQL; `./image` chứa ảnh gốc SV |
| **Docker Network** | Mạng LAN nội bộ giữa các container | `hustattend_net`: Backend gọi DB bằng **`db:5432`** (không phải `localhost:5432`!) |

### 1.3. Sơ đồ kiến trúc hệ thống

```text
  [ Trình duyệt Web (Giảng viên) ]          [ App Android (Sinh viên) ]
                 |                                        |
                 +------- Internet (HTTP 80 / HTTPS 443) -+
                                    |
                                    v
  +------------------------- MÁY CHỦ VPS (Docker) -------------------------+
  |                                                                        |
  |  +------------------------------------------------------------------+  |
  |  |  Container: nginx (Reverse Proxy + Vue 3 Frontend tĩnh)          |  |
  |  |  • Mở ra ngoài: cổng 80 (HTTP) và 443 (HTTPS)                    |  |
  |  |  • GET  /         -> trả giao diện Web (dist/)                   |  |
  |  |  • /api/*         -> chuyển tiếp vào http://backend:8000         |  |
  |  |  • /images/*      -> chuyển tiếp vào http://backend:8000         |  |
  |  |  • Bật nén gzip + proxy_read_timeout 60s                         |  |
  |  +-------------------------------+----------------------------------+  |
  |                                  |  (Mạng nội bộ: hustattend_net)      |
  |                                  v                                     |
  |  +------------------------------------------------------------------+  |
  |  |  Container: backend (FastAPI + Uvicorn --workers 2)              |  |
  |  |  • KHÔNG mở cổng 8000 ra Internet                                |  |
  |  |  • Đọc .env: DATABASE_URL, SECRET_KEY, FRONTEND_URL              |  |
  |  |  • Mount ảnh gốc sinh viên: ./image -> /workspace/image (ro)     |  |
  |  |  • 2 worker x 40 luồng AnyIO = 80 luồng xử lý đồng thời          |  |
  |  +-------------------------------+----------------------------------+  |
  |                                  |  (Mạng nội bộ: db:5432)             |
  |                                  v                                     |
  |  +------------------------------------------------------------------+  |
  |  |  Container: db (PostgreSQL 18 — container RIÊNG BIỆT)            |  |
  |  |  • Chỉ mở 127.0.0.1:5432 (nội bộ VPS, chặn người ngoài Internet) |  |
  |  |  • Tinh chỉnh: shared_buffers=256MB (mặc định max_connections=100)| |
  |  |  • Dữ liệu bền vững trong Docker Volume: pgdata                  |  |
  |  +------------------------------------------------------------------+  |
  |                                                                        |
  |  * App Android tự chạy AI MobileFaceNet tại thiết bị biên (Edge AI).   |
  |  * Công cụ tính vector gốc nằm ngoài ở tools/ (chạy offline).          |
  +------------------------------------------------------------------------+
```

### 1.4. Dự toán RAM trên VPS VN3 (`2 vCore / 2 GB RAM / 25 GB SSD`)

| Thành phần | RAM ước tính | Ghi chú cấu hình |
|---|---:|---|
| Ubuntu + Docker daemon | ~350 – 450 MB | Tạo thêm **Swap 2 GB** (Bước 2.2) chống tràn RAM |
| Container `db` (`postgres:18`) | ~350 – 450 MB | `shared_buffers=256MB` |
| Container `backend` (FastAPI + Uvicorn) | ~250 – 350 MB | `--workers 2` (khớp đúng 2 vCore) |
| Container `nginx` (`nginx:alpine` + Vue `dist`) | ~20 – 40 MB | Chỉ trả file tĩnh + reverse proxy |
| **Tổng dự kiến khi hoạt động** | **~1,0 – 1,3 GB** | **Dư ~700 MB RAM an toàn** (+ 2 GB Swap dự phòng) |

> **Vì sao chốt không dùng Redis / `async/await`?** Với quy mô tối đa **~1.000 sinh viên cùng ca** (quét QR trong 20 giây ≈ **50 req/s**), bộ 3 container (`nginx` + `backend --workers 2` + `db`) kèm 2 Index PostgreSQL đã dư sức chạy mượt mà không cần cài thêm dịch vụ hay sửa logic code.

---

## Phần 2. Chuẩn bị VPS Ubuntu

Giả sử VPS chạy **Ubuntu 22.04 LTS** hoặc **24.04 LTS**, có địa chỉ IP (`<IP_VPS>`), tài khoản `root` và mật khẩu SSH.

### Bước 2.1. Đăng nhập SSH, cập nhật hệ thống và chỉnh múi giờ Việt Nam

Bạn ngồi ở máy tính cá nhân (Windows), mở PowerShell rồi dùng lệnh `ssh` để điều khiển server từ xa.

**A. [Trên máy cá nhân — PowerShell] Đăng nhập vào server:**

```powershell
ssh root@<IP_VPS>
```

- Thay `<IP_VPS>` bằng IP nhà cung cấp gửi (vd `ssh root@103.45.67.89`).
- Lần đầu hỏi `Are you sure you want to continue connecting` thì gõ `yes`.
- Nhập mật khẩu `root` (gõ không hiện ký tự là bình thường) rồi bấm Enter.
- Đăng nhập thành công khi dấu nhắc đổi thành dạng `root@ten-vps:~#` — từ đây mọi lệnh gõ vào cửa sổ này đều chạy **TRÊN SERVER**.

**B. [Trên server — sau khi đã SSH vào] Cập nhật danh sách gói và chỉnh múi giờ:**

```bash
apt update
timedatectl set-timezone Asia/Ho_Chi_Minh
date   # kiểm tra giờ đã đúng giờ Việt Nam
```

**Giải thích từng lệnh:**
- `apt update`: tải lại danh sách phiên bản gói mới nhất từ kho Ubuntu (chỉ cập nhật "mục lục", không cài hay sửa hệ thống).
- `timedatectl set-timezone Asia/Ho_Chi_Minh`: chỉnh múi giờ của VPS về giờ Việt Nam để log hệ thống khớp giờ học.
- `date`: in ngày giờ hiện tại ra màn hình để kiểm tra đã đúng múi giờ chưa.

> **Cảnh báo — KHÔNG cần chạy `apt upgrade -y` trên VPS giá rẻ:**
> - `apt update` chỉ tải danh sách phiên bản gói (rất an toàn, không sửa hệ thống) để cài Docker.
> - `apt upgrade -y` có thể tự động nâng cấp nhân Linux (kernel) và bộ khởi động GRUB không khớp với ảnh OS của nhà cung cấp VPS, dẫn đến hỏi reboot rồi **mất boot** phải cài lại OS.
> - Vì toàn bộ dự án (PostgreSQL, Backend, Nginx/Frontend) đều chạy tách biệt bên trong Docker nên chỉ cần `apt update` là đủ, không cần upgrade OS hay reboot.
> - Nếu khi cài Docker/gói khác mà Ubuntu hiện bảng tím `Daemons using outdated libraries` / hỏi restart dịch vụ thì cứ bấm `Enter` (hoặc `Esc`) bỏ qua, **không cần reboot VPS**.

> **Quy ước đọc tiếp:** Xem lại hộp **Cách đọc tài liệu** ở đầu file (`powershell` = máy cá nhân, `bash` = server).

### Bước 2.2. Tạo Swap 2 GB (bảo hiểm chống tràn RAM)

Khi build Docker hoặc lúc tải đột biến, Swap 2 GB trên SSD giúp Linux không tắt ngang container `db` hoặc `backend` (lỗi OOM).

```bash
fallocate -l 2G /swapfile
chmod 600 /swapfile
mkswap /swapfile
swapon /swapfile
echo '/swapfile none swap sw 0 0' >> /etc/fstab
free -h   # kiểm tra dòng Swap hiện 2.0Gi
```

**Giải thích từng lệnh:**
- `fallocate -l 2G /swapfile`: tạo nhanh 1 file trống dung lượng 2 GB tại `/swapfile` để làm bộ nhớ ảo.
- `chmod 600 /swapfile`: khóa quyền chỉ tài khoản `root` được đọc/ghi file này (bắt buộc vì lý do bảo mật, thiếu sẽ bị cảnh báo).
- `mkswap /swapfile`: định dạng file vừa tạo thành phân vùng Swap.
- `swapon /swapfile`: bật Swap lên dùng ngay lập tức.
- `echo '/swapfile none swap sw 0 0' >> /etc/fstab`: ghi thêm 1 dòng vào file cấu hình khởi động `/etc/fstab` để VPS tắt/mở lại vẫn tự bật Swap.
- `free -h`: xem dung lượng RAM và Swap hiện tại dạng dễ đọc (`-h` = human-readable, hiện GB/MB).

### Bước 2.3. Bật tường lửa UFW *(Tùy chọn — có thể bỏ qua)*

Với đồ án cá nhân, bạn **có thể bỏ qua Bước 2.3** (vì ở Phần 3, Docker đã tự khóa sẵn cổng `5432` chỉ cho nội bộ VPS và đóng kín cổng `8000` của Backend). Chỉ cần giữ mật khẩu `root` đủ mạnh. Nếu vẫn muốn bật tường lửa UFW cho chặt chẽ hơn thì chạy:

```bash
ufw allow OpenSSH
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable
ufw status
```

**Giải thích từng lệnh:**
- `ufw allow OpenSSH`: cho phép cổng `22` (SSH) để bạn **không bị khóa khỏi server** khi bật tường lửa.
- `ufw allow 80/tcp` và `ufw allow 443/tcp`: mở cổng web HTTP (`80`) và HTTPS (`443`) cho người dùng truy cập Nginx.
- `ufw --force enable`: bật tường lửa ngay mà không hỏi xác nhận lại.
- `ufw status`: in ra danh sách các cổng đang được phép đi qua để kiểm tra.

### Bước 2.4. Cài Docker Engine & Docker Compose plugin

```bash
apt install -y ca-certificates curl gnupg
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
chmod a+r /etc/apt/keyrings/docker.gpg

echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
  > /etc/apt/sources.list.d/docker.list

apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
docker --version
docker compose version
```

**Giải thích từng lệnh:**
- `apt install -y ca-certificates curl gnupg`: cài 3 công cụ nền để tải file qua HTTPS (`curl`), kiểm tra chứng chỉ (`ca-certificates`) và xử lý khóa ký (`gnupg`). Cờ `-y` nghĩa là tự đồng ý cài.
- `install -m 0755 -d /etc/apt/keyrings`: tạo thư mục `/etc/apt/keyrings` để chứa khóa xác thực của các kho phần mềm ngoài (như Docker).
- `curl -fsSL ... | gpg --dearmor -o .../docker.gpg`: tải khóa ký chính chủ của Docker về và chuyển sang định dạng `apt` đọc được để Ubuntu tin cậy gói tải từ Docker (chống gói giả mạo).
- `chmod a+r .../docker.gpg`: cấp quyền đọc file khóa cho trình quản lý gói `apt`.
- `echo "deb ..." > /etc/apt/sources.list.d/docker.list`: đăng ký địa chỉ kho tải Docker chính thức khớp với kiến trúc CPU (`dpkg --print-architecture`) và phiên bản Ubuntu hiện tại (`$VERSION_CODENAME`).
- `apt update`: tải lại danh sách gói sau khi vừa thêm kho Docker mới (để bước cài tiếp theo tìm thấy gói Docker).
- `apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin`: cài trọn bộ Docker (máy chủ `docker-ce`, lệnh `docker`, bộ chạy container `containerd.io`, công cụ build image `buildx`, và lệnh `docker compose`).
- `docker --version` và `docker compose version`: in phiên bản để xác nhận cả 2 đã cài thành công.

### Bước 2.5. Tải mã nguồn và kiểm tra thư mục ảnh sinh viên

**[Trên server]**

```bash
git clone https://github.com/zungtr/DATN.git /opt/hustattend
cd /opt/hustattend
ls -la
```

**Giải thích từng lệnh:**
- `git clone https://github.com/zungtr/DATN.git /opt/hustattend`: tải toàn bộ mã nguồn dự án từ GitHub về thư mục `/opt/hustattend`.
- `cd /opt/hustattend`: di chuyển vào thư mục dự án vừa tải.
- `ls -la`: liệt kê toàn bộ file và thư mục bên trong (kể cả file ẩn như `.env`, `.gitignore`) để kiểm tra đã tải đủ chưa.

> **Kiểm tra `image/students/`:** Backend phục vụ ảnh sinh viên tại `/images/students/<MSSV>.jpg` từ thư mục `image/`. Nếu repo GitHub chưa chứa ảnh, mở **thêm 1 cửa sổ PowerShell mới trên máy cá nhân** (không gõ trong cửa sổ SSH) rồi copy lên VPS:
> ```powershell
> cd d:\HEDSPI\GraduationThesis\Main\hustattend
> scp -r .\image root@<IP_VPS>:/opt/hustattend/
> ```
> - `scp`: lệnh copy file qua kết nối SSH từ Windows lên VPS (sẽ hỏi mật khẩu `root`).
> - `-r`: copy đệ quy cả thư mục con và toàn bộ file ảnh bên trong (`r` = recursive).
> - **Vì sao phải `cd` trước rồi dùng `.\image`?** Trên Windows, nếu ghi thẳng `d:\...` trong `scp`, dấu `:` sau chữ `d` làm `scp` hiểu nhầm `d` là tên một máy chủ từ xa (báo lỗi `Could not resolve hostname d`).
> - **Nếu báo `Host key verification failed`** (thường gặp sau khi build lại OS trên VPS): chạy `ssh-keygen -R <IP_VPS>` để xóa khóa SSH cũ rồi chạy lại lệnh `scp` trên, gõ `yes` khi được hỏi xác nhận.

---

## Phần 3. Tạo các file cấu hình Docker & Nginx

Chỉ thêm **4 file cấu hình mới** — không đụng 1 dòng logic nghiệp vụ nào trong `backend/`, `frontend/` hay `android/`.

> **Cách 1 — Tạo/sửa trực tiếp [Trên server]:** Toàn bộ lệnh `cat << 'EOF' ... EOF` trong Phần 3 gõ trong cửa sổ SSH. Copy nguyên cả khối, dán vào rồi bấm Enter — lệnh sẽ tự tạo file với nội dung bên trong (kiểm tra lại bằng `cat <tên file>`). Nếu sau này muốn sửa file trên server thì dùng `nano <tên file>` (sửa xong bấm `Ctrl+O` → Enter để lưu, `Ctrl+X` để thoát).

> **Cách 2 thuận tiện hơn (khuyên dùng cho người mới) — Tạo/sửa 4 file ngay trên máy Windows rồi đẩy lên VPS:**
> Bạn có thể tạo/sửa `backend/Dockerfile`, `frontend/Dockerfile`, `nginx/nginx.conf`, `docker-compose.prod.yml` bằng VS Code ngay trên máy Windows (chỉ copy **phần nội dung bên trong** giữa `cat << 'EOF'` và `EOF`), rồi đẩy lên VPS bằng 1 trong 2 cách:
> - **Qua GitHub (khuyên dùng — tránh xung đột khi `git pull` sau này):** `git add` → `git commit` → `git push` trên máy Windows, rồi **[Trên server]** chạy `cd /opt/hustattend && git pull`.
> - **Đẩy thẳng bằng `scp` — [Trên máy cá nhân — PowerShell]:**
>   ```powershell
>   cd d:\HEDSPI\GraduationThesis\Main\hustattend
>   scp .\docker-compose.prod.yml root@<IP_VPS>:/opt/hustattend/
>   scp .\backend\Dockerfile root@<IP_VPS>:/opt/hustattend/backend/
>   scp .\frontend\Dockerfile root@<IP_VPS>:/opt/hustattend/frontend/
>   scp -r .\nginx root@<IP_VPS>:/opt/hustattend/
>   ```
>   *(Nhớ `cd` vào thư mục dự án trước rồi dùng `.\...` để tránh lỗi `Could not resolve hostname d` của `scp` trên Windows.)*

```text
/opt/hustattend/
├── backend/
│   └── Dockerfile              <-- MỚI: đóng gói Backend FastAPI (dùng thẳng requirements.txt)
├── frontend/
│   └── Dockerfile              <-- MỚI: multi-stage build Vue 3 -> Nginx
├── nginx/
│   └── nginx.conf              <-- MỚI: Reverse Proxy + gzip + timeout
├── docker-compose.prod.yml     <-- MỚI: điều phối 3 container db, backend, nginx
├── .env                        <-- MỚI (chỉ đặt trên VPS, KHÔNG push GitHub)
├── image/students/             <-- ảnh gốc sinh viên (mount chỉ đọc vào backend)
└── tools/                      <-- công cụ tính vector ngoại tuyến (không chạy trên VPS)
```

### 3.1. `backend/Dockerfile`

Vì toàn bộ thư viện AI nặng (`numpy`, `opencv-python-headless`, `ai-edge-litert`) đã tách sang `tools/`, ta dùng thẳng `backend/requirements.txt` cho gọn.

> **Vì sao đặt `WORKDIR /workspace/backend`?** Trong `backend/app/config.py`, `IMAGE_DIR` tự tính thành `/workspace/image`. Khi mount `./image:/workspace/image:ro`, đường dẫn ảnh khớp 100% mà **không phải sửa `config.py`**.

```bash
cat << 'EOF' > /opt/hustattend/backend/Dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /workspace/backend

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# 2 worker khớp đúng 2 vCore và an toàn cho 2 GB RAM trên VPS VN3
# --proxy-headers giúp Uvicorn nhận đúng IP/giao thức (http/https) từ Nginx
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers"]
EOF
```

**Giải thích các dòng quan trọng:**
- `FROM python:3.12-slim`: dùng image Python 3.12 bản rút gọn cho nhẹ dung lượng SSD.
- `ENV PYTHONDONTWRITEBYTECODE=1` và `PYTHONUNBUFFERED=1`: không sinh file `.pyc` thừa và in log ra ngay lập tức (xem được tức thì bằng `docker logs`).
- `WORKDIR /workspace/backend`: đặt thư mục làm việc bên trong container khớp đúng cách `config.py` tính `IMAGE_DIR`.
- `COPY requirements.txt .` và `RUN pip install --no-cache-dir -r requirements.txt`: chép danh sách thư viện vào trước rồi cài đặt (`--no-cache-dir` bỏ cache tải về cho nhẹ image).
- `COPY app ./app`: chép mã nguồn thư mục `app/` của backend vào container.
- `CMD ["uvicorn", ...]`: lệnh tự chạy khi container bật (`--host 0.0.0.0` cho phép container Nginx gọi vào, `--workers 2` chạy 2 tiến trình khớp 2 vCore, `--proxy-headers` để nhận đúng IP và `http`/`https` từ Nginx).

### 3.2. `frontend/Dockerfile` (Multi-stage build tích hợp vào Nginx)

Stage 1 build Vue 3 bằng Node 20 rồi vứt bỏ `node_modules`; Stage 2 chỉ giữ file tĩnh `dist/` trong `nginx:alpine` (~40 MB).

```bash
cat << 'EOF' > /opt/hustattend/frontend/Dockerfile
# ---- Stage 1: Build giao diện Vue 3 ----
FROM node:20-alpine AS builder
WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci

COPY . .
RUN npm run build

# ---- Stage 2: Đóng gói vào Nginx siêu nhẹ ----
FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
EOF
```

**Giải thích các dòng quan trọng:**
- `FROM node:20-alpine AS builder`: giai đoạn 1 chỉ dùng tạm Node 20 bản siêu nhẹ để biên dịch giao diện Vue.
- `RUN npm ci`: cài đúng phiên bản thư viện khóa trong `package-lock.json` (ổn định hơn `npm install`).
- `RUN npm run build`: biên dịch Vue + TypeScript ra các file tĩnh HTML/CSS/JS trong thư mục `dist/`.
- `FROM nginx:alpine` và `COPY --from=builder /app/dist /usr/share/nginx/html`: giai đoạn 2 chỉ lấy thư mục `dist/` chép sang Nginx (vứt bỏ toàn bộ Node.js và `node_modules` nặng hàng trăm MB).
- `EXPOSE 80`: khai báo container lắng nghe ở cổng `80`.

### 3.3. `nginx/nginx.conf`

Đơn giản, dễ đọc — bỏ cấu hình `upstream` rườm rà, giữ đúng 3 việc thiết yếu: nén `gzip`, nới `proxy_read_timeout 60s` cho giờ cao điểm, và `try_files` để bấm F5 không bị 404.

```bash
mkdir -p /opt/hustattend/nginx

cat << 'EOF' > /opt/hustattend/nginx/nginx.conf
server {
    listen 80;
    server_name _;

    client_max_body_size 10m;

    # Nén JSON thời khóa biểu, JS, CSS nhẹ hơn 3-5 lần cho sinh viên dùng 4G
    gzip on;
    gzip_min_length 1024;
    gzip_comp_level 5;
    gzip_types text/plain text/css application/json application/javascript text/xml image/svg+xml;

    # 1. API -> chuyển tiếp vào container backend:8000
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }

    # 2. Ảnh gốc sinh viên (/images/students/...) -> chuyển tiếp vào Backend
    location /images/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # 3. Giao diện Web Vue 3 tĩnh (dist/)
    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }
}
EOF
```

**Giải thích các dòng quan trọng:**
- `mkdir -p /opt/hustattend/nginx`: tạo thư mục chứa file cấu hình Nginx (`-p` để không báo lỗi nếu thư mục đã có).
- `listen 80;` và `server_name _;`: lắng nghe cổng `80` cho mọi địa chỉ IP hoặc tên miền.
- `client_max_body_size 10m;`: giới hạn kích thước request tối đa 10 MB.
- `gzip on; ...`: tự động nén dữ liệu JSON/JS/CSS trước khi gửi về trình duyệt hoặc điện thoại 4G.
- `location /api/` và `location /images/`: chuyển tiếp (`proxy_pass http://backend:8000`) sang container `backend` trong mạng Docker; các dòng `proxy_set_header` truyền kèm IP thật và giao thức của người dùng.
- `proxy_read_timeout 60s;`: chờ Backend trả lời tối đa 60 giây trước khi báo lỗi timeout.
- `try_files $uri $uri/ /index.html;`: khi bấm F5 ở trang con của Vue Router (như `/login`), Nginx trả về `index.html` thay vì báo lỗi `404`.

### 3.4. `docker-compose.prod.yml`

Container `db` (PostgreSQL 18 — khớp với bản `PostgreSQL 18.6` trên máy bạn để `pg_dump`/`psql` không lệch phiên bản) chạy **độc lập** với `backend` và `nginx` trong cùng mạng `hustattend_net`.

```bash
cat << 'EOF' > /opt/hustattend/docker-compose.prod.yml
services:
  # 1. Container PostgreSQL RIÊNG BIỆT
  db:
    image: postgres:18
    restart: unless-stopped
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    command: postgres -c shared_buffers=256MB
    volumes:
      # Image postgres:18 khuyến nghị mount vào /var/lib/postgresql
      - pgdata:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 5s
      timeout: 5s
      retries: 10
    networks:
      - hustattend_net
    # Chỉ bind 127.0.0.1 (nội bộ VPS) để dùng SSH Tunnel khi cần chạy tools/build_face_vectors.py
    ports:
      - "127.0.0.1:5432:5432"

  # 2. Container Backend FastAPI
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    restart: unless-stopped
    env_file:
      - .env
    environment:
      TZ: Asia/Ho_Chi_Minh
    volumes:
      - ./image:/workspace/image:ro
    depends_on:
      db:
        condition: service_healthy
    networks:
      - hustattend_net

  # 3. Container Nginx (Reverse Proxy + Vue Frontend tĩnh)
  nginx:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    restart: unless-stopped
    ports:
      - "80:80"
      # Khi bật HTTPS (Phần 7), mở thêm "443:443" và mount /etc/letsencrypt
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro
    depends_on:
      - backend
    networks:
      - hustattend_net

volumes:
  pgdata:

networks:
  hustattend_net:
    name: hustattend_net
    driver: bridge
EOF
```

**Giải thích các dòng quan trọng:**
- `restart: unless-stopped`: VPS khởi động lại thì 3 container tự bật theo (trừ khi bạn chủ động gõ `stop`/`down`).
- `command: postgres -c shared_buffers=256MB`: cấp 256 MB RAM làm bộ nhớ đệm cho PostgreSQL (vừa vặn cho VPS 2 GB RAM).
- `volumes: - pgdata:/var/lib/postgresql`: lưu dữ liệu DB ra ổ đĩa ngoài container (`pgdata`) để xóa/rebuild container vẫn còn nguyên dữ liệu.
- `healthcheck` (`pg_isready`) + `depends_on: condition: service_healthy`: đảm bảo PostgreSQL khởi động xong hẳn thì container `backend` mới chạy.
- `ports: - "127.0.0.1:5432:5432"`: chỉ mở cổng `5432` cho chính máy VPS (`127.0.0.1`), người ngoài Internet không truy cập trực tiếp được.
- `./image:/workspace/image:ro`: gắn thư mục ảnh từ VPS vào container `backend` ở chế độ chỉ đọc (`ro` = read-only).
- `networks: hustattend_net`: mạng LAN nội bộ chung để `nginx` gọi `backend:8000` và `backend` gọi `db:5432` bằng tên service.

---

## Phần 4. Thiết lập file `.env` kết nối DB – Backend – Frontend

- **Frontend (`frontend/src/api.ts`) không cần file `.env` riêng** vì mọi request đều gọi đường dẫn tương đối `/api/...` và `/images/...`. Nhờ Nginx đứng trước, Frontend và Backend chung 1 địa chỉ nên trình duyệt không bị lỗi CORS.
- **Backend (`backend/app/config.py`)** đọc: `DATABASE_URL`, `SECRET_KEY`, `FRONTEND_URL`.
- **Container `db`** đọc: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`.

**[Trên server]** Lệnh dưới đây chỉ in ra một chuỗi ngẫu nhiên — copy chuỗi đó để dán vào `SECRET_KEY` ở bước tiếp theo:

```bash
# Sinh khóa bí mật 64 ký tự (copy kết quả in ra)
python3 -c "import secrets; print(secrets.token_hex(32))"
```

- Lệnh trên chạy nhanh 1 dòng Python (`-c`) để sinh 32 byte ngẫu nhiên dạng chuỗi 64 ký tự hex, dùng làm khóa ký JWT `SECRET_KEY`.

**[Trên server]** Tạo file `.env` (chú ý `<MAT_KHAU_DB_MANH>` xuất hiện **2 lần** — ở `POSTGRES_PASSWORD` và bên trong `DATABASE_URL` — hai chỗ phải **giống hệt nhau**):

```bash
cat << 'EOF' > /opt/hustattend/.env
# -------- Container PostgreSQL (db) --------
POSTGRES_USER=postgres
POSTGRES_PASSWORD=<MAT_KHAU_DB_MANH>
POSTGRES_DB=hustattend

# -------- Container Backend (FastAPI) --------
# LƯU Ý: tên máy chủ là "db" (tên service Docker), KHÔNG ghi "localhost"!
DATABASE_URL=postgresql+psycopg2://postgres:<MAT_KHAU_DB_MANH>@db:5432/hustattend

# Khóa ký JWT (dán chuỗi 64 ký tự vừa sinh)
SECRET_KEY=<CHUOI_VUA_SINH>

# Địa chỉ web giảng viên (CORS) — KHÔNG có dấu "/" ở cuối
# • Chưa có tên miền: http://<IP_VPS>
# • Đã bật HTTPS (Phần 7): https://tenmien-cua-ban.com
FRONTEND_URL=http://<IP_VPS>
EOF

chmod 600 /opt/hustattend/.env
```

- `chmod 600 /opt/hustattend/.env`: khóa quyền chỉ tài khoản `root` được đọc/ghi file `.env` vì file chứa mật khẩu DB và `SECRET_KEY`.

**Cách 2 — Soạn file `.env` trên máy Windows rồi `scp` lên VPS:**
1. Tạo 1 file tạm tên `.env.vps` trên máy Windows với đúng nội dung như trên (**tuyệt đối KHÔNG push file này lên GitHub**).
2. **[Trên máy cá nhân — PowerShell]** đẩy thẳng lên thành `/opt/hustattend/.env`:
   ```powershell
   cd d:\HEDSPI\GraduationThesis\Main\hustattend
   scp .\.env.vps root@<IP_VPS>:/opt/hustattend/.env
   ```
3. **[Trên server]** xóa ký tự xuống dòng kiểu Windows (`CRLF` → `LF`) để tránh lỗi mật khẩu DB dính `\r` rồi khóa quyền file *(hoặc đổi `CRLF` thành `LF` ở góc dưới bên phải VS Code trước khi lưu)*:
   ```bash
   sed -i 's/\r$//' /opt/hustattend/.env
   chmod 600 /opt/hustattend/.env
   ```

> **Lưu ý:** Mật khẩu DB nên chỉ dùng chữ và số (tránh `@`, `:`, `/`, `#`) kẻo làm hỏng URL `DATABASE_URL`. Tuyệt đối không commit file `.env` lên GitHub.

---

## Phần 5. Khởi chạy Docker, chuyển Database & tạo Index

### Bước 5.1. Build và khởi chạy 3 container

**[Trên server]** *(Lần build đầu tiên tải image + cài thư viện nên mất khoảng vài phút, chờ chạy xong là được.)*

```bash
cd /opt/hustattend
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
docker compose -f docker-compose.prod.yml logs -f backend   # Ctrl+C để thoát
```

**Giải thích từng lệnh:**
- `-f docker-compose.prod.yml`: chỉ định dùng đúng file cấu hình trên VPS (thay vì file `docker-compose.yml` mặc định).
- `up -d --build`: build lại image mới (`--build`) và khởi chạy ngầm 3 container (`-d` = detached).
- `ps`: xem trạng thái 3 container (cả 3 phải là `Up` / `healthy`).
- `logs -f backend`: theo dõi log của container `backend` theo thời gian thực (`-f` = follow); bấm `Ctrl+C` để thoát xem log (container vẫn chạy).

### Bước 5.2. Chuyển Database (kèm vector `main_vector_image`) từ máy Windows lên VPS

**[Trên máy cá nhân — PowerShell]** Máy bạn cài PostgreSQL 18 tại `E:\PostgreSQL\18\bin\pg_dump.exe` và đã bỏ mật khẩu ở local (`trust`), nên lệnh `pg_dump.exe` sẽ chạy thẳng **không hỏi mật khẩu** (chỉ lệnh `scp` hỏi mật khẩu `root` của VPS):

```powershell
# [TRÊN MÁY WINDOWS - PowerShell]
cd d:\HEDSPI\GraduationThesis\Main\hustattend
& "E:\PostgreSQL\18\bin\pg_dump.exe" -U postgres -h localhost -p 5432 -d hustattend --clean --if-exists --no-owner -f hustattend_dump.sql
scp .\hustattend_dump.sql root@<IP_VPS>:/opt/hustattend/
```

**Giải thích các cờ của `pg_dump`:**
- `-U postgres -h localhost -p 5432 -d hustattend`: đăng nhập user `postgres` vào DB `hustattend` trên máy cá nhân. *(Nếu cài trên máy khác có đặt mật khẩu thì lệnh sẽ hỏi mật khẩu PostgreSQL.)*
- `--clean --if-exists`: tự chèn lệnh xóa bảng cũ nếu đã tồn tại trước khi nạp lại (chạy lại nhiều lần không báo trùng bảng).
- `--no-owner`: bỏ thông tin chủ sở hữu cũ để tránh lỗi quyền khi nạp sang VPS.
- `-f hustattend_dump.sql`: xuất kết quả ra file `hustattend_dump.sql`. *(Sau khi `scp` xong, nên xóa file tạm này trên máy Windows bằng `Remove-Item .\hustattend_dump.sql` để không lỡ commit lên GitHub.)*

*(Mẹo: nếu đổi sang máy khác không biết `pg_dump.exe` nằm đâu, chạy `Get-CimInstance Win32_Service | Where-Object Name -like "*postgres*" | Select-Object PathName` để xem thư mục cài — hoặc dùng **pgAdmin 4**: chuột phải database `hustattend` → **Backup...** → chọn Format **Plain**, đặt tên `hustattend_dump.sql`.)*

**[Trên server — cửa sổ SSH]**

```bash
# [TRÊN VPS - SSH]
cd /opt/hustattend
docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d hustattend < hustattend_dump.sql

# Kiểm tra số sinh viên và vector đã lên đủ chưa
docker compose -f docker-compose.prod.yml exec db psql -U postgres -d hustattend -c "
  SELECT count(*) AS tong_sv, count(main_vector_image) AS sv_co_vector FROM students;
"

rm -f /opt/hustattend/hustattend_dump.sql
```

**Giải thích từng lệnh:**
- `exec -T db psql ... < hustattend_dump.sql`: chạy lệnh `psql` bên trong container `db` để nạp file `.sql` qua dấu `<` (`-T` tắt chế độ tương tác để nhận dữ liệu từ file).
- `-c "SELECT ..."`: chạy đúng 1 câu SQL kiểm tra rồi thoát ngay.
- `rm -f /opt/hustattend/hustattend_dump.sql`: xóa file dump tạm sau khi nạp xong cho gọn và an toàn (`-f` không báo lỗi nếu file không tồn tại).

*(Nếu muốn tạo mới dữ liệu mẫu thay vì chuyển dump: chạy `docker compose -f docker-compose.prod.yml exec backend python -m app.seed`, sau đó tính vector theo mục 6.1.)*

### Bước 5.3. Tạo 2 Index PostgreSQL tối ưu đa truy cập (0 sửa code)

#### 1) Lý thuyết dễ hiểu: Index là gì và tại sao cần tạo?

- **Index (chỉ mục)** trong PostgreSQL giống hệt **trang mục lục (xếp A–Z) của một cuốn sách dày**:
  - **Không có Index (`Seq Scan` — quét cả bảng):** Muốn tìm dữ liệu, PostgreSQL phải đọc lần lượt từng dòng từ đầu đến cuối bảng (`O(N)`). Khi mới có vài chục dòng thì không thấy chậm, nhưng với **~1.000 sinh viên × nhiều lớp × 15 tuần** (hàng chục nghìn dòng điểm danh) và nhiều người cùng mở app/web một lúc, việc quét cả bảng sẽ làm tăng tải CPU và chậm phản hồi.
  - **Có Index (`B-Tree Index` — cây tìm kiếm cân bằng):** PostgreSQL tra mục lục rồi nhảy thẳng tới đúng vài dòng cần lấy (`O(log N)`) trong vài mili-giây mà **không phải sửa bất kỳ dòng code Python nào**.
- **Quy tắc quan trọng của Index nhiều cột (quy tắc "cột đứng đầu"):**
  Khi một ràng buộc `UNIQUE(A, B)` tự sinh ra Index, PostgreSQL sắp xếp mục lục theo **`A` trước, rồi trong cùng `A` mới sắp theo `B`** (giống danh bạ xếp theo **Họ → Tên**). Nếu bạn chỉ tìm theo `B` (chỉ biết Tên mà không biết Họ), hoặc có cột khác kẹp giữa `A` và `C`, thì PostgreSQL **không tra nhanh bằng mục lục đó được**.

#### 2) Tác dụng cụ thể của đúng 2 Index ta tạo thêm

Trong `models.py`, PostgreSQL đã tự tạo Index cho các ràng buộc `UNIQUE`, nhưng thứ tự cột lại chưa khớp 2 truy vấn chạy nhiều nhất:

1. **`idx_enrollments_student` trên `enrollments(student_id)`:**
   - *Hiện có:* `UNIQUE (class_code, student_id)` — mục lục xếp theo **Mã lớp → Sinh viên**.
   - *Khi sinh viên mở app Android* (xem thời khóa biểu, danh sách lớp): Backend truy vấn `WHERE student_id = ?` (chỉ biết sinh viên, chưa biết mã lớp) → **không dùng được** mục lục cũ, phải quét cả bảng `enrollments`.
   - *Sau khi thêm Index này:* PostgreSQL có thêm mục lục xếp thẳng theo `student_id` → tra ngay tất cả các lớp của sinh viên đó.
2. **`idx_attendances_class_date` trên `attendances(class_code, lesson_date)`:**
   - *Hiện có:* `UNIQUE (class_code, student_id, lesson_date)` — cột `student_id` bị **kẹp ở giữa** `class_code` và `lesson_date`.
   - *Khi giảng viên mở popup điểm danh buổi học* (và web tự làm mới mỗi 10 giây): Backend truy vấn `WHERE class_code = ? AND lesson_date = ?` (lấy toàn bộ sinh viên của buổi học đó). Vì `student_id` nằm chắn giữa, PostgreSQL phải duyệt qua **mọi buổi học từ đầu kỳ** của lớp đó để lọc ra đúng ngày `lesson_date`.
   - *Sau khi thêm Index này:* Hai cột `(class_code, lesson_date)` đứng liền nhau trong mục lục → nhảy thẳng tới đúng danh sách sinh viên của buổi học hôm đó.

*(Đánh đổi cần biết nếu giảng viên hỏi: Index giúp **đọc `SELECT` nhanh hơn rất nhiều**, đổi lại tốn thêm một ít dung lượng lưu mục lục và thao tác ghi `INSERT`/`UPDATE` chậm đi không đáng kể — vì vậy ta chỉ tạo đúng 2 Index cho 2 truy vấn dùng nhiều nhất, không tạo tràn lan cho mọi cột.)*

#### 3) Trạng thái & câu lệnh dự phòng

> **Tin vui — ĐÃ TÍCH HỢP SẴN:** Cả 2 Index trên đã được khai báo trực tiếp trong `backend/app/models.py` (và `database/schema.sql`) và đã tạo sẵn trong PostgreSQL máy local. Vì vậy khi bạn `pg_dump` từ máy Windows đẩy lên VPS ở Bước 5.2 (hoặc Phần 6), **file dump tự mang theo luôn 2 Index này** — bạn không cần gõ tay lại nữa!

**[Trên server]** *(Giữ lại lệnh ở dạng chú thích `#` để tham khảo; chỉ bỏ dấu `#` chạy tay nếu bạn nạp từ 1 bản dump cũ chưa có sẵn Index):*

```bash
# docker compose -f docker-compose.prod.yml exec db psql -U postgres -d hustattend -c "
#   CREATE INDEX IF NOT EXISTS idx_enrollments_student ON enrollments(student_id);
#   CREATE INDEX IF NOT EXISTS idx_attendances_class_date ON attendances(class_code, lesson_date);
# "
```

- `CREATE INDEX IF NOT EXISTS`: tạo mới chỉ mục; nếu chỉ mục đã tồn tại rồi thì tự bỏ qua, chạy lại nhiều lần không báo lỗi.

### Bước 5.4. Kiểm tra nhanh

**[Trên server]**

```bash
curl http://localhost/api/health   # phải trả về {"status":"ok"}
free -h
docker stats --no-stream
```

**Giải thích từng lệnh:**
- `curl http://localhost/api/health`: gửi thử 1 request GET qua Nginx → Backend để kiểm tra cả 2 đang thông nhau.
- `free -h`: kiểm tra RAM và Swap còn trống bao nhiêu.
- `docker stats --no-stream`: chụp nhanh mức CPU và RAM hiện tại của từng container rồi thoát luôn (`--no-stream`).

Mở trình duyệt **trên máy cá nhân** vào `http://<IP_VPS>`, đăng nhập giảng viên kiểm tra lịch dạy, ảnh sinh viên (`/images/students/...`), popup buổi học và nút **Mở QR**.

---

## Phần 6. Cập nhật dữ liệu & ảnh từ máy cá nhân lên DB Docker

Backend trên VPS chỉ đọc vector khuôn mặt có sẵn trong DB (không cài OpenCV/LiteRT). Cách **đơn giản, dễ làm và đỡ gõ SQL phức tạp nhất** là: **sửa dữ liệu + tính vector ngay trên máy Windows của bạn rồi đẩy thẳng lên VPS**.

### 6.1. Quy trình chuẩn: Cập nhật trên máy Windows → Đẩy lên VPS

**Bước 1 — [Trên máy cá nhân] Sửa dữ liệu và thêm ảnh mới:**
- Thêm/sửa sinh viên, giảng viên, lớp học ngay trên máy Windows theo cách bạn đã quen (sửa trong `backend/app/seed.py` hoặc sửa trực tiếp bằng **pgAdmin 4** ở máy local).
- Nếu có sinh viên mới hoặc đổi ảnh chân dung, đặt ảnh rõ mặt vào thư mục `image/students/<MSSV>.jpg`.

**Bước 2 — [Trên máy cá nhân — PowerShell] Nạp dữ liệu local & tính vector khuôn mặt:**

```powershell
# (Chỉ chạy 2 dòng này nếu bạn vừa sửa backend/app/seed.py)
cd d:\HEDSPI\GraduationThesis\Main\hustattend\backend
.\.venv\Scripts\python.exe -m app.seed

# Tính vector khuôn mặt gốc cho ảnh mới (chạy ở thư mục gốc hustattend)
cd d:\HEDSPI\GraduationThesis\Main\hustattend
.\backend\.venv\Scripts\python.exe tools\build_face_vectors.py
```

- Nếu chỉ đổi ảnh của **1 sinh viên cụ thể** (vd `20210012`), chạy nhanh hơn bằng: `.\backend\.venv\Scripts\python.exe tools\build_face_vectors.py 20210012`.

**Bước 3 — [Trên máy cá nhân — PowerShell] Đẩy thư mục ảnh & file Database mới lên VPS:**

```powershell
cd d:\HEDSPI\GraduationThesis\Main\hustattend

# 1. Đẩy thư mục ảnh mới (nếu có thêm/đổi ảnh)
scp -r .\image root@<IP_VPS>:/opt/hustattend/

# 2. Xuất toàn bộ database local (đã có sẵn vector) và gửi lên VPS
& "E:\PostgreSQL\18\bin\pg_dump.exe" -U postgres -h localhost -p 5432 -d hustattend --clean --if-exists --no-owner -f hustattend_dump.sql
scp .\hustattend_dump.sql root@<IP_VPS>:/opt/hustattend/
Remove-Item .\hustattend_dump.sql
```

**Bước 4 — [Trên server — cửa sổ SSH] Nạp đè vào DB Docker & kiểm tra:**

```bash
cd /opt/hustattend
docker compose -f docker-compose.prod.yml exec -T db psql -U postgres -d hustattend < hustattend_dump.sql

docker compose -f docker-compose.prod.yml exec db psql -U postgres -d hustattend -c "
  -- 2 Index đã có sẵn trong models.py nên pg_dump tự mang theo (chú thích lại để bỏ qua khi chạy):
  -- CREATE INDEX IF NOT EXISTS idx_enrollments_student ON enrollments(student_id);
  -- CREATE INDEX IF NOT EXISTS idx_attendances_class_date ON attendances(class_code, lesson_date);
  SELECT count(*) AS tong_sv, count(main_vector_image) AS sv_co_vector FROM students;
"

rm -f /opt/hustattend/hustattend_dump.sql
```

**Giải thích:**
- Vì 2 Index đã nằm sẵn trong `models.py` (và PostgreSQL máy local), file `hustattend_dump.sql` tự mang theo sẵn 2 Index này lên VPS (không cần gõ tay lại).
- **Lưu ý quan trọng:** cách này **ghi đè toàn bộ DB trên VPS bằng dữ liệu trên máy Windows** (các lượt điểm danh thử trước đó trên VPS sẽ được làm mới theo máy local — rất tiện khi chuẩn bị dữ liệu demo sạch cho đồ án).

### 6.2. Hai lệnh tiện ích nhanh trực tiếp trên VPS (không cần đẩy lại DB)

**[Trên server]** *(Đứng tại `/opt/hustattend`.)*

- **Tạo 1 buổi học demo ngay hôm nay trên VPS** để test check-in / check-out luôn:

  ```bash
  docker compose -f docker-compose.prod.yml exec backend python -m app.demo_lesson
  ```

- **Mở giao diện gõ SQL ngắn gọn ngay trên VPS** (nếu muốn kiểm tra nhanh bảng dữ liệu):

  ```bash
  docker exec -it hustattend-db-1 psql -U postgres -d hustattend
  ```
  *(Khi dấu nhắc đổi thành `hustattend=#`, bạn gõ SQL bình thường như `\dt` để xem bảng, `SELECT student_code, full_name FROM students;` để xem sinh viên; xem xong gõ `\q` rồi Enter để thoát.)*

---

## Phần 7. Bật HTTPS (SSL miễn phí) khi có tên miền

| Tình huống           | Cách dùng                                                 | Ghi chú                                                                                        |
| -------------------- | --------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| **Chưa có tên miền** | Dùng `http://<IP_VPS>`                                    | App Android đã bật `usesCleartextTraffic="true"` nên chạy được ngay, **có thể bỏ qua Phần 7**. |
| **Đã có tên miền**   | Trỏ DNS bản ghi `A` về `<IP_VPS>` và xin SSL bằng Certbot | Khuyên dùng khi bảo vệ/chạy thật để mã hóa mật khẩu, JWT & GPS trên 4G.                        |

### 7.1. Cách Tắt / Mở / Khởi động lại Nginx trong Docker (đọc trước cho dễ hiểu)

Nginx đang chạy trong 1 container Docker tên là `nginx`. Mọi lệnh điều khiển nó đều gõ **[Trên server]** tại thư mục `/opt/hustattend`:

| Bạn muốn làm gì? | Lệnh chạy **[Trên server]** tại `/opt/hustattend` | Khi nào dùng? |
|---|---|---|
| **Kiểm tra Nginx đang bật hay tắt** | `docker compose -f docker-compose.prod.yml ps` | Nhìn dòng `hustattend-nginx-1`: `Up` = đang bật, `Exited` = đang tắt |
| **Tắt tạm Nginx** | `docker compose -f docker-compose.prod.yml stop nginx` | Dùng trước khi xin/gia hạn SSL để nhường cổng `80` cho Certbot |
| **Bật lại Nginx** (nếu vừa `stop`) | `docker compose -f docker-compose.prod.yml start nginx` | Bật lại đúng container Nginx cũ (không đổi cổng/volume) |
| **Khởi động lại Nginx** | `docker compose -f docker-compose.prod.yml restart nginx` | Dùng sau khi bạn chỉ sửa nội dung file `nginx/nginx.conf` |
| **Áp dụng cấu hình mới & bật Nginx** | `docker compose -f docker-compose.prod.yml up -d` | Dùng sau khi sửa `docker-compose.prod.yml` (vd mở thêm cổng `443`) hoặc sửa `.env` |

### 7.2. Bước 1 — Trỏ tên miền về IP VPS

1. Đăng nhập trang quản lý nơi bạn mua tên miền (vd Namecheap, Cloudflare, Tenten, PA Việt Nam...).
2. Vào mục **Quản lý DNS** → thêm bản ghi loại **`A`**:
   - **Host / Name:** `@`
   - **Value / IP:** `<IP_VPS>`
3. Kiểm tra **[Trên máy cá nhân — PowerShell]** bằng lệnh:
   ```powershell
   ping tenmien-cua-ban.com
   ```
   Khi thấy dòng `Pinging tenmien-cua-ban.com [<IP_VPS>]` hiện đúng IP VPS của bạn (thường chờ 1–10 phút sau khi trỏ DNS) mới làm tiếp Bước 2.

### 7.3. Bước 2 — Tắt tạm Nginx và xin chứng chỉ SSL miễn phí (Certbot)

> **Vì sao phải tắt tạm Nginx?** Cổng `80` trên VPS chỉ cho **1 chương trình dùng tại 1 thời điểm**. Hiện container `nginx` đang giữ cổng `80`, nên phải `stop nginx` vài giây để `certbot` mượn cổng `80` xác minh với Let's Encrypt rằng bạn là chủ tên miền.

**[Trên server]** chạy lần lượt:

```bash
apt install -y certbot
cd /opt/hustattend
docker compose -f docker-compose.prod.yml stop nginx
certbot certonly --standalone -d tenmien-cua-ban.com --agree-tos -m email-cua-ban@gmail.com --non-interactive
```

**Giải thích từng lệnh:**
- `apt install -y certbot`: cài công cụ xin chứng chỉ SSL miễn phí của Let's Encrypt.
- `docker compose -f docker-compose.prod.yml stop nginx`: **tắt tạm Nginx** để trống cổng `80`.
- `certbot certonly --standalone ...`: tự mở tạm web server ở cổng `80` để xác minh tên miền (`-d`), đồng ý điều khoản (`--agree-tos`), gắn email nhận thông báo (`-m`) và không hỏi lại (`--non-interactive`).

Khi thấy dòng **`Successfully received certificate`** là thành công (2 file chứng chỉ đã nằm sẵn trong `/etc/letsencrypt/live/tenmien-cua-ban.com/`).

*(Nếu lỡ bị lỗi ở bước này và bạn muốn bật lại Web chạy tạm bằng HTTP ngay, chỉ cần gõ `docker compose -f docker-compose.prod.yml start nginx`.)*

### 7.4. Bước 3 — Cập nhật 3 file cấu hình để bật HTTPS

Bạn có thể sửa `docker-compose.prod.yml` và `nginx/nginx.conf` ngay **trên máy Windows bằng VS Code** rồi `git push` → `git pull` trên VPS (khuyên dùng cho dễ nhìn), sau đó sửa `.env` bằng `nano` trên VPS.

**1. Sửa khối `nginx:` trong `docker-compose.prod.yml`** (thêm cổng `"443:443"` và gắn thư mục chứng chỉ `/etc/letsencrypt`):

```yaml
  # 3. Container Nginx (Reverse Proxy + Vue Frontend tĩnh)
  nginx:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - /etc/letsencrypt:/etc/letsencrypt:ro
    depends_on:
      - backend
    networks:
      - hustattend_net
```

**Giải thích 2 dòng mới thêm:**
- `- "443:443"`: cổng **`443`** là **cổng chuẩn mặc định toàn cầu của HTTPS** (giống như cổng `80` là cổng mặc định của HTTP). Khi trình duyệt hoặc App Android gọi `https://tenmien-cua-ban.com` mà không ghi số cổng, máy tự động gọi vào cổng `443` → dòng này nối cổng `443` của VPS vào cổng `443` bên trong container `nginx`.
- `- /etc/letsencrypt:/etc/letsencrypt:ro`: vì `certbot` chạy trực tiếp trên Ubuntu (bên ngoài Docker), cặp file chứng chỉ SSL nằm ở thư mục `/etc/letsencrypt` trên VPS. Container `nginx` là một "hộp kín" không tự nhìn thấy file bên ngoài VPS → dòng này gắn (mount) thư mục đó vào trong container ở chế độ **chỉ đọc** (`:ro` = read-only) để Nginx đọc được chứng chỉ mà không vô tình sửa hỏng nó.

**2. Thay toàn bộ nội dung file `nginx/nginx.conf`** (nhớ thay **4 chỗ `tenmien-cua-ban.com`** bằng tên miền thật của bạn):

```nginx
# Khối 1: Ai gõ http:// sẽ tự chuyển sang https://
server {
    listen 80;
    server_name tenmien-cua-ban.com;
    return 301 https://$host$request_uri;
}

# Khối 2: Chạy chính bằng HTTPS ở cổng 443
server {
    listen 443 ssl;
    http2 on;
    server_name tenmien-cua-ban.com;

    ssl_certificate     /etc/letsencrypt/live/tenmien-cua-ban.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/tenmien-cua-ban.com/privkey.pem;

    client_max_body_size 10m;

    gzip on;
    gzip_min_length 1024;
    gzip_comp_level 5;
    gzip_types text/plain text/css application/json application/javascript text/xml image/svg+xml;

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 60s;
    }

    location /images/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }
}
```

**Giải thích các dòng HTTPS mới thêm:**
- **Khối 1 (`listen 80;` + `return 301 https://$host$request_uri;`):** vẫn giữ cổng `80` mở để ai lỡ gõ `http://...` (thiếu chữ `s`) thì Nginx tự động chuyển hướng vĩnh viễn (`301`) sang `https://...`, giữ nguyên tên miền (`$host`) và đường dẫn phía sau (`$request_uri`).
- **`listen 443 ssl;` và `http2 on;`:** bật Nginx nghe kết nối HTTPS có mã hóa ở cổng `443` và bật giao thức HTTP/2 giúp tải trang web nhanh hơn.
- **`ssl_certificate /etc/letsencrypt/live/.../fullchain.pem;`:** đây là **"thẻ chứng minh danh tính công khai"** (gồm chứng chỉ tên miền + chuỗi xác nhận của Let's Encrypt) mà Nginx gửi cho trình duyệt / App Android xem để tin cậy server và hiện ổ khóa bảo mật.
- **`ssl_certificate_key /etc/letsencrypt/live/.../privkey.pem;`:** đây là **"chìa khóa bí mật riêng"** chỉ giữ kín trên VPS, dùng để giải mã và ký xác thực kết nối HTTPS (tuyệt đối không chia sẻ file này cho ai).
- **Vì sao đường dẫn lại là `/etc/letsencrypt/live/<tên-miền>/`?** `certbot` luôn tự tạo sẵn thư mục `live/<tên-miền>/` chứa liên kết trỏ tới cặp chứng chỉ **mới nhất** — nhờ vậy sau 90 ngày khi bạn chạy `certbot renew` để gia hạn, đường dẫn trong `nginx.conf` không bao giờ phải sửa lại!

**3. Sửa dòng `FRONTEND_URL` trong `/opt/hustattend/.env` [Trên server]:**
- Chạy `nano /opt/hustattend/.env` → đổi thành `FRONTEND_URL=https://tenmien-cua-ban.com` (không có `/` ở cuối) → bấm `Ctrl+O` → Enter để lưu → `Ctrl+X` để thoát.

### 7.5. Bước 4 — Bật lại Nginx kèm HTTPS & kiểm tra

**[Trên server]** (nếu bạn vừa sửa 2 file ở Bước 3 trên máy Windows và đã `git push` thì nhớ chạy `git pull` trước):

```bash
cd /opt/hustattend
git pull   # bỏ qua dòng này nếu bạn sửa file trực tiếp trên VPS bằng nano
docker compose -f docker-compose.prod.yml up -d
docker compose -f docker-compose.prod.yml ps
```

- **Vì sao dùng `up -d` mà không dùng `start nginx`?** Vì `start nginx` chỉ bật lại container cũ (chưa mở cổng `443` và chưa gắn `/etc/letsencrypt`). Còn **`up -d`** thấy file cấu hình đã đổi nên **tự tạo lại container `nginx` mới rồi bật lên luôn** (kèm khởi động lại `backend` với `FRONTEND_URL` mới).
- **3 dấu hiệu chắc chắn Nginx đã bật lại kèm HTTPS:**
  1. Ngay khi chạy `up -d`: hiện dòng `✔ Container hustattend-nginx-1 Started`.
  2. Trong bảng `ps`: dòng `hustattend-nginx-1` có `STATUS` là **`Up ...`** và cột `PORTS` có đủ cả `0.0.0.0:80->80/tcp` lẫn **`0.0.0.0:443->443/tcp`**.
  3. Mở trình duyệt trên máy cá nhân vào **`https://tenmien-cua-ban.com`** thấy trang web mở bình thường và thanh địa chỉ hiện biểu tượng ổ khóa bảo mật!

*(Lưu ý sau 90 ngày khi chứng chỉ SSL sắp hết hạn, gia hạn lại bằng đúng 3 dòng **[Trên server]**:)*

```bash
cd /opt/hustattend
docker compose -f docker-compose.prod.yml stop nginx
certbot renew
docker compose -f docker-compose.prod.yml start nginx
```

---

## Phần 8. Cấu hình App Android trỏ về Backend trên VPS

**[Trên máy cá nhân — Android Studio / PowerShell]**

Sửa đúng **1 dòng** trong `android/app/src/main/java/com/hustattend/app/Config.kt`:

```kotlin
object Config {
    const val SERVER_URL = "http://<IP_VPS>"                // chưa có tên miền
    // const val SERVER_URL = "https://tenmien-cua-ban.com" // đã bật HTTPS (Phần 7)

    const val FACE_MODEL_FILE = "face_recognizer.tflite"
    val VN_ZONE: ZoneId = ZoneId.of("Asia/Ho_Chi_Minh")
}
```

> **2 lỗi hay mắc** (vì `Api.kt` ghép URL bằng `URL(getServerUrl() + path)`):
> 1. **KHÔNG có dấu `/` ở cuối** (`"http://1.2.3.4/"` sẽ bị lỗi `//api/...`).
> 2. **KHÔNG ghi `:8000`** (Nginx lắng nghe ở cổng `80`/`443` rồi chuyển tiếp vào Backend).

- `AndroidManifest.xml`: giữ `android:usesCleartextTraffic="true"` khi dùng `http://<IP_VPS>`; đổi thành `"false"` nếu đã bật HTTPS.
- Build lại APK bằng Android Studio (**Run**) hoặc PowerShell:

```powershell
cd d:\HEDSPI\GraduationThesis\Main\hustattend\android
$env:JAVA_HOME = "E:\Android\Android Studio\jbr"
.\gradlew.bat assembleDebug
```

- `$env:JAVA_HOME = "E:\Android\Android Studio\jbr"`: chỉ tạm cho Gradle dùng đúng JDK 25 đi kèm Android Studio (tránh lỗi Gradle cố tải JDK từ mạng).
- `.\gradlew.bat assembleDebug`: biên dịch project Android ra file cài đặt `app-debug.apk`.

Cài `android\app\build\outputs\apk\debug\app-debug.apk`, rút cáp USB, bật **4G** và kiểm thử đăng nhập, lịch học, check-in, check-out QR (không cần `adb reverse` nữa).

---

## Phần 9. Tổng hợp tối ưu đa truy cập cho quy mô tối đa ~1.000 SV

Với tối đa **~1.000 sinh viên cùng ca học**, đỉnh tải thực tế (khi quét QR trong 20 giây) khoảng **~50 req/s** — bộ cấu hình ở Phần 3–5 đã đáp ứng tốt mà **0 cần sửa logic nghiệp vụ**:

| Tầng                        | Cơ chế                                                           | Tác dụng                                                                 |
| --------------------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------ |
| **Thiết bị biên (Android)** | Chạy MobileFaceNet + căn chỉnh 5 điểm mốc + cosine ngay trên máy | Server không nhận ảnh, không chạy AI; mỗi request chỉ vài trăm byte JSON |
| **Android (`Api.kt`)**      | `connectTimeout = 10s`, `readTimeout = 30s` (có sẵn)             | Chịu được nhịp xếp hàng ngắn lúc cao điểm quét QR                        |
| **Nginx (Docker)**          | `gzip on`, `proxy_read_timeout 60s`                              | Nén JSON/Web 3–5 lần cho 4G, không ngắt sớm khi request đang chờ         |
| **Backend (Uvicorn)**       | `--workers 2` (khớp 2 vCore)                                     | **80 luồng AnyIO song song**, tối đa 30 kết nối DB mặc định              |
| **PostgreSQL (Docker)**     | `shared_buffers=256MB`, `UNIQUE` constraint + 2 Index bổ sung    | Chống ghi trùng, tăng tốc thời khóa biểu và popup giảng viên             |

### Hai chỉnh sửa nhỏ **tùy chọn** (1 dòng mỗi chỗ, không bắt buộc)

1. **`backend/app/database.py` (dòng 10)** — chống rớt kết nối DB ngầm khi chạy nhiều ngày (2 worker × 20 = 40 ≤ 100 kết nối mặc định của PostgreSQL):
   ```python
   engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=10)
   ```
2. **`backend/app/routers/student_app.py` (dòng 446)** — thêm ân hạn `10–15s` cho `verify_qr` (web vẫn ẩn QR sau 20s, server vẫn nhận request quét kịp nhưng trễ mạng 4G):
   ```python
   if get_now() > qr_code.expires_at + timedelta(seconds=10):
   ```
*(Quy trình áp dụng nếu sửa: sửa file **trên máy cá nhân** → `git commit` + `git push` → **trên server** chạy `cd /opt/hustattend && git pull && docker compose -f docker-compose.prod.yml up -d --build backend`.)*

---

## Phần 10. Sổ tay vận hành & Xử lý lỗi thường gặp

### 10.1. Lệnh Docker hàng ngày

Các lệnh dưới đây gõ **[Trên server]**, sau khi `cd /opt/hustattend`.

| Mục đích | Lệnh |
|---|---|
| Xem trạng thái 3 container | `docker compose -f docker-compose.prod.yml ps` |
| Xem log Backend / Nginx | `docker compose -f docker-compose.prod.yml logs -f backend` *(hoặc `nginx`)* |
| Xem RAM & CPU từng container | `docker stats` |
| Cập nhật code mới từ GitHub | `git pull && docker compose -f docker-compose.prod.yml up -d --build` |
| Khởi động lại riêng 1 dịch vụ | `docker compose -f docker-compose.prod.yml restart backend` |
| Dừng hệ thống (**KHÔNG mất DB**) | `docker compose -f docker-compose.prod.yml down` |
| Sao lưu DB ra file `.sql` | `docker compose -f docker-compose.prod.yml exec -T db pg_dump -U postgres hustattend > backup_$(date +%F).sql` |

> **Lưu ý khi `git pull`:** Để tránh xung đột với 4 file Docker tạo tay ở Phần 3 (`backend/Dockerfile`, `frontend/Dockerfile`, `nginx/nginx.conf`, `docker-compose.prod.yml`), khuyên bạn nên đưa luôn 4 file đó lên GitHub từ máy cá nhân ngay từ đầu.

> **Cảnh báo:** **KHÔNG** chạy `docker compose down -v` trên VPS thật — cờ `-v` sẽ xóa sạch Volume `pgdata` (mất toàn bộ dữ liệu PostgreSQL).

### 10.2. Xử lý 6 lỗi thường gặp

| Triệu chứng | Nguyên nhân | Cách khắc phục |
|---|---|---|
| **502 Bad Gateway** | `backend` chưa khởi động xong hoặc crash | Xem `docker compose -f docker-compose.prod.yml logs backend` |
| Backend báo `Connection refused` tới `5432` | `.env` ghi nhầm `@localhost:5432` thay vì `@db:5432` | Sửa `DATABASE_URL` thành `...@db:5432/hustattend` rồi `up -d backend` |
| Trình duyệt báo **lỗi CORS** | `FRONTEND_URL` không khớp URL trình duyệt hoặc dư `/` cuối | Sửa đúng `http://<IP_VPS>` hoặc `https://tenmien.com`, `restart backend` |
| Bấm **F5** ở `/login` bị **404** | Thiếu `try_files $uri $uri/ /index.html;` | Kiểm tra block `location /` trong `nginx.conf` và `restart nginx` |
| Không hiện ảnh sinh viên | Thiếu `image/students/` trên VPS hoặc thiếu `location /images/` | Kiểm tra `ls /opt/hustattend/image/students/` và volume `./image:/workspace/image:ro` |
| App Android báo *"Không kết nối được máy chủ"* | `SERVER_URL` dư `/` cuối, ghi nhầm `:8000`, hoặc UFW chưa mở `80`/`443` | Sửa `Config.kt`, build lại APK; kiểm tra `ufw status` |

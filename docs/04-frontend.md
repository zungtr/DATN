# Bài 4. Frontend (Vue 3)

Mục tiêu: hiểu cách Vue vẽ giao diện từ dữ liệu, nắm cây component của trang web, và đọc hiểu từng file
trong `frontend/src/`.

---

## 1. Vue 3 trong 15 phút

### 1.1. 1 file `.vue` = 1 component, gồm 2 phần

```vue
<script setup lang="ts">
// Phần LOGIC: khai báo dữ liệu, hàm
import { ref, computed } from 'vue'

const count = ref(0)                          // dữ liệu "phản ứng"
const doubled = computed(() => count.value * 2) // giá trị tự tính lại khi count đổi

function increase() {
  count.value++                              // trong <script> phải viết .value
}
</script>

<template>
  <!-- Phần GIAO DIỆN: HTML + cú pháp của Vue -->
  <button @click="increase">Đã bấm {{ count }} lần (gấp đôi: {{ doubled }})</button>
  <!-- trong <template> KHÔNG viết .value, Vue tự lấy -->
</template>
```

Không cần `document.getElementById(...).innerText = ...`. Bạn chỉ **đổi dữ liệu**, Vue **tự vẽ lại** phần
giao diện liên quan. Đó là ý nghĩa của "reactive".

### 1.2. Các công cụ reactive dùng trong project

| Công cụ | Dùng khi | Ví dụ trong project |
|---|---|---|
| `ref(giá_trị)` | 1 giá trị đơn (số, chuỗi, object) | `const loading = ref(false)` |
| `reactive({...})` | 1 object nhiều trường, sửa trực tiếp các trường | `auth` trong `auth.ts`, `drafts` trong `LessonModal.vue` |
| `computed(() => ...)` | giá trị **tính ra** từ dữ liệu khác, tự tính lại | `visibleRows` (danh sách sinh viên sau khi lọc) |
| `watch(nguồn, hàm)` | **làm 1 việc** (gọi API...) mỗi khi dữ liệu đổi | `LessonModal` tải lại khi `scheduleId` đổi |

### 1.3. Cú pháp trong `<template>`

| Cú pháp | Ý nghĩa | Ví dụ |
|---|---|---|
| `{{ x }}` | in giá trị ra | `{{ lesson.class_code }}` |
| `:thuoc_tinh="x"` | gán thuộc tính bằng biểu thức JS | `:lesson="lesson"`, `:class="..."` |
| `@su_kien="ham"` | bắt sự kiện | `@click="startEditing"` |
| `v-if` / `v-else-if` / `v-else` | hiện có điều kiện | `v-if="loading"` |
| `v-for` | lặp | `v-for="row in visibleRows" :key="row.student_id"` |
| `v-model` | ràng buộc 2 chiều với ô nhập | `v-model="searchText"` |
| `@click.stop` | bắt sự kiện và **không** cho lan lên thẻ cha | nút QR nằm trong ô buổi học |

`:key` trong `v-for` giúp Vue biết dòng nào là dòng nào khi danh sách thay đổi, luôn nên có.

### 1.4. Component cha - con: props xuống, emit lên

```mermaid
flowchart LR
    Cha["HomeView.vue (cha)"] -- "props: :lesson='lesson'" --> Con["QrButton.vue (con)"]
    Con -- "emit('open', lesson)" --> Cha
```

```vue
<!-- QrButton.vue (con) -->
<script setup lang="ts">
const props = defineProps<{ lesson: Lesson }>()        // nhận dữ liệu từ cha
const emit = defineEmits<{ open: [lesson: Lesson] }>() // khai báo sự kiện gửi lên cha
</script>
<template>
  <button @click="emit('open', lesson)">Mở QR</button>
</template>

<!-- Cha dùng con -->
<QrButton :lesson="lesson" @open="qrLesson = $event" />
<!-- $event = tham số con gửi lên (ở đây là lesson) -->
```

Quy tắc: **con không tự sửa props**. Muốn đổi gì thì emit lên để cha sửa. Nhờ vậy dữ liệu chỉ có 1 "chủ".

### 1.5. `<slot />` và `<Teleport>`

- `BaseModal.vue` có `<slot />`: chỗ trống để component cha nhét nội dung vào. Mọi popup đều dùng chung
  1 khung nền tối + hộp trắng, chỉ khác nội dung. Có prop `closeOnBackdrop` (mặc định `true`): bấm nền tối thì
  đóng popup (trừ khi bấm vào thanh cuộn); riêng `QrModal` đặt `false` để chỉ đóng bằng nút ✕, tránh đóng nhầm
  mất mã QR.
- `<Teleport to="body">`: đưa popup ra thẳng thẻ `<body>` để không bị các thẻ cha (có `overflow: hidden`) cắt mất.

---

## 2. Khởi động: từ `index.html` đến trang chủ

1. Trình duyệt tải `index.html`, trong đó có `<div id="app"></div>` và `<script src="/src/main.ts">`.
2. `main.ts`: `createApp(App)` → `app.use(router)` → `app.mount('#app')`.
3. `App.vue` chỉ có `<RouterView />`: chỗ router đặt trang ứng với đường dẫn hiện tại.
4. `router.ts`: `/login` → `LoginView`, `/` → `HomeView`. Hàm `router.beforeEach` chạy **trước mỗi lần chuyển trang**:
   - chưa có token mà vào `/` → đá về `/login`;
   - đã có token mà vào `/login` → chuyển về `/`;
   - có token nhưng chưa có `auth.me` (vừa tải lại trang) → gọi `loadMe()`; lỗi thì đăng xuất.

---

## 3. Các file dùng chung (không phải component)

| File | Nội dung |
|---|---|
| `types.ts` | `interface` mô tả dữ liệu backend trả về. **Phải khớp với `schemas.py`.** Sửa 1 bên thì sửa cả bên kia. |
| `api.ts` | 1 hàm cho mỗi API (`getTimetable`, `getLessonDetail`, `updateAttendance`, `openQr`...). Có 2 "interceptor": trước mỗi request gắn token; sau mỗi response nếu lỗi 401 thì xóa token và về trang đăng nhập. `getErrorMessage()` lấy câu lỗi `detail` từ backend. |
| `auth.ts` | `auth = reactive({ token, me })` dùng chung toàn trang; hàm `login`, `loadMe`, `logout`, `getDisplayName`. Token lưu trong `localStorage` nên tải lại trang vẫn còn đăng nhập. |
| `clock.ts` | Đồng hồ `now` (mili-giây) tăng mỗi giây. `syncWithServer(server_time)` tính độ lệch với giờ máy chủ, để nút "Mở QR" bật đúng giờ kể cả khi đồng hồ máy tính giảng viên chạy sai. |
| `utils.ts` | Hàm thuần (không gọi API, không có giao diện): tên trạng thái, định dạng ngày giờ theo giờ VN, tính tiết học, `getPhase` (sắp diễn ra / đang học / đã kết thúc), bỏ dấu tiếng Việt để tìm kiếm. |

**Vì sao phải tự đổi sang giờ Việt Nam?** Backend trả thời điểm dạng `2026-11-16T06:45:00+07:00`.
Nếu máy tính giảng viên đặt múi giờ khác, `new Date(...).getHours()` sẽ ra giờ khác. `utils.ts` dùng
`Intl.DateTimeFormat` với `timeZone: 'Asia/Ho_Chi_Minh'` để luôn hiện đúng giờ Việt Nam.

**Tiết học**: `periodText('06:45:00', '10:05:00')` tra 2 mảng `PERIOD_STARTS`, `PERIOD_ENDS` (khung giờ tiết
của trường) để ra "Tiết 1 - 4 (06:45 - 10:05)".

---

## 4. Cây component

```mermaid
flowchart TD
    App --> LoginView
    App --> HomeView
    LoginView --> LogoMark1[LogoMark]
    HomeView --> AppHeader --> LogoMark
    HomeView --> WeekCalendar
    HomeView --> MonthCalendar
    HomeView --> ClassTable
    HomeView --> ClassLessonsModal
    HomeView --> LessonModal
    HomeView --> QrModal
    WeekCalendar --> PhaseBadge & LessonCounts & QrButton
    MonthCalendar --> PhaseBadge2[PhaseBadge] & LessonCounts2[LessonCounts] & QrButton2[QrButton]
    ClassLessonsModal --> BaseModal1[BaseModal]
    LessonModal --> BaseModal2[BaseModal]
    LessonModal --> AttendancePopover
    LessonModal --> StudentModal --> BaseModal3[BaseModal]
    LessonModal --> StatusIcon
    QrModal --> BaseModal4[BaseModal]
    LessonCounts --> StatusIcon2[StatusIcon]
```

**`HomeView` là "bộ não"**: giữ dữ liệu thời khóa biểu và biết popup nào đang mở. Các component con chỉ
nhận dữ liệu (props) và báo sự kiện (emit). Ví dụ bấm 1 buổi học ở `WeekCalendar`:

```
WeekCalendar  --emit('open', lesson)-->  HomeView.showLesson(lesson)
HomeView      openLesson = { scheduleId, lessonDate }
HomeView      --props schedule-id, lesson-date-->  LessonModal
LessonModal   watch thấy props đổi -> gọi API getLessonDetail -> vẽ bảng
```

3 popup ở `HomeView` dùng `zIndex` khác nhau để chồng lên nhau đúng thứ tự:
`ClassLessonsModal` (40) < `LessonModal` (50) < `StudentModal` (60) < ô chi tiết điểm danh (70) < `QrModal` (80).

---

## 5. Đọc từng component

### 5.1. `views/LoginView.vue`
Form 2 ô dùng `v-model`. `@submit.prevent="handleSubmit"`: `.prevent` chặn trình duyệt tải lại trang khi submit.
`handleSubmit` gọi `login()` trong `auth.ts`; lỗi thì hiện `getErrorMessage(error)`.

### 5.2. `views/HomeView.vue`
- Dữ liệu: `terms`, `selectedTermCode`, `timetable`, `viewMode` ('calendar' / 'classes'), `calendarType` ('week' / 'month'),
  `selectedDate`, `shownMonth`, và 3 biến popup `openClass`, `openLesson`, `qrLesson`.
- `onMounted`: tải danh sách kỳ và thời khóa biểu, rồi đặt `setInterval` tải lại ngầm mỗi 60 giây
  (`onUnmounted` hủy hẹn giờ khi rời trang).
- `loadTimetable(silent)`: gọi API; nếu vừa đổi kỳ thì nhảy lịch tới hôm nay (kỳ hiện tại) hoặc ngày đầu kỳ.
- `filteredLessons`, `filteredClasses` (computed): lọc theo ô tìm kiếm, không phân biệt dấu.
- `lessonsOfWeek` (computed): buổi học trong 7 ngày từ `weekStart`.
- Sau khi đóng QR (`closeQr`) hoặc lưu điểm danh (`@updated`) thì tải lại ngầm để số liệu mới.

### 5.3. `components/WeekCalendar.vue`
Lưới 8 cột (1 cột giờ + 7 ngày). Mỗi buổi học là 1 thẻ `div` định vị tuyệt đối:

```
top    = (phút bắt đầu - 5 giờ * 60) * 1.05 px     // lịch bắt đầu từ 5:00, mỗi phút cao 1.05 px
height = (phút kết thúc - phút bắt đầu) * 1.05 px
```

Nếu nhiều buổi trùng giờ (admin xem nhiều giảng viên), `boxesByDay` tìm các buổi chồng nhau và chia đều bề
ngang: 2 buổi trùng → mỗi buổi rộng 50%, buổi thứ 2 lệch trái 50%.

**Cuộn linh hoạt**: khung lịch có `overflow-auto` và cao tối đa `100vh - 120px`, nên cuộn được cả ngang lẫn dọc
ngay trong khung. Hàng tên ngày dùng `sticky top-0` (luôn dính ở trên), cột giờ dùng `sticky left-0` (luôn dính bên trái).

**Buổi học ngắn** (1-2 tiết) không đủ chỗ cho hết chữ. Thẻ có `minHeight` = `maxHeight` = chiều cao theo thời lượng,
chữ thừa thì bị ẩn (`overflow-hidden`). Khi di chuột vào, class `hover:!max-h-none` bỏ giới hạn chiều cao
và `hover:min-w-[230px]` cho thẻ rộng ra, nên đọc được hết nội dung.

### 5.4. `components/MonthCalendar.vue`
Lưới 42 ô (6 tuần) bắt đầu từ thứ Hai của tuần chứa ngày mùng 1. Ngày có buổi học có chấm vàng.
Bên phải liệt kê buổi học của ngày đang chọn. Chọn ngày thì `emit('select', day)`, đổi tháng thì `emit('changeMonth', ±1)`.

### 5.5. `components/ClassTable.vue` và `ClassLessonsModal.vue`
Bảng các lớp; "Xem chi tiết" → popup 18 dòng (18 tuần) của lớp đó. Popup tự cuộn tới buổi sắp tới gần nhất:
sau `await nextTick()` (chờ Vue vẽ xong) thì tìm dòng có thuộc tính `data-next` và gọi `scrollIntoView`.
Cả popup là 1 vùng cuộn: phần tiêu đề đỏ cuộn đi cùng bảng, chỉ dòng tiêu đề cột (`thead sticky top-0`) dính lại ở trên.

### 5.6. `components/LessonModal.vue`: popup điểm danh (file quan trọng nhất)

**Tải dữ liệu**: `watch` theo cặp `[scheduleId, lessonDate]` → `loadDetail()`.

**Bố cục cuộn**: tiêu đề, thông tin buổi học, thanh công cụ và bảng sinh viên nằm chung trong 1 khung `overflow-auto`,
nên cuộn xuống thì phần tiêu đề trôi đi, nhường chỗ cho bảng. Dòng tiêu đề cột của bảng (`thead sticky top-0`)
luôn dính ở trên. Thanh "Lưu thay đổi" nằm ngoài khung cuộn nên luôn hiện ở đáy popup khi đang sửa.

**Bảng sinh viên**: `visibleRows` = sinh viên sau khi lọc ô tìm kiếm. 4 cột cuối là `row.totals.present`,
`.late`, `.absent`, `.excused`; ô trùng trạng thái buổi này được tô màu.

**Mini popup các ngày**: mỗi con số thống kê được bọc trong `<div class="group relative">`. Bên trong có 1 khung
`absolute right-full hidden group-hover:block`, tức là chỉ hiện khi di chuột vào con số, nằm ngay bên trái con số.
Không cần JavaScript để bật/tắt hay tính tọa độ. Khoảng đệm `pr-1` trong suốt giúp rê chuột từ số sang popup không bị tắt.
Mỗi dòng gồm icon, ngày và tuần, lấy từ `datesOf(row, status)` (lọc `row.history`). Bấm 1 ngày thì gán `otherLessonDate` →
hiện **một `LessonModal` khác lồng bên trong** (component tự gọi chính nó), `zIndex` cao hơn 2 nên đè lên trên.
Đóng popup đó thì quay về buổi đang xem. Dùng `v-if` để chỉ tạo khi cần, nếu không sẽ lồng vô hạn; vì được tạo lúc
đã có sẵn props nên `onMounted(loadDetail)` tự tải dữ liệu.

**Chế độ sửa** dùng "bản nháp" (`drafts`): chưa gửi gì lên server cho tới khi bấm "Lưu thay đổi".

```
drafts = { "id-sinh-vien-A": { status: 'EXCUSED', checkIn: '', checkOut: '', reason: '' }, ... }
```

| Hàm | Làm gì |
|---|---|
| `chooseStatus(row, status)` | bấm 1 trong 4 nút trạng thái → tạo hoặc sửa bản nháp của sinh viên đó |
| `shownStatus(row)` | trạng thái đang hiện: ưu tiên bản nháp, không có thì lấy từ server |
| `isChanged(row)` | bản nháp có khác dữ liệu gốc không (admin so thêm giờ và lý do) |
| `changes` (computed) | danh sách thay đổi thật sự để gửi lên; giảng viên chỉ gửi `status`, admin gửi thêm 3 trường |
| `saveChanges()` | gọi `updateAttendance`, backend trả về dữ liệu mới → gán lại `detail` → thoát chế độ sửa |

Admin có thêm 1 dòng phụ dưới mỗi sinh viên đang sửa, với ô `type="time"` cho giờ check-in/check-out
và ô lý do xin nghỉ. Dòng phụ chỉ hiện khi `editing && detail.is_admin && drafts[row.student_id]`.

> Frontend ẩn ô sửa giờ với giảng viên chỉ để **dễ nhìn**. Backend mới là nơi **chặn thật**: giảng viên có gửi
> giờ lên thì `update_attendance` cũng bỏ qua (xem test `test_lecturer_updates_status`).

### 5.7. `components/AttendancePopover.vue`
Ô nhỏ hiện khi bấm biểu tượng trạng thái. Nhận `anchor` = vị trí nút vừa bấm (`getBoundingClientRect()`), tính
`left/top` để đặt ô ngay dưới nút (sát mép dưới thì đặt lên trên). Một lớp trong suốt phủ cả màn hình:
bấm ra ngoài thì đóng.

Phần **lý do xin nghỉ** và **minh chứng** chỉ hiện khi kết quả đang hiển thị là "Vắng có phép"
(`row.status === 'EXCUSED'`). Nếu giảng viên sửa sang kết quả khác thì 2 dòng này bị ẩn. Dữ liệu vẫn giữ nguyên
trong database, nên nếu sửa lại thành "Vắng có phép" thì lý do và minh chứng hiện lại.

### 5.8. `components/StudentModal.vue`
`watch(studentId)` → gọi `getStudent`. Ảnh dùng thẳng `<img :src="student.photo_url">` (đường dẫn `/images/...`
được Vite chuyển sang backend). Không có ảnh thì hiện chữ cái đầu của tên.

### 5.9. `components/QrButton.vue`: nút có 5 trạng thái

```mermaid
stateDiagram-v2
    [*] --> waiting: trước giờ tan học - 5 phút
    waiting --> ready: tới giờ tan học - 5 phút
    ready --> showing: giảng viên bấm Mở QR
    showing --> used: sau 20 giây
    ready --> closed: quá giờ tan học + 5 phút mà chưa mở
```

`state` là 1 `computed` phụ thuộc vào `now` (đồng hồ chung). Đồng hồ tăng mỗi giây → `state` tự tính lại →
nút tự đổi giao diện, không cần code nào "bật" nút cả.

### 5.10. `components/QrModal.vue`
Mở popup → gọi `openQr` → nhận chuỗi `code` → thư viện `qrcode` vẽ thành ảnh (`QRCode.toDataURL`) →
gán vào `<img>`. `secondsLeft` (computed theo `now`) đếm ngược; vòng tròn đếm ngược là 1 `<circle>` SVG
với `stroke-dashoffset` giảm dần. Hết giờ → làm mờ QR, hiện thông báo "Mỗi buổi học chỉ mở QR 1 lần...".

### 5.11. Các component nhỏ
`StatusIcon` (4 biểu tượng trạng thái theo đúng yêu cầu, thêm hình tròn xanh không có tích cho `CHECKED_IN` = đã check-in, chờ check-out), `PhaseBadge` (nhãn Sắp diễn ra / Đang học / Đã kết thúc),
`LessonCounts` (✓ 6 late 1 ✗ 0 ● 1), `BaseModal` (khung popup), `AppHeader` (thanh trên cùng, nút đăng xuất),
`LogoMark` (logo, thiếu file `public/logo.png` thì vẽ logo tạm).

---

## 6. Đọc class Tailwind CSS

Project không viết CSS riêng cho từng component mà dùng các class có sẵn của Tailwind. Đọc tên là hiểu:

| Class | Nghĩa |
|---|---|
| `flex`, `grid`, `items-center`, `justify-between`, `gap-3` | bố cục flexbox / grid, khoảng cách giữa các phần tử |
| `px-4 py-2` | padding ngang 4 đơn vị (1rem), dọc 2 đơn vị |
| `mt-6`, `mb-4` | margin trên / dưới |
| `w-52`, `h-10`, `max-w-7xl` | rộng, cao, rộng tối đa |
| `text-sm`, `text-lg`, `font-semibold` | cỡ chữ, độ đậm |
| `text-slate-500`, `bg-brand-600`, `border-slate-200` | màu chữ, nền, viền (`brand` là màu đỏ của trường, khai báo trong `style.css`) |
| `rounded-lg`, `shadow-sm`, `ring-2` | bo góc, đổ bóng, viền ngoài |
| `hover:bg-slate-100` | khi rê chuột thì đổi nền |
| `sm:`, `md:`, `lg:` | chỉ áp dụng khi màn hình rộng từ cỡ đó trở lên |

---

## 7. Lỗi thường gặp

| Hiện tượng | Nguyên nhân |
|---|---|
| Trang trắng, F12 → Console báo lỗi đỏ | Lỗi JavaScript; đọc dòng lỗi để biết file nào |
| "Không kết nối được máy chủ" | Backend chưa chạy (`uvicorn app.main:app --reload`) |
| Đăng nhập xong bị đá ra ngay | Token không hợp lệ; xóa `localStorage` (F12 → Application) rồi đăng nhập lại |
| Sửa `schemas.py` xong frontend hiện `undefined` | Quên sửa `types.ts` cho khớp |
| `npm run build` báo lỗi kiểu (TS2322...) | Dữ liệu không khớp kiểu khai báo trong `types.ts` |

## Câu hỏi tự kiểm tra

1. `ref` và `computed` khác nhau thế nào? Vì sao `visibleRows` là `computed` chứ không phải `ref`?
2. Vì sao `QrButton` không tự mở `QrModal` mà phải `emit('qr')` lên `HomeView`?
3. Giảng viên bấm 3 nút trạng thái rồi bấm "Hủy". Có request nào gửi lên backend không? Vì sao?
4. Nút "Mở QR" tự sáng lên lúc 10:00 dù không ai tải lại trang. Giải thích cơ chế (gợi ý: `clock.ts` + `computed`).
5. Thêm cột "Giờ check-in" vào bảng sinh viên của `LessonModal`. Cần sửa những chỗ nào? (Gợi ý: dữ liệu đã có sẵn trong `row.attendance`.)

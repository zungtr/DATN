// ĐỒNG HỒ DÙNG CHUNG, cập nhật mỗi giây.
// `now` là số mili-giây (giống Date.now()). Đồng hồ được chỉnh theo giờ của máy chủ,
// để nút "Mở QR" bật đúng lúc kể cả khi đồng hồ máy tính của giảng viên bị lệch.
import { ref } from 'vue'

let difference = 0 // giờ máy chủ - giờ máy tính (mili-giây)

export const now = ref(Date.now())

// Gọi mỗi khi nhận được server_time từ backend
export function syncWithServer(serverTime: string) {
  difference = new Date(serverTime).getTime() - Date.now()
  now.value = Date.now() + difference
}

setInterval(() => {
  now.value = Date.now() + difference
}, 1000)

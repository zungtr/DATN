// TRẠNG THÁI ĐĂNG NHẬP DÙNG CHUNG CHO CẢ TRANG WEB
// reactive(): khi auth.token hoặc auth.me thay đổi, các component đang hiển thị chúng sẽ tự vẽ lại.
import { reactive } from 'vue'
import { getMe, loginApi } from './api'
import type { Me } from './types'

export const auth = reactive({
  token: localStorage.getItem('token'), // token lưu trong trình duyệt, tải lại trang vẫn còn
  me: null as Me | null, // thông tin người đang đăng nhập
})

export async function login(username: string, password: string) {
  const token = await loginApi(username, password)
  localStorage.setItem('token', token)
  auth.token = token
  auth.me = await getMe()
}

export async function loadMe() {
  auth.me = await getMe()
}

// Đăng xuất: chỉ cần xóa token, không cần gọi backend
export function logout() {
  localStorage.removeItem('token')
  auth.token = null
  auth.me = null
}

// Tên hiển thị kèm học vị, vd "TS. Trần Quang Minh"
export function getDisplayName(): string {
  if (auth.me === null) return ''
  if (auth.me.academic_title) return auth.me.academic_title + ' ' + auth.me.full_name
  return auth.me.full_name
}

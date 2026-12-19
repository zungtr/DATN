// GỌI API CỦA BACKEND
// Mọi đường dẫn bắt đầu bằng /api/... Khi chạy `npm run dev`, Vite tự chuyển tiếp các request này
// sang backend ở http://localhost:8000 (xem phần proxy trong vite.config.ts).
import axios from 'axios'
import type {
  AttendanceChange,
  LessonDetail,
  Me,
  QrResult,
  StudentProfile,
  Term,
  Timetable,
} from './types'

const http = axios.create({ timeout: 20000 })

// Trước khi gửi mỗi request: gắn token đăng nhập vào header Authorization
http.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = 'Bearer ' + token
  }
  return config
})

// Sau khi nhận mỗi response: nếu lỗi 401 (token hết hạn) thì xóa token và quay về trang đăng nhập
http.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginRequest = error.config?.url === '/api/auth/login'
    if (error.response?.status === 401 && !isLoginRequest) {
      localStorage.removeItem('token')
      window.location.href = '/login?expired=1'
    }
    return Promise.reject(error)
  },
)

// Lấy câu thông báo lỗi từ backend (FastAPI trả lỗi dạng { "detail": "..." })
export function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return 'Đã có lỗi xảy ra'
  }
  if (!error.response) {
    return 'Không kết nối được máy chủ. Hãy kiểm tra backend đã chạy chưa.'
  }
  const detail = error.response.data?.detail
  if (typeof detail === 'string') {
    return detail
  }
  return 'Đã có lỗi xảy ra (mã lỗi ' + error.response.status + ')'
}

// ---------------- Đăng nhập ----------------
export async function loginApi(username: string, password: string): Promise<string> {
  // API đăng nhập nhận dữ liệu dạng form, không phải JSON
  const form = new URLSearchParams()
  form.append('username', username)
  form.append('password', password)
  const response = await http.post('/api/auth/login', form)
  return response.data.access_token
}

export async function getMe(): Promise<Me> {
  const response = await http.get('/api/auth/me')
  return response.data
}

// ---------------- Thời khóa biểu ----------------
export async function getTerms(): Promise<Term[]> {
  const response = await http.get('/api/terms')
  return response.data
}

export async function getTimetable(termCode: string | null): Promise<Timetable> {
  const params = termCode ? { term_code: termCode } : {}
  const response = await http.get('/api/timetable', { params })
  return response.data
}

// ---------------- Buổi học ----------------
export async function getLessonDetail(classCode: string, lessonDate: string): Promise<LessonDetail> {
  const response = await http.get(`/api/lessons/${classCode}/${lessonDate}`)
  return response.data
}

export async function updateAttendance(
  classCode: string,
  lessonDate: string,
  changes: AttendanceChange[],
): Promise<LessonDetail> {
  const response = await http.put(`/api/lessons/${classCode}/${lessonDate}/attendance`, { changes })
  return response.data
}

export async function openQr(classCode: string, lessonDate: string): Promise<QrResult> {
  const response = await http.post(`/api/lessons/${classCode}/${lessonDate}/qr`)
  return response.data
}

// ---------------- Sinh viên ----------------
export async function getStudent(studentId: string): Promise<StudentProfile> {
  const response = await http.get(`/api/students/${studentId}`)
  return response.data
}

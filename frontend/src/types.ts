// KIỂU DỮ LIỆU NHẬN TỪ BACKEND (khớp với backend/app/schemas.py)
// Ngày dạng chuỗi 'YYYY-MM-DD', giờ dạng 'HH:MM:SS', thời điểm dạng ISO '2026-11-16T06:45:00+07:00'

// CHECKED_IN = đã check-in (đúng giờ hoặc muộn), đang chờ check-out (chỉ để hiển thị, giảng viên không chọn được)
export type AttendanceStatus = 'PRESENT' | 'LATE' | 'ABSENT' | 'EXCUSED' | 'CHECKED_IN'

export interface Me {
  username: string
  full_name: string
  academic_title: string | null
  gender: string
  date_of_birth: string
  phone: string
  email: string
  department: string
  is_admin: boolean
}

export interface Term {
  code: string
  name: string
  start_date: string
  end_date: string
  total_weeks: number
  is_current: boolean
}

// 1 lớp học (lịch học cố định hằng tuần)
export interface ClassInfo {
  class_code: string // mã lớp, cũng là khóa chính
  class_type: string
  course_code: string
  course_name: string
  credits: number
  room_code: string
  weekday: number // 1 = thứ Hai ... 7 = Chủ nhật
  start_time: string
  end_time: string
  instructor_name: string
  student_count: number
}

export interface StatusCount {
  present: number
  late: number
  absent: number
  excused: number
  checked_in: number
  not_yet: number
}

// 1 buổi học = 1 lớp ở 1 tuần cụ thể
export interface Lesson {
  schedule_id: string
  class_code: string
  class_type: string
  course_code: string
  course_name: string
  room_code: string
  instructor_name: string
  week: number
  lesson_date: string
  start_time: string
  end_time: string
  start_at: string
  end_at: string
  student_count: number
  counts: StatusCount
  qr_open_at: string
  qr_close_at: string
  qr_opened_at: string | null
  qr_expires_at: string | null
}

export interface Timetable {
  term: Term | null
  current_week: number | null
  server_time: string
  classes: ClassInfo[]
  lessons: Lesson[]
}

export interface AttendanceInfo {
  status: AttendanceStatus
  recorded_at: string
  check_in_time: string | null
  check_out_time: string | null
  leave_reason: string | null
  leave_evidence_url: string | null
  updated_by_name: string | null
}

// Kết quả điểm danh của 1 sinh viên ở 1 buổi đã qua
export interface StatusHistoryItem {
  lesson_date: string // 'YYYY-MM-DD'
  week: number
  status: AttendanceStatus
}

export interface LessonStudentRow {
  student_id: string
  student_code: string
  full_name: string
  status: AttendanceStatus | null // null = chưa điểm danh
  attendance: AttendanceInfo | null
  totals: StatusCount
  history: StatusHistoryItem[] // từng buổi đã có kết quả, từ tuần 1 đến buổi đang xem
}

export interface LessonDetail extends Lesson {
  lessons_so_far: number
  can_edit: boolean
  edit_message: string | null
  is_admin: boolean
  server_time: string
  students: LessonStudentRow[]
}

// Dữ liệu gửi lên khi sửa điểm danh (3 trường cuối chỉ admin mới gửi)
export interface AttendanceChange {
  student_id: string
  status: AttendanceStatus
  check_in_time?: string | null
  check_out_time?: string | null
  leave_reason?: string | null
}

export interface StudentProfile {
  id: string
  student_code: string
  full_name: string
  gender: string
  date_of_birth: string
  phone: string
  school_email: string
  personal_email: string | null
  training_unit: string
  education_program: string
  major: string
  training_class: string
  cohort: string
  photo_url: string | null
}

export interface QrResult {
  code: string
  opened_at: string
  expires_at: string
  lifetime_seconds: number
  server_time: string
}

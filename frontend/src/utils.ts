// CÁC HÀM TIỆN ÍCH: định dạng ngày giờ, tên trạng thái, tiết học...
// Mọi giờ giấc đều hiển thị theo giờ Việt Nam, kể cả khi máy tính đặt múi giờ khác.
import type { AttendanceStatus, Lesson, StatusCount } from './types'

// ---------------- Trạng thái điểm danh ----------------
// 4 trạng thái giảng viên được chọn khi sửa (không có CHECKED_IN)
export const STATUS_LIST: AttendanceStatus[] = ['PRESENT', 'LATE', 'ABSENT', 'EXCUSED']

export const STATUS_LABEL: Record<AttendanceStatus, string> = {
  PRESENT: 'Có mặt đúng giờ',
  LATE: 'Đi muộn',
  ABSENT: 'Vắng không phép',
  EXCUSED: 'Vắng có phép',
  CHECKED_IN: 'Đã check-in, chờ check-out',
}

export const STATUS_SHORT_LABEL: Record<AttendanceStatus, string> = {
  PRESENT: 'Đúng giờ',
  LATE: 'Muộn',
  ABSENT: 'Vắng KP',
  EXCUSED: 'Vắng CP',
  CHECKED_IN: 'Đã check-in',
}

// Tên trường tương ứng trong StatusCount, vd PRESENT -> counts.present
export const STATUS_COUNT_KEY: Record<AttendanceStatus, keyof StatusCount> = {
  PRESENT: 'present',
  LATE: 'late',
  ABSENT: 'absent',
  EXCUSED: 'excused',
  CHECKED_IN: 'checked_in',
}

// ---------------- Ngày và giờ ----------------
// Vị trí 0 bỏ trống để WEEKDAY_NAMES[1] = 'Thứ 2' (thứ Hai), khớp với weekday của backend
export const WEEKDAY_NAMES = ['', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7', 'Chủ nhật']

const VN_TIMEZONE = 'Asia/Ho_Chi_Minh'

// Công cụ có sẵn của trình duyệt để đổi thời điểm sang giờ Việt Nam
const vnFormatter = new Intl.DateTimeFormat('en-GB', {
  timeZone: VN_TIMEZONE,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hour12: false,
})

// Tách 1 thời điểm thành ngày 'YYYY-MM-DD' và giờ 'HH:MM:SS' theo giờ Việt Nam
function toVietnamTime(moment: string | number): { date: string; time: string } {
  const parts: Record<string, string> = {}
  for (const part of vnFormatter.formatToParts(new Date(moment))) {
    parts[part.type] = part.value
  }
  const hour = parts.hour === '24' ? '00' : parts.hour
  return {
    date: `${parts.year}-${parts.month}-${parts.day}`,
    time: `${hour}:${parts.minute}:${parts.second}`,
  }
}

// Ngày 'YYYY-MM-DD' (giờ Việt Nam) của 1 thời điểm
export function vnDateOf(moment: string | number): string {
  return toVietnamTime(moment).date
}

// Số phút tính từ 0 giờ (giờ Việt Nam) của 1 thời điểm, vd 06:45 -> 405
export function vnMinutesOf(moment: string | number): number {
  return toMinutes(toVietnamTime(moment).time)
}

// '2026-11-16T06:45:00+07:00' -> '06:45'
export function formatTime(moment: string | null): string {
  if (!moment) return '—'
  return toVietnamTime(moment).time.slice(0, 5)
}

// '2026-11-16T06:45:12+07:00' -> '06:45:12'
export function formatTimeWithSeconds(moment: string | null): string {
  if (!moment) return '—'
  return toVietnamTime(moment).time
}

// '2026-11-16' -> '16/11/2026'
export function formatDate(date: string | null): string {
  if (!date) return '—'
  const [year, month, day] = date.slice(0, 10).split('-')
  return `${day}/${month}/${year}`
}

// thời điểm -> '06:45 16/11/2026'
export function formatDateTime(moment: string | null): string {
  if (!moment) return '—'
  return formatTime(moment) + ' ' + formatDate(vnDateOf(moment))
}

// '06:45:00' -> '06:45'
export function shortTime(time: string): string {
  return time.slice(0, 5)
}

// '06:45:00' -> 405 (số phút tính từ 0 giờ)
export function toMinutes(time: string): number {
  const [hour, minute] = time.split(':')
  return Number(hour) * 60 + Number(minute)
}

// Cộng thêm số ngày vào ngày 'YYYY-MM-DD'
export function addDays(date: string, days: number): string {
  const [year, month, day] = date.split('-').map(Number)
  const result = new Date(Date.UTC(year, month - 1, day + days))
  return result.toISOString().slice(0, 10)
}

// Thứ của 1 ngày: 1 = thứ Hai ... 7 = Chủ nhật
export function weekdayOf(date: string): number {
  const [year, month, day] = date.split('-').map(Number)
  const jsDay = new Date(Date.UTC(year, month - 1, day)).getUTCDay() // JavaScript: 0 = Chủ nhật
  return jsDay === 0 ? 7 : jsDay
}

// Ngày thứ Hai của tuần chứa ngày `date`
export function mondayOf(date: string): string {
  return addDays(date, 1 - weekdayOf(date))
}

// Tuần thứ mấy trong năm theo chuẩn ISO (hiện trên lịch tuần, vd "W48 - 2026")
export function isoWeekOf(date: string): { week: number; year: number } {
  const thursday = addDays(date, 4 - weekdayOf(date))
  const year = Number(thursday.slice(0, 4))
  const daysFromJan1 = (Date.parse(thursday) - Date.parse(`${year}-01-01`)) / 86400000
  return { week: Math.floor(daysFromJan1 / 7) + 1, year }
}

// ---------------- Tiết học theo khung giờ của trường ----------------
// Giờ bắt đầu của từng tiết và giờ kết thúc của từng tiết
const PERIOD_STARTS = ['06:45', '07:30', '08:25', '09:20', '10:15', '11:00', '12:30', '13:15', '14:10', '15:05', '16:00', '16:45', '17:45', '18:30', '19:25', '20:10']
const PERIOD_ENDS = ['07:30', '08:15', '09:10', '10:05', '11:00', '11:45', '13:15', '14:00', '14:55', '15:50', '16:45', '17:30', '18:30', '19:15', '20:10', '20:55']
// Tiết 1-6 là buổi sáng, 7-12 buổi chiều, 13-16 buổi tối. Mỗi buổi đánh số lại từ tiết 1.
const PERIOD_NUMBER = [1, 2, 3, 4, 5, 6, 1, 2, 3, 4, 5, 6, 1, 2, 3, 4]

// Sáng / Chiều / Tối
export function partOfDay(startTime: string): string {
  const minutes = toMinutes(startTime)
  if (minutes < 12 * 60) return 'Sáng'
  if (minutes < 17 * 60 + 40) return 'Chiều'
  return 'Tối'
}

// '06:45:00', '10:05:00' -> 'Tiết 1 - 4 (06:45 - 10:05)'. Không khớp khung tiết thì chỉ hiện giờ.
export function periodText(startTime: string, endTime: string): string {
  const time = shortTime(startTime) + ' - ' + shortTime(endTime)
  const first = PERIOD_STARTS.indexOf(shortTime(startTime))
  const last = PERIOD_ENDS.indexOf(shortTime(endTime))
  if (first === -1 || last === -1 || last < first) return time
  return `Tiết ${PERIOD_NUMBER[first]} - ${PERIOD_NUMBER[last]} (${time})`
}

// 'Sáng Thứ 2, Tiết 1 - 4 (06:45 - 10:05)'
export function lessonTimeText(weekday: number, startTime: string, endTime: string): string {
  return `${partOfDay(startTime)} ${WEEKDAY_NAMES[weekday]}, ${periodText(startTime, endTime)}`
}

// ---------------- Trạng thái buổi học ----------------
export type LessonPhase = 'upcoming' | 'live' | 'ended'

export const PHASE_LABEL: Record<LessonPhase, string> = {
  upcoming: 'Sắp diễn ra',
  live: 'Đang học',
  ended: 'Đã kết thúc',
}

export function getPhase(lesson: Lesson, nowMs: number): LessonPhase {
  if (nowMs < new Date(lesson.start_at).getTime()) return 'upcoming'
  if (nowMs <= new Date(lesson.end_at).getTime()) return 'live'
  return 'ended'
}

// ---------------- Khác ----------------
// Bỏ dấu tiếng Việt để tìm kiếm: 'Đức' -> 'duc'
export function removeAccents(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'D')
    .toLowerCase()
}

// Chữ cái đầu của họ và tên, vd 'Nguyễn Văn An' -> 'NA'
export function initials(fullName: string): string {
  const words = fullName.trim().split(/\s+/)
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase()
  return (words[0][0] + words[words.length - 1][0]).toUpperCase()
}

// Số mili-giây -> '3:05' hoặc '45 giây'
export function countdownText(ms: number): string {
  const totalSeconds = Math.max(0, Math.floor(ms / 1000))
  const minutes = Math.floor(totalSeconds / 60)
  const seconds = totalSeconds % 60
  if (minutes > 0) return minutes + ':' + String(seconds).padStart(2, '0')
  return seconds + ' giây'
}

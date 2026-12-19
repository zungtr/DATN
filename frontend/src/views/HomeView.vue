<script setup lang="ts">
// TRANG CHỦ: THỜI KHÓA BIỂU CỦA GIẢNG VIÊN
// Có 2 cách xem:
//   1. "Xem theo lịch": lịch tuần hoặc lịch tháng, bấm vào buổi học để mở popup điểm danh
//   2. "Xem theo danh sách lớp học": bảng các lớp, bấm "Xem chi tiết" để xem các tuần học của lớp
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { getErrorMessage, getTerms, getTimetable } from '../api'
import { auth } from '../auth'
import { now, syncWithServer } from '../clock'
import AppHeader from '../components/AppHeader.vue'
import ClassLessonsModal from '../components/ClassLessonsModal.vue'
import ClassTable from '../components/ClassTable.vue'
import LessonModal from '../components/LessonModal.vue'
import MonthCalendar from '../components/MonthCalendar.vue'
import QrModal from '../components/QrModal.vue'
import WeekCalendar from '../components/WeekCalendar.vue'
import type { ClassInfo, Lesson, Term, Timetable } from '../types'
import { addDays, mondayOf, removeAccents, vnDateOf } from '../utils'

const terms = ref<Term[]>([])
const selectedTermCode = ref<string | null>(null)
const timetable = ref<Timetable | null>(null)
const loading = ref(false)
const errorMessage = ref('')
const searchText = ref('')

// Kiểu xem: 'calendar' (theo lịch) hoặc 'classes' (theo danh sách lớp); lịch tuần hay lịch tháng
const viewMode = ref<'calendar' | 'classes'>('calendar')
const calendarType = ref<'week' | 'month'>('week')

const today = computed(() => vnDateOf(now.value))
const selectedDate = ref(vnDateOf(Date.now())) // ngày đang chọn trên lịch
const shownMonth = ref(selectedDate.value.slice(0, 7)) // tháng đang hiện trên lịch tháng, 'YYYY-MM'

// Các popup đang mở
const openClass = ref<ClassInfo | null>(null) // popup các tuần học của 1 lớp
const openLesson = ref<{ classCode: string; lessonDate: string } | null>(null) // popup điểm danh 1 buổi
const qrLesson = ref<Lesson | null>(null) // popup chiếu mã QR

// ================= Tải dữ liệu =================
// silent = true: tải lại ngầm, không hiện chữ "Đang tải..."
async function loadTimetable(silent: boolean) {
  if (!silent) loading.value = true
  errorMessage.value = ''
  try {
    const result = await getTimetable(selectedTermCode.value)
    syncWithServer(result.server_time)
    const termChanged = timetable.value?.term?.code !== result.term?.code
    timetable.value = result

    // Vừa đổi sang kỳ khác: kỳ hiện tại thì nhảy tới hôm nay, kỳ khác thì nhảy tới ngày đầu kỳ
    if (termChanged && result.term) {
      selectedTermCode.value = result.term.code
      pickDate(result.term.is_current ? today.value : result.term.start_date)
    }
  } catch (error) {
    if (!silent) errorMessage.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}

let refreshTimer = 0
onMounted(async () => {
  try {
    terms.value = await getTerms()
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  }
  await loadTimetable(false)

  // Cứ 60 giây tải lại ngầm 1 lần để cập nhật số sinh viên đã điểm danh
  refreshTimer = window.setInterval(() => {
    if (openLesson.value === null) loadTimetable(true)
  }, 60000)
})
onUnmounted(() => window.clearInterval(refreshTimer))

// Chọn kỳ khác trong ô chọn kỳ -> tải lại thời khóa biểu
function changeTerm(event: Event) {
  selectedTermCode.value = (event.target as HTMLSelectElement).value
  loadTimetable(false)
}

// ================= Lọc theo ô tìm kiếm =================
function matchesSearch(text: string): boolean {
  const keyword = removeAccents(searchText.value.trim())
  return keyword === '' || removeAccents(text).includes(keyword)
}
const filteredLessons = computed(() => {
  const lessons = timetable.value?.lessons ?? []
  return lessons.filter((lesson) => matchesSearch(lesson.class_code + ' ' + lesson.course_code + ' ' + lesson.course_name))
})
const filteredClasses = computed(() => {
  const classes = timetable.value?.classes ?? []
  return classes.filter((c) => matchesSearch(c.class_code + ' ' + c.course_code + ' ' + c.course_name))
})

// ================= Lịch =================
function pickDate(date: string) {
  selectedDate.value = date
  shownMonth.value = date.slice(0, 7)
}

const weekStart = computed(() => mondayOf(selectedDate.value))
const lessonsOfWeek = computed(() => {
  const weekEnd = addDays(weekStart.value, 6)
  return filteredLessons.value.filter((lesson) => lesson.lesson_date >= weekStart.value && lesson.lesson_date <= weekEnd)
})

// Tuần học của tuần đang xem (null nếu ngoài kỳ)
const termWeek = computed(() => {
  const term = timetable.value?.term
  if (!term || weekStart.value < term.start_date || weekStart.value > term.end_date) return null
  const days = (Date.parse(weekStart.value) - Date.parse(term.start_date)) / 86400000
  return Math.floor(days / 7) + 1
})

function shiftWeek(weeks: number) {
  pickDate(addDays(selectedDate.value, weeks * 7))
}

function shiftMonth(months: number) {
  const [year, month] = shownMonth.value.split('-').map(Number)
  const firstDay = new Date(Date.UTC(year, month - 1 + months, 1))
  shownMonth.value = firstDay.toISOString().slice(0, 7)
}

// ================= Mở các popup =================
function showLesson(lesson: Lesson) {
  openLesson.value = { classCode: lesson.class_code, lessonDate: lesson.lesson_date }
}

function closeQr() {
  qrLesson.value = null
  loadTimetable(true) // tải lại để nút QR chuyển sang trạng thái "Đã mở QR"
}

// Đổi kỳ thì đóng popup lớp học đang mở (vì lớp đó thuộc kỳ cũ)
watch(selectedTermCode, () => {
  openClass.value = null
})
</script>

<template>
  <div class="min-h-screen bg-white">
    <AppHeader :current-week="timetable?.current_week ?? null" />

    <div v-if="auth.me?.is_admin" class="border-b border-brand-200 bg-brand-50">
      <div class="mx-auto max-w-[1440px] px-4 py-2.5 text-sm font-semibold text-brand-700 sm:px-6">
        Bạn đăng nhập với tư cách admin
        <span class="font-normal text-brand-600/80">· xem được tất cả các lớp, sửa được toàn bộ thông tin điểm danh</span>
      </div>
    </div>

    <main class="mx-auto max-w-[1440px] px-4 pt-6 pb-16 sm:px-6">
      <!-- Chọn kỳ + ô tìm kiếm -->
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center">
        <label class="flex items-center gap-3">
          <span class="text-slate-600">Kỳ</span>
          <select
            :value="selectedTermCode"
            class="rounded-md border border-slate-300 bg-white py-2.5 pr-8 pl-3 text-base font-medium outline-none focus:border-brand-500"
            @change="changeTerm"
          >
            <option v-for="term in terms" :key="term.code" :value="term.code">{{ term.code }}</option>
          </select>
        </label>
        <input
          v-model="searchText"
          type="search"
          placeholder="Nhập mã lớp, mã học phần hoặc tên học phần"
          class="flex-1 rounded-md border border-sky-300 px-4 py-2.5 text-base outline-none placeholder:text-slate-400 placeholder:italic focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
        />
      </div>

      <!-- Chọn kiểu xem -->
      <div class="mt-6 flex flex-wrap items-center gap-x-10 gap-y-3 border-b border-slate-200 pb-4">
        <label class="flex cursor-pointer items-center gap-2.5 text-base sm:text-lg" :class="viewMode === 'calendar' ? 'font-semibold text-slate-900' : 'text-slate-600'">
          <input v-model="viewMode" type="radio" value="calendar" class="h-6 w-6 accent-blue-600" />
          Xem theo lịch
        </label>
        <label class="flex cursor-pointer items-center gap-2.5 text-base sm:text-lg" :class="viewMode === 'classes' ? 'font-semibold text-slate-900' : 'text-slate-600'">
          <input v-model="viewMode" type="radio" value="classes" class="h-6 w-6 accent-blue-600" />
          Xem theo danh sách lớp học
        </label>
      </div>

      <div v-if="loading && !timetable" class="py-24 text-center text-slate-500">Đang tải thời khóa biểu...</div>
      <p v-else-if="errorMessage" class="mt-6 rounded-lg bg-red-50 px-4 py-3 text-red-700">{{ errorMessage }}</p>
      <div v-else-if="timetable && !timetable.term" class="py-24 text-center text-slate-500">Bạn chưa được phân công lớp nào.</div>

      <template v-else-if="timetable">
        <!-- ===== 1. Xem theo lịch ===== -->
        <section v-if="viewMode === 'calendar'" class="mt-5">
          <div class="mb-4 flex flex-wrap items-center gap-3">
            <button class="rounded-full border-2 border-brand-600 px-5 py-1.5 text-base font-semibold text-brand-600 hover:bg-brand-50" @click="pickDate(today)">
              Hôm nay
            </button>
            <input
              type="date"
              :value="selectedDate"
              class="rounded-full border-2 border-brand-600 px-4 py-1.5 text-brand-600 outline-none"
              @change="pickDate(($event.target as HTMLInputElement).value || selectedDate)"
            />
            <select v-model="calendarType" class="ml-auto rounded-md border border-slate-300 bg-white py-2 pr-9 pl-3 text-base outline-none">
              <option value="week">Lịch tuần</option>
              <option value="month">Lịch tháng</option>
            </select>
          </div>

          <WeekCalendar
            v-if="calendarType === 'week'"
            :lessons="lessonsOfWeek"
            :week-start="weekStart"
            :term-week="termWeek"
            @shift="shiftWeek"
            @open="showLesson"
            @qr="qrLesson = $event"
          />
          <MonthCalendar
            v-else
            :lessons="filteredLessons"
            :month="shownMonth"
            :selected-date="selectedDate"
            @select="selectedDate = $event"
            @change-month="shiftMonth"
            @open="showLesson"
            @qr="qrLesson = $event"
          />
        </section>

        <!-- ===== 2. Xem theo danh sách lớp học ===== -->
        <section v-else class="mt-5">
          <ClassTable :classes="filteredClasses" :show-instructor="auth.me?.is_admin ?? false" @open="openClass = $event" />
        </section>
      </template>
    </main>

    <!-- Các popup -->
    <ClassLessonsModal
      :class-info="openClass"
      :lessons="timetable?.lessons ?? []"
      @close="openClass = null"
      @open="showLesson"
      @qr="qrLesson = $event"
    />
    <LessonModal
      :class-code="openLesson?.classCode ?? null"
      :lesson-date="openLesson?.lessonDate ?? null"
      @close="openLesson = null"
      @updated="loadTimetable(true)"
      @qr="qrLesson = $event"
    />
    <QrModal :lesson="qrLesson" @close="closeQr" />
  </div>
</template>

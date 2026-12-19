<script setup lang="ts">
// LỊCH THÁNG: bên trái là lịch tháng (ngày có lịch dạy có chấm vàng),
// bên phải là danh sách buổi học của ngày đang chọn. Bấm vào dòng mã lớp để mở popup điểm danh.
import { computed } from 'vue'
import { now } from '../clock'
import type { Lesson } from '../types'
import { addDays, formatDate, getPhase, lessonTimeText, mondayOf, shortTime, vnDateOf, WEEKDAY_NAMES, weekdayOf } from '../utils'
import LessonCounts from './LessonCounts.vue'
import PhaseBadge from './PhaseBadge.vue'
import QrButton from './QrButton.vue'

// month dạng 'YYYY-MM', selectedDate dạng 'YYYY-MM-DD'
const props = defineProps<{ lessons: Lesson[]; month: string; selectedDate: string }>()
const emit = defineEmits<{
  select: [date: string]
  changeMonth: [months: number]
  open: [lesson: Lesson]
  qr: [lesson: Lesson]
}>()

const today = computed(() => vnDateOf(now.value))

const title = computed(() => {
  const [year, month] = props.month.split('-')
  return 'Tháng ' + Number(month) + ', ' + year
})

// 42 ô (6 hàng x 7 cột), bắt đầu từ thứ Hai của tuần chứa ngày mùng 1
const calendarDays = computed(() => {
  const firstCell = mondayOf(props.month + '-01')
  const list: string[] = []
  for (let i = 0; i < 42; i++) list.push(addDays(firstCell, i))
  return list
})

function hasLesson(date: string): boolean {
  return props.lessons.some((lesson) => lesson.lesson_date === date)
}

// Các buổi học của ngày đang chọn, xếp theo giờ vào học
const lessonsOfSelectedDate = computed(() => {
  const list = props.lessons.filter((lesson) => lesson.lesson_date === props.selectedDate)
  list.sort((a, b) => a.start_time.localeCompare(b.start_time))
  return list
})
</script>

<template>
  <div class="grid overflow-hidden rounded-xl border border-slate-200 shadow-sm lg:grid-cols-[minmax(0,44%)_minmax(0,1fr)]">
    <!-- Lịch tháng -->
    <section class="bg-white px-4 py-6 sm:px-8">
      <div class="flex items-center justify-between">
        <button class="grid h-10 w-10 place-items-center rounded-full border-2 border-brand-600 text-brand-600 hover:bg-brand-50" aria-label="Tháng trước" @click="emit('changeMonth', -1)">
          <svg width="18" height="18" viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" /></svg>
        </button>
        <h3 class="text-2xl font-bold text-slate-900 sm:text-[28px]">{{ title }}</h3>
        <button class="grid h-10 w-10 place-items-center rounded-full border-2 border-brand-600 text-brand-600 hover:bg-brand-50" aria-label="Tháng sau" @click="emit('changeMonth', 1)">
          <svg width="18" height="18" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" /></svg>
        </button>
      </div>

      <div class="mt-6 grid grid-cols-7 text-center">
        <div v-for="name in ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN']" :key="name" class="pb-4 text-lg font-bold text-slate-900">{{ name }}</div>
        <button
          v-for="day in calendarDays"
          :key="day"
          class="group relative flex h-[72px] flex-col items-center justify-center"
          @click="emit('select', day)"
        >
          <span
            class="grid h-11 w-11 place-items-center rounded-full text-lg"
            :class="{
              'bg-brand-600 font-semibold text-white': day === selectedDate,
              'font-bold text-brand-600 ring-2 ring-brand-200': day !== selectedDate && day === today,
              'text-slate-800 group-hover:bg-slate-100': day !== selectedDate && day !== today && day.startsWith(month),
              'text-slate-400 group-hover:bg-slate-100': day !== selectedDate && day !== today && !day.startsWith(month),
            }"
          >{{ Number(day.slice(8, 10)) }}</span>
          <span v-if="hasLesson(day)" class="absolute bottom-2 h-2 w-2 rounded-full bg-yellow-400" />
        </button>
      </div>
      <div class="mt-3 flex items-center gap-1.5 text-sm text-slate-500">
        <span class="h-2 w-2 rounded-full bg-yellow-400" /> Có lịch dạy
      </div>
    </section>

    <!-- Thông tin chi tiết các buổi học của ngày đang chọn -->
    <section class="bg-[#eef3fb] px-4 py-6 sm:px-7">
      <h3 class="text-center text-2xl font-bold text-slate-900 sm:text-[28px]">Thông tin chi tiết</h3>
      <p class="mt-1 text-center text-slate-600">{{ WEEKDAY_NAMES[weekdayOf(selectedDate)] }}, {{ formatDate(selectedDate) }}</p>

      <div class="thin-scroll mt-5 max-h-[640px] space-y-4 overflow-y-auto pr-1">
        <article v-for="lesson in lessonsOfSelectedDate" :key="lesson.class_code" class="flex gap-4 rounded-md bg-white px-4 py-4 shadow-sm sm:gap-6 sm:px-5">
          <div class="flex w-12 shrink-0 flex-col items-center text-[15px] text-slate-800">
            <span>{{ shortTime(lesson.start_time) }}</span>
            <span class="my-1.5 w-px flex-1 bg-slate-300" />
            <span>{{ shortTime(lesson.end_time) }}</span>
          </div>
          <div class="min-w-0 flex-1">
            <button class="text-left text-lg leading-snug font-semibold text-brand-600 underline-offset-4 hover:underline sm:text-xl" @click="emit('open', lesson)">
              {{ lesson.class_code }} - {{ lesson.course_name }} - {{ lesson.course_code }}
            </button>
            <dl class="mt-2 grid grid-cols-[110px_1fr] gap-x-3 gap-y-1 text-[15px]">
              <dt class="text-slate-500">Thời gian:</dt>
              <dd class="text-slate-800">{{ lessonTimeText(weekdayOf(lesson.lesson_date), lesson.start_time, lesson.end_time) }}</dd>
              <dt class="text-slate-500">Phòng học:</dt>
              <dd class="text-slate-800">{{ lesson.room_code }}</dd>
              <dt class="text-slate-500">Trạng thái:</dt>
              <dd class="flex flex-wrap items-center gap-1.5">
                <PhaseBadge :phase="getPhase(lesson, now)" />
                <span class="text-sm text-slate-500">Tuần học {{ lesson.week }}</span>
              </dd>
              <dt class="text-slate-500">Điểm danh:</dt>
              <dd><LessonCounts :lesson="lesson" :phase="getPhase(lesson, now)" /></dd>
              <dt class="pt-1 text-slate-500">QR check-out:</dt>
              <dd class="flex pt-1"><QrButton :lesson="lesson" @open="emit('qr', $event)" /></dd>
            </dl>
          </div>
        </article>
        <p v-if="lessonsOfSelectedDate.length === 0" class="rounded-md bg-white px-4 py-10 text-center text-slate-500">Không có lịch dạy trong ngày này</p>
      </div>
    </section>
  </div>
</template>

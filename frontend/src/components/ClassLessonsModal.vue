<script setup lang="ts">
// POPUP CÁC TUẦN HỌC CỦA 1 LỚP
// Mỗi dòng là 1 buổi học (1 tuần). Bấm "Xem chi tiết" để mở popup điểm danh của buổi đó.
import { computed, nextTick, ref, watch } from 'vue'
import { now } from '../clock'
import type { ClassInfo, Lesson } from '../types'
import { formatDate, getPhase, lessonTimeText, vnDateOf, weekdayOf } from '../utils'
import BaseModal from './BaseModal.vue'
import LessonCounts from './LessonCounts.vue'
import PhaseBadge from './PhaseBadge.vue'
import QrButton from './QrButton.vue'

const props = defineProps<{ classInfo: ClassInfo | null; lessons: Lesson[] }>()
const emit = defineEmits<{ close: []; open: [lesson: Lesson]; qr: [lesson: Lesson] }>()

// Các buổi học của lớp đang xem, xếp theo tuần
const classLessons = computed(() => {
  if (props.classInfo === null) return []
  const list = props.lessons.filter((lesson) => lesson.class_code === props.classInfo!.class_code)
  list.sort((a, b) => a.week - b.week)
  return list
})

const today = computed(() => vnDateOf(now.value))
const endedCount = computed(() => classLessons.value.filter((lesson) => getPhase(lesson, now.value) === 'ended').length)

// Mở popup thì tự cuộn tới buổi học sắp tới gần nhất
const scrollBox = ref<HTMLElement | null>(null)
watch(
  () => props.classInfo,
  async (classInfo) => {
    if (classInfo === null) return
    await nextTick() // chờ Vue vẽ xong bảng rồi mới cuộn
    const nextRow = scrollBox.value?.querySelector<HTMLElement>('[data-next]')
    if (nextRow) nextRow.scrollIntoView({ block: 'center' }) // cuộn cho dòng đó nằm giữa bảng
  },
)
const nextLessonWeek = computed(() => {
  const next = classLessons.value.find((lesson) => getPhase(lesson, now.value) !== 'ended')
  return next ? next.week : null
})
</script>

<template>
  <BaseModal :open="classInfo !== null" width="xl" :z-index="40" @close="emit('close')">
    <!-- Cả popup là 1 vùng cuộn: tiêu đề cuộn đi cùng bảng, riêng dòng tiêu đề cột (thead sticky) dính ở trên -->
    <div v-if="classInfo" ref="scrollBox" class="thin-scroll h-[94vh] max-h-[960px] overflow-auto">
      <!-- Tiêu đề -->
      <div class="flex items-start justify-between gap-4 bg-brand-600 px-5 py-3.5 text-white sm:px-6">
        <div class="min-w-0">
          <h2 class="text-lg font-semibold sm:text-xl">{{ classInfo.class_code }} - {{ classInfo.course_name }} - {{ classInfo.course_code }}</h2>
          <div class="mt-0.5 text-sm text-white/85">
            {{ classInfo.class_type }} · {{ classInfo.student_count }} sinh viên · {{ classInfo.instructor_name }} ·
            Đã học {{ endedCount }}/{{ classLessons.length }} buổi
          </div>
          <div class="mt-0.5 text-sm text-white/85">
            {{ lessonTimeText(classInfo.weekday, classInfo.start_time, classInfo.end_time) }}, phòng {{ classInfo.room_code }}
          </div>
        </div>
        <button class="rounded p-1 hover:bg-white/15" aria-label="Đóng" @click="emit('close')">
          <svg width="24" height="24" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
        </button>
      </div>

      <!-- Bảng các tuần học -->
      <div>
        <table class="w-full min-w-[1100px] border-collapse text-[15px]">
          <thead class="sticky top-0 z-10 bg-head text-slate-800">
            <tr>
              <th class="w-20 border-r border-b border-head-line px-2 py-3 font-semibold">Tuần</th>
              <th class="w-80 border-r border-b border-head-line px-3 py-3 text-left font-semibold">Thời gian học</th>
              <th class="w-24 border-r border-b border-head-line px-3 py-3 text-left font-semibold">Mã lớp</th>
              <th class="w-28 border-r border-b border-head-line px-3 py-3 text-left font-semibold">Mã học phần</th>
              <th class="border-r border-b border-head-line px-3 py-3 text-left font-semibold">Tên học phần</th>
              <th class="w-56 border-r border-b border-head-line px-3 py-3 text-left font-semibold">Kết quả điểm danh</th>
              <th class="w-36 border-r border-b border-head-line px-2 py-3 font-semibold">QR check-out</th>
              <th class="w-32 border-b border-head-line px-2 py-3 font-semibold" />
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="lesson in classLessons"
              :key="lesson.week"
              :data-next="lesson.week === nextLessonWeek ? '' : undefined"
              class="border-b border-slate-200 align-top"
              :class="{ 'bg-amber-50/80': lesson.lesson_date === today }"
            >
              <td class="border-r border-slate-200 px-2 py-3 text-center text-base font-semibold">{{ lesson.week }}</td>
              <td class="border-r border-slate-200 px-3 py-3">
                <div class="font-medium text-slate-800">{{ lessonTimeText(weekdayOf(lesson.lesson_date), lesson.start_time, lesson.end_time) }}</div>
                <div class="text-sm text-slate-500">Ngày {{ formatDate(lesson.lesson_date) }} · {{ lesson.room_code }}</div>
                <div class="mt-1 flex flex-wrap gap-1.5">
                  <PhaseBadge :phase="getPhase(lesson, now)" />
                  <span v-if="lesson.lesson_date === today" class="rounded bg-amber-400 px-1.5 py-0.5 text-[11px] font-bold text-amber-950">HÔM NAY</span>
                </div>
              </td>
              <td class="border-r border-slate-200 px-3 py-3">{{ lesson.class_code }}</td>
              <td class="border-r border-slate-200 px-3 py-3">{{ lesson.course_code }}</td>
              <td class="border-r border-slate-200 px-3 py-3">{{ lesson.course_name }}</td>
              <td class="border-r border-slate-200 px-3 py-3"><LessonCounts :lesson="lesson" :phase="getPhase(lesson, now)" /></td>
              <td class="border-r border-slate-200 px-2 py-3"><QrButton :lesson="lesson" @open="emit('qr', $event)" /></td>
              <td class="px-2 py-3 text-center">
                <button
                  class="rounded-md bg-yellow-300 px-3 py-1.5 text-sm font-bold whitespace-nowrap text-red-700 shadow-sm ring-1 ring-yellow-400 hover:bg-yellow-400"
                  @click="emit('open', lesson)"
                >
                  Xem chi tiết
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </BaseModal>
</template>

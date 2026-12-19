<script setup lang="ts">
// LỊCH TUẦN: 7 cột (thứ Hai -> Chủ nhật), trục dọc là giờ trong ngày.
// Mỗi buổi học là 1 ô, đặt theo giờ vào học và giờ tan học. Bấm vào ô để mở popup điểm danh.
import { computed } from 'vue'
import { now } from '../clock'
import type { Lesson } from '../types'
import { addDays, getPhase, isoWeekOf, periodText, toMinutes, vnDateOf, vnMinutesOf, WEEKDAY_NAMES } from '../utils'
import LessonCounts from './LessonCounts.vue'
import PhaseBadge from './PhaseBadge.vue'
import QrButton from './QrButton.vue'

const props = defineProps<{ lessons: Lesson[]; weekStart: string; termWeek: number | null }>()
const emit = defineEmits<{ open: [lesson: Lesson]; qr: [lesson: Lesson]; shift: [weeks: number] }>()

const START_HOUR = 5 // lịch bắt đầu từ 5 giờ sáng
const END_HOUR = 22 // đến 22 giờ
const PX_PER_MINUTE = 1.05 // mỗi phút cao 1.05 pixel

const hours: number[] = []
for (let h = START_HOUR; h <= END_HOUR; h++) hours.push(h)

// 7 ngày trong tuần, dạng 'YYYY-MM-DD'
const days = computed(() => {
  const list: string[] = []
  for (let i = 0; i < 7; i++) list.push(addDays(props.weekStart, i))
  return list
})

const today = computed(() => vnDateOf(now.value))
const isoWeek = computed(() => isoWeekOf(props.weekStart))
// Vị trí đường kẻ đỏ "bây giờ"
const nowLineTop = computed(() => (vnMinutesOf(now.value) - START_HOUR * 60) * PX_PER_MINUTE)

// Tính vị trí của từng ô buổi học trong cột của ngày đó
interface LessonBox {
  lesson: Lesson
  top: number
  height: number
  left: number // phần trăm
  width: number // phần trăm
}
const boxesByDay = computed(() => {
  const result: Record<string, LessonBox[]> = {}
  for (const day of days.value) {
    const dayLessons = props.lessons.filter((lesson) => lesson.lesson_date === day)
    dayLessons.sort((a, b) => toMinutes(a.start_time) - toMinutes(b.start_time))

    result[day] = []
    for (const lesson of dayLessons) {
      const start = toMinutes(lesson.start_time)
      const end = toMinutes(lesson.end_time)
      // Các buổi trùng giờ với buổi này (kể cả chính nó) thì chia đều bề ngang của cột
      const overlapping = dayLessons.filter((other) => toMinutes(other.start_time) < end && start < toMinutes(other.end_time))
      const width = 100 / overlapping.length
      result[day].push({
        lesson,
        top: (start - START_HOUR * 60) * PX_PER_MINUTE,
        height: (end - start) * PX_PER_MINUTE,
        left: overlapping.indexOf(lesson) * width,
        width,
      })
    }
  }
  return result
})
</script>

<template>
  <!-- Khung lịch cuộn được cả ngang lẫn dọc, cao tối đa gần bằng màn hình -->
  <div class="thin-scroll max-h-[calc(100vh-120px)] overflow-auto rounded-xl border border-slate-200 shadow-sm">
    <div class="min-w-[1240px]">
      <!-- Hàng tiêu đề: ô đỏ chuyển tuần + 7 ngày. sticky top-0: cuộn xuống thì hàng này vẫn dính ở trên cùng -->
      <div class="sticky top-0 z-40 grid grid-cols-[150px_repeat(7,minmax(0,1fr))] shadow-sm">
        <!-- sticky left-0: cuộn ngang thì ô này vẫn dính ở bên trái -->
        <div class="sticky left-0 z-10 flex items-center justify-center gap-1.5 bg-brand-600 px-2 text-white">
          <button class="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-white text-brand-600 hover:bg-brand-50" aria-label="Tuần trước" @click="emit('shift', -1)">
            <svg width="16" height="16" viewBox="0 0 24 24"><path d="M15 6l-6 6 6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" /></svg>
          </button>
          <div class="text-center leading-tight">
            <div class="text-sm font-semibold whitespace-nowrap">W{{ isoWeek.week }} - {{ isoWeek.year }}</div>
            <div class="text-[11px] whitespace-nowrap text-white/80">{{ termWeek ? 'Tuần học ' + termWeek : 'Ngoài kỳ học' }}</div>
          </div>
          <button class="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-white text-brand-600 hover:bg-brand-50" aria-label="Tuần sau" @click="emit('shift', 1)">
            <svg width="16" height="16" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" /></svg>
          </button>
        </div>
        <div v-for="(day, i) in days" :key="day" class="border-l border-slate-200 py-3 text-center" :class="day === today ? 'bg-brand-50' : 'bg-slate-100'">
          <div class="text-[15px]" :class="day === today ? 'font-semibold text-brand-600' : 'text-slate-600'">{{ WEEKDAY_NAMES[i + 1] }}</div>
          <div class="text-xl font-semibold" :class="day === today ? 'text-brand-600' : 'text-slate-800'">
            {{ day.slice(8, 10) }}.{{ day.slice(5, 7) }}.{{ day.slice(0, 4) }}
          </div>
        </div>
      </div>

      <!-- Lưới giờ -->
      <div class="relative grid grid-cols-[150px_repeat(7,minmax(0,1fr))]" :style="{ height: (END_HOUR - START_HOUR) * 60 * PX_PER_MINUTE + 8 + 'px' }">
        <!-- Cột ghi giờ bên trái (dính ở bên trái khi cuộn ngang) -->
        <div class="sticky left-0 z-[35] bg-white">
          <div v-for="h in hours" :key="h" class="absolute inset-x-0 border-t border-dashed border-slate-200" :style="{ top: (h - START_HOUR) * 60 * PX_PER_MINUTE + 4 + 'px' }">
            <span class="absolute left-1.5 -translate-y-1/2 bg-white pr-1 text-xs text-slate-500">{{ h }}:00</span>
          </div>
        </div>

        <!-- 7 cột ngày -->
        <div v-for="day in days" :key="day" class="relative border-l border-slate-200" :class="day === today ? 'bg-brand-50/40' : ''">
          <div v-for="h in hours" :key="h" class="absolute inset-x-0 border-t border-dashed border-slate-200" :style="{ top: (h - START_HOUR) * 60 * PX_PER_MINUTE + 4 + 'px' }" />

          <!-- Các ô buổi học. Cao đúng bằng thời lượng (min/max-height), chữ thừa thì bị ẩn đi.
               Di chuột vào: bỏ giới hạn chiều cao (hover:!max-h-none) và rộng ra 230px để đọc hết chữ -->
          <div
            v-for="box in boxesByDay[day]"
            :key="box.lesson.class_code"
            class="group absolute cursor-pointer space-y-0.5 overflow-hidden rounded-md border-l-[3px] border-brand-600 bg-white px-2 py-1.5 text-[13px] shadow-[0_1px_4px_rgba(15,23,42,0.15)] hover:z-20 hover:min-w-[230px] hover:!max-h-none hover:overflow-visible hover:shadow-lg"
            :style="{
              top: box.top + 4 + 'px',
              minHeight: Math.max(40, box.height - 4) + 'px',
              maxHeight: Math.max(40, box.height - 4) + 'px',
              left: `calc(${box.left}% + 4px)`,
              width: `calc(${box.width}% - 8px)`,
            }"
            :title="box.lesson.class_code + ' - ' + box.lesson.course_name"
            @click="emit('open', box.lesson)"
          >
            <!-- group-hover: khi di chuột vào ô thì chữ được xuống dòng, không bị cắt "..." nữa -->
            <div class="truncate text-[15px] font-semibold text-brand-600 group-hover:whitespace-normal">{{ box.lesson.class_code }} - {{ box.lesson.course_name }}</div>
            <div class="text-slate-700">{{ periodText(box.lesson.start_time, box.lesson.end_time) }}</div>
            <div class="truncate text-slate-700 group-hover:whitespace-normal">{{ box.lesson.room_code }} · {{ box.lesson.course_code }}</div>
            <div class="pt-0.5"><PhaseBadge :phase="getPhase(box.lesson, now)" /></div>
            <div v-if="getPhase(box.lesson, now) !== 'upcoming'" class="pt-0.5">
              <LessonCounts :lesson="box.lesson" :phase="getPhase(box.lesson, now)" small />
            </div>
            <!-- @click.stop: bấm nút QR thì không mở popup điểm danh -->
            <div class="pt-1" @click.stop>
              <QrButton :lesson="box.lesson" small hide-when-inactive @open="emit('qr', $event)" />
            </div>
          </div>

          <!-- Đường kẻ đỏ "bây giờ" -->
          <div v-if="day === today && nowLineTop > 0" class="pointer-events-none absolute inset-x-0 z-30 border-t-2 border-red-500" :style="{ top: nowLineTop + 4 + 'px' }">
            <span class="absolute -top-[5px] -left-1 h-2 w-2 rounded-full bg-red-500" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>


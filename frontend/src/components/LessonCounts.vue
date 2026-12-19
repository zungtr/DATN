<script setup lang="ts">
// KẾT QUẢ ĐIỂM DANH RÚT GỌN CỦA 1 BUỔI HỌC: ✓ 6  late 1  ✗ 0  ● 1  (7/8 có mặt)
// Buổi học chưa diễn ra thì chỉ hiện sĩ số.
import type { Lesson } from '../types'
import type { LessonPhase } from '../utils'
import StatusIcon from './StatusIcon.vue'

withDefaults(defineProps<{ lesson: Lesson; phase: LessonPhase; small?: boolean }>(), { small: false })
</script>

<template>
  <span v-if="phase === 'upcoming'" class="text-sm text-slate-500">Sĩ số {{ lesson.student_count }}</span>
  <span v-else class="inline-flex flex-wrap items-center gap-x-2.5 gap-y-1" :class="small ? 'text-xs' : 'text-sm'">
    <span class="inline-flex items-center gap-1"><StatusIcon status="PRESENT" :size="small ? 13 : 15" />{{ lesson.counts.present }}</span>
    <span class="inline-flex items-center gap-1"><StatusIcon status="LATE" />{{ lesson.counts.late }}</span>
    <span class="inline-flex items-center gap-1"><StatusIcon status="ABSENT" :size="small ? 13 : 15" />{{ lesson.counts.absent }}</span>
    <span class="inline-flex items-center gap-1"><StatusIcon status="EXCUSED" :size="small ? 13 : 15" />{{ lesson.counts.excused }}</span>
    <!-- Chỉ hiện khi đang có sinh viên đã check-in, chờ check-out -->
    <span v-if="lesson.counts.checked_in > 0" class="inline-flex items-center gap-1"><StatusIcon status="CHECKED_IN" :size="small ? 13 : 15" />{{ lesson.counts.checked_in }}</span>
    <span v-if="!small" class="text-xs text-slate-500">
      ({{ lesson.counts.present + lesson.counts.late + lesson.counts.checked_in }}/{{ lesson.student_count }} có mặt)
    </span>
  </span>
</template>

<script setup lang="ts">
// NHÃN TRẠNG THÁI BUỔI HỌC: Sắp diễn ra / Đang học / Đã kết thúc
import { PHASE_LABEL, type LessonPhase } from '../utils'

defineProps<{ phase: LessonPhase }>()

const COLOR: Record<LessonPhase, string> = {
  upcoming: 'bg-sky-50 text-sky-700 ring-sky-200',
  live: 'bg-red-600 text-white ring-red-600',
  ended: 'bg-slate-100 text-slate-600 ring-slate-200',
}
</script>

<template>
  <span class="inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[11px] font-semibold whitespace-nowrap ring-1" :class="COLOR[phase]">
    <span v-if="phase === 'live'" class="h-1.5 w-1.5 animate-pulse rounded-full bg-white" />
    {{ PHASE_LABEL[phase] }}
  </span>
</template>

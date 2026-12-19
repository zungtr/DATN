<script setup lang="ts">
// BIỂU TƯỢNG TRẠNG THÁI ĐIỂM DANH
//   PRESENT (có mặt đúng giờ) : tích xanh
//   LATE    (đi muộn)         : chữ "late" nhỏ màu đỏ, nền vàng
//   ABSENT  (vắng không phép) : dấu X đỏ
//   EXCUSED (vắng có phép)    : hình tròn màu vàng
//   CHECKED_IN (đã check-in)  : hình tròn màu xanh (giống đúng giờ nhưng chưa có dấu tích)
//   null    (chưa điểm danh)  : gạch ngang màu xám
import type { AttendanceStatus } from '../types'
import { STATUS_LABEL } from '../utils'

withDefaults(defineProps<{ status: AttendanceStatus | null; size?: number }>(), { size: 22 })
</script>

<template>
  <span class="inline-flex items-center justify-center" :title="status ? STATUS_LABEL[status] : 'Chưa điểm danh'">
    <svg v-if="status === 'PRESENT'" :width="size" :height="size" viewBox="0 0 24 24">
      <circle cx="12" cy="12" r="11" fill="#16a34a" />
      <path d="M6.8 12.4l3.4 3.4 7-7.2" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" />
    </svg>

    <span
      v-else-if="status === 'LATE'"
      class="rounded bg-yellow-300 px-1.5 py-px text-[11px] leading-4 font-bold tracking-wide text-red-600 ring-1 ring-yellow-400"
    >late</span>

    <svg v-else-if="status === 'ABSENT'" :width="size" :height="size" viewBox="0 0 24 24">
      <path d="M5.5 5.5l13 13M18.5 5.5l-13 13" stroke="#dc2626" stroke-width="3.4" stroke-linecap="round" />
    </svg>

    <svg v-else-if="status === 'EXCUSED'" :width="size" :height="size" viewBox="0 0 24 24">
      <circle cx="12" cy="12" r="9.5" fill="#facc15" stroke="#eab308" stroke-width="1.5" />
    </svg>

    <svg v-else-if="status === 'CHECKED_IN'" :width="size" :height="size" viewBox="0 0 24 24">
      <circle cx="12" cy="12" r="11" fill="#16a34a" />
    </svg>

    <span v-else class="inline-block h-0.5 w-3.5 rounded bg-slate-300" />
  </span>
</template>

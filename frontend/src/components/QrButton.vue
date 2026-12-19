<script setup lang="ts">
// NÚT "MỞ QR" CHECK-OUT CỦA 1 BUỔI HỌC
// Các trạng thái của nút (tính theo đồng hồ đã chỉnh giờ máy chủ):
//   waiting : chưa tới 5 phút trước giờ tan học  -> nút mờ, ghi "Mở lúc ..."
//   ready   : đang trong khung giờ, chưa mở QR   -> nút đỏ "Mở QR"
//   showing : đã mở QR và mã vẫn còn hạn          -> nút "Xem lại QR"
//   used    : đã mở QR và mã đã hết hạn          -> chữ "Đã mở QR lúc ..."
//   closed  : quá giờ mà chưa mở QR              -> chữ "Hết giờ mở QR"
import { computed } from 'vue'
import { now } from '../clock'
import type { Lesson } from '../types'
import { countdownText, formatTime, formatTimeWithSeconds } from '../utils'

const props = withDefaults(defineProps<{ lesson: Lesson; small?: boolean; hideWhenInactive?: boolean }>(), {
  small: false,
  hideWhenInactive: false,
})
const emit = defineEmits<{ open: [lesson: Lesson] }>()

const state = computed(() => {
  const lesson = props.lesson
  if (lesson.qr_opened_at && lesson.qr_expires_at) {
    if (now.value < new Date(lesson.qr_expires_at).getTime()) return 'showing'
    return 'used'
  }
  if (now.value < new Date(lesson.qr_open_at).getTime()) return 'waiting'
  if (now.value <= new Date(lesson.qr_close_at).getTime()) return 'ready'
  return 'closed'
})

const timeLeft = computed(() => new Date(props.lesson.qr_close_at).getTime() - now.value)
</script>

<template>
  <div v-if="!hideWhenInactive || state === 'ready' || state === 'showing'" class="flex flex-col items-center gap-0.5 text-center">
    <template v-if="state === 'ready' || state === 'showing'">
      <button
        class="inline-flex items-center gap-1.5 rounded-md bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white shadow-sm ring-2 ring-brand-200 hover:bg-brand-700"
        @click.stop="emit('open', lesson)"
      >
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" />
          <rect x="3" y="14" width="7" height="7" rx="1" /><path d="M14 14h3v3h-3zM20 14v.01M14 20h.01M17 20h4v-3" />
        </svg>
        {{ state === 'ready' ? 'Mở QR' : 'Xem lại QR' }}
      </button>
      <span v-if="!small && state === 'ready'" class="text-[11px] font-medium text-brand-600">còn {{ countdownText(timeLeft) }}</span>
    </template>

    <template v-else-if="state === 'waiting'">
      <button disabled class="cursor-not-allowed rounded-md border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm font-medium text-slate-400">
        Mở QR
      </button>
      <span v-if="!small" class="text-[11px] text-slate-500">Mở lúc {{ formatTime(lesson.qr_open_at) }}</span>
    </template>

    <span v-else-if="state === 'used'" class="text-xs text-slate-500">Đã mở QR lúc {{ formatTimeWithSeconds(lesson.qr_opened_at) }}</span>
    <span v-else class="text-xs text-slate-400">Hết giờ mở QR</span>
  </div>
</template>

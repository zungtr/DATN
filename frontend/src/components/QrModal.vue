<script setup lang="ts">
// POPUP CHIẾU MÃ QR CHECK-OUT LÊN MÁY CHIẾU
// Khi popup mở: gọi API mở QR -> backend trả về 1 chuỗi ký tự ngẫu nhiên -> vẽ chuỗi đó thành hình QR.
// Mã chỉ sống 20 giây. Hết giờ thì không mở lại được (mỗi buổi học chỉ được mở QR 1 lần).
import QRCode from 'qrcode'
import { computed, ref, watch } from 'vue'
import { getErrorMessage, openQr } from '../api'
import { now, syncWithServer } from '../clock'
import type { Lesson, QrResult } from '../types'
import { formatDate, shortTime } from '../utils'
import BaseModal from './BaseModal.vue'

const props = defineProps<{ lesson: Lesson | null }>()
const emit = defineEmits<{ close: [] }>()

const qr = ref<QrResult | null>(null)
const qrImage = ref('') // ảnh QR dạng data URL để gán vào thẻ <img>
const errorMessage = ref('')
const loading = ref(false)

// Số giây còn lại của mã QR
const secondsLeft = computed(() => {
  if (qr.value === null) return 0
  const ms = new Date(qr.value.expires_at).getTime() - now.value
  return Math.max(0, Math.ceil(ms / 1000))
})
const expired = computed(() => qr.value !== null && secondsLeft.value <= 0)

// Mỗi khi được truyền vào 1 buổi học mới thì gọi API mở QR
watch(
  () => props.lesson,
  async (lesson) => {
    qr.value = null
    qrImage.value = ''
    errorMessage.value = ''
    if (lesson === null) return

    loading.value = true
    try {
      const result = await openQr(lesson.class_code, lesson.lesson_date)
      syncWithServer(result.server_time)
      qrImage.value = await QRCode.toDataURL(result.code, { width: 640, margin: 1 })
      qr.value = result
    } catch (error) {
      errorMessage.value = getErrorMessage(error)
    } finally {
      loading.value = false
    }
  },
)

// Vòng tròn đếm ngược: độ dài đường viền tròn = 2 * pi * bán kính
const RADIUS = 26
const CIRCLE_LENGTH = 2 * Math.PI * RADIUS
const ringOffset = computed(() => {
  if (qr.value === null) return CIRCLE_LENGTH
  return CIRCLE_LENGTH * (1 - secondsLeft.value / qr.value.lifetime_seconds)
})
</script>

<template>
  <!-- QR chỉ mở được 1 lần mỗi buổi nên tắt close-on-backdrop, chỉ đóng khi bấm nút X -->
  <BaseModal :open="lesson !== null" width="md" :z-index="80" :close-on-backdrop="false" @close="emit('close')">
    <template v-if="lesson">
      <div class="flex items-start justify-between gap-4 bg-brand-600 px-5 py-3.5 text-white">
        <div class="min-w-0">
          <div class="text-xs font-medium tracking-wider text-white/75 uppercase">QR check-out cuối buổi học</div>
          <h2 class="truncate text-lg font-semibold">{{ lesson.course_name }}</h2>
          <div class="text-sm text-white/85">
            Lớp {{ lesson.class_code }} · {{ formatDate(lesson.lesson_date) }} ·
            {{ shortTime(lesson.start_time) }} - {{ shortTime(lesson.end_time) }} · {{ lesson.room_code }}
          </div>
        </div>
        <button class="rounded p-1 hover:bg-white/15" aria-label="Đóng" @click="emit('close')">
          <svg width="22" height="22" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
        </button>
      </div>

      <div class="flex flex-col items-center gap-4 px-5 py-6">
        <div v-if="loading" class="py-24 text-slate-400">Đang tạo mã QR...</div>

        <p v-else-if="errorMessage" class="w-full rounded-lg bg-red-50 px-4 py-3 text-center text-sm text-red-700">{{ errorMessage }}</p>

        <template v-else-if="qr">
          <div class="relative aspect-square w-full max-w-[360px] rounded-xl border-2 border-slate-200 bg-white p-3">
            <img :src="qrImage" alt="Mã QR check-out" class="h-full w-full" :class="expired ? 'opacity-15 blur-[2px]' : ''" />
            <div v-if="expired" class="absolute inset-0 grid place-items-center p-6">
              <div class="rounded-lg bg-white/95 px-5 py-4 text-center shadow-lg ring-1 ring-slate-200">
                <div class="font-semibold text-slate-800">Mã QR đã hết hạn</div>
              </div>
            </div>
          </div>

          <div v-if="!expired" class="flex items-center gap-3">
            <svg width="64" height="64" viewBox="0 0 64 64" class="-rotate-90">
              <circle cx="32" cy="32" :r="RADIUS" fill="none" stroke="#e2e8f0" stroke-width="6" />
              <circle
                cx="32" cy="32" :r="RADIUS" fill="none" stroke="#a51d2d" stroke-width="6" stroke-linecap="round"
                :stroke-dasharray="CIRCLE_LENGTH" :stroke-dashoffset="ringOffset"
                style="transition: stroke-dashoffset 1s linear"
              />
            </svg>
            <div>
              <div class="text-3xl font-bold tabular-nums" :class="secondsLeft <= 5 ? 'text-red-600' : 'text-slate-800'">{{ secondsLeft }}s</div>
            </div>
          </div>
        </template>
      </div>
    </template>
  </BaseModal>
</template>

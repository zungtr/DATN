<script setup lang="ts">
// POPUP THÔNG TIN CÁ NHÂN CỦA GIẢNG VIÊN (mở từ menu góc phải trên thanh tiêu đề)
import { auth, getDisplayName } from '../auth'
import type { Me } from '../types'
import { formatDate, initials } from '../utils'
import BaseModal from './BaseModal.vue'

defineProps<{ open: boolean }>()
const emit = defineEmits<{ close: [] }>()

// Danh sách [tên thông tin, giá trị] để hiển thị thành bảng 2 cột
function profileFields(me: Me): [string, string][] {
  return [
    ['Mã cán bộ', me.username],
    ['Họ và tên', me.full_name],
    ['Học hàm, học vị', me.academic_title ?? '—'],
    ['Giới tính', me.gender],
    ['Ngày sinh', formatDate(me.date_of_birth)],
    ['Số điện thoại', me.phone],
    ['Email', me.email],
    ['Đơn vị công tác', me.department],
    ['Vai trò', me.is_admin ? 'Quản trị viên' : 'Giảng viên'],
  ]
}
</script>

<template>
  <BaseModal :open="open" width="md" :z-index="60" @close="emit('close')">
    <div class="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
      <h2 class="text-lg font-semibold text-slate-800">Thông tin cá nhân</h2>
      <button class="rounded p-1 text-slate-500 hover:bg-slate-100" aria-label="Đóng" @click="emit('close')">
        <svg width="20" height="20" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
      </button>
    </div>

    <div v-if="auth.me" class="flex flex-col gap-6 p-5 sm:flex-row">
      <div class="flex shrink-0 flex-col items-center gap-2 sm:w-40">
        <div class="grid h-24 w-24 place-items-center rounded-full bg-gradient-to-br from-sky-300 to-blue-500 text-2xl font-bold text-white">
          {{ initials(auth.me.full_name) }}
        </div>
        <div class="text-center text-sm font-semibold text-slate-800">{{ getDisplayName() }}</div>
        <span class="rounded bg-brand-100 px-2 py-0.5 text-xs font-semibold text-brand-700">
          {{ auth.me.is_admin ? 'Admin' : 'Giảng viên' }}
        </span>
      </div>

      <dl class="grid flex-1 grid-cols-1 gap-x-6 gap-y-2.5 text-sm sm:grid-cols-[auto_1fr]">
        <template v-for="[label, value] in profileFields(auth.me)" :key="label">
          <dt class="text-slate-500">{{ label }}</dt>
          <dd class="-mt-2 font-medium break-words text-slate-800 sm:mt-0">{{ value }}</dd>
        </template>
      </dl>
    </div>
  </BaseModal>
</template>

<script setup lang="ts">
// THANH TIÊU ĐỀ PHÍA TRÊN: logo, ngày hôm nay, tuần học, tên giảng viên và nút đăng xuất
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { auth, getDisplayName, logout } from '../auth'
import { now } from '../clock'
import { formatDate, initials, vnDateOf, WEEKDAY_NAMES, weekdayOf } from '../utils'
import InstructorProfileModal from './InstructorProfileModal.vue'
import LogoMark from './LogoMark.vue'

defineProps<{ currentWeek: number | null }>()
const router = useRouter()

const menuOpen = ref(false)
const profileOpen = ref(false)

const todayText = computed(() => {
  const today = vnDateOf(now.value)
  return WEEKDAY_NAMES[weekdayOf(today)] + ', ' + formatDate(today)
})

function openProfile() {
  menuOpen.value = false
  profileOpen.value = true
}

function handleLogout() {
  logout()
  router.push('/login')
}
</script>

<template>
  <header class="sticky top-0 z-30 bg-white shadow-[0_2px_6px_rgba(15,23,42,0.08)]">
    <!-- Dải đỏ phía trên -->
    <div class="border-t-4 border-slate-700 bg-brand-600 text-white">
      <div class="mx-auto flex h-10 max-w-[1440px] items-center justify-end gap-x-5 px-4 text-sm sm:h-12 sm:px-6 sm:text-[15px]">
        
        <span class="font-medium">{{ todayText }}</span>
        <span v-if="currentWeek" class="rounded bg-yellow-400 px-2 py-0.5 text-xs font-bold text-brand-800 sm:text-sm">Tuần {{ currentWeek }}</span>
      </div>
    </div>

    <div class="relative mx-auto flex h-16 max-w-[1440px] items-center gap-4 px-4 sm:h-[72px] sm:px-6">
      <!-- Logo nằm đè lên dải đỏ giống cổng thông tin của trường -->
      <div class="absolute -top-10 left-4 bg-white p-1 shadow-md sm:-top-12 sm:left-6">
        <LogoMark :size="90" />
      </div>
      <div class="w-[100px] shrink-0" />
      <div class="min-w-0 flex-1">
        <div class="truncate text-lg font-bold text-brand-600 sm:text-xl">Đại học Bách khoa Hà Nội</div>
        <div class="hidden truncate text-sm text-slate-500 sm:block">Hệ thống điểm danh HUSTAttend</div>
      </div>

      <!-- Tên người dùng, bấm vào để mở menu -->
      <div class="relative">
        <button class="flex items-center gap-3 rounded-full py-1 pr-1 pl-3 hover:bg-slate-100" @click="menuOpen = !menuOpen">
          <span class="hidden text-right leading-tight md:block">
            <span class="block text-sm font-semibold text-slate-800">{{ getDisplayName() }}</span>
            <span class="block text-xs text-slate-500">Mã cán bộ: {{ auth.me?.username }}</span>
          </span>
          <span class="grid h-11 w-11 place-items-center rounded-full bg-gradient-to-br from-sky-300 to-blue-500 text-sm font-bold text-white sm:h-12 sm:w-12">
            {{ initials(auth.me?.full_name ?? '?') }}
          </span>
        </button>
        <div v-if="menuOpen" class="absolute right-0 mt-2 w-64 overflow-hidden rounded-lg border border-slate-200 bg-white py-1 text-sm shadow-lg">
          <div class="px-4 py-2 text-xs text-slate-500">
            {{ auth.me?.department }}
            <span v-if="auth.me?.is_admin" class="ml-1 rounded bg-brand-100 px-1.5 py-0.5 font-semibold text-brand-700">Admin</span>
          </div>
          <button class="block w-full px-4 py-2 text-left text-slate-700 hover:bg-slate-100" @click="openProfile">Thông tin cá nhân</button>
          <button class="block w-full px-4 py-2 text-left text-brand-600 hover:bg-brand-50" @click="handleLogout">Đăng xuất</button>
        </div>
      </div>
    </div>

    <InstructorProfileModal :open="profileOpen" @close="profileOpen = false" />
  </header>
</template>

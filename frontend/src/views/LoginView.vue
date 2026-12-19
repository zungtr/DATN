<script setup lang="ts">
// TRANG ĐĂNG NHẬP: nhập mã cán bộ và mật khẩu (mặc định là số CCCD 12 chữ số)
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getErrorMessage } from '../api'
import { login } from '../auth'
import LogoMark from '../components/LogoMark.vue'

const router = useRouter()
const route = useRoute()

const username = ref('')
const password = ref('')
const showPassword = ref(false)
const loading = ref(false)
// Bị đá về đây vì token hết hạn thì đường dẫn có ?expired=1
const errorMessage = ref(route.query.expired ? 'Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.' : '')

async function handleSubmit() {
  errorMessage.value = ''
  loading.value = true
  try {
    await login(username.value.trim(), password.value)
    router.replace('/')
  } catch (error) {
    errorMessage.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="flex min-h-screen flex-col bg-slate-100 lg:flex-row">
    <!-- Cột bên trái: giới thiệu -->
    <section class="relative flex flex-col justify-between overflow-hidden bg-brand-600 px-6 py-8 text-white lg:w-[46%] lg:px-14 lg:py-12">
      <div class="pointer-events-none absolute -top-24 -right-24 h-80 w-80 rounded-full border-[40px] border-white/5" />
      <div class="pointer-events-none absolute -bottom-32 -left-20 h-96 w-96 rounded-full border-[56px] border-white/5" />
      <div class="relative flex items-center gap-4">
        <div class="bg-white p-1 shadow-lg"><LogoMark :size="72" /></div>
        <div>
          <div class="text-sm font-medium tracking-[0.18em] text-white/75 uppercase">Đại học Bách khoa Hà Nội</div>
          <div class="text-2xl font-bold">HUSTAttend</div>
        </div>
      </div>
      <div class="relative mt-10 hidden lg:block">
        <h1 class="text-4xl leading-tight font-bold">Hệ thống điểm danh<br />dành cho giảng viên</h1>
        <ul class="mt-8 space-y-3 text-[15px] text-white/90">
          <li class="flex gap-3"><span class="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-yellow-300" />Xem thời khóa biểu theo lịch hoặc theo danh sách lớp học</li>
          <li class="flex gap-3"><span class="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-yellow-300" />Theo dõi và chỉnh sửa kết quả điểm danh từng buổi học</li>
          <li class="flex gap-3"><span class="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-yellow-300" />Mở mã QR check-out trong 5 phút cuối buổi học</li>
        </ul>
      </div>
      <div class="relative mt-8 hidden text-sm text-white/60 lg:block">Hỗ trợ kỹ thuật: liên hệ quản trị viên của khoa</div>
    </section>

    <!-- Form đăng nhập -->
    <main class="flex flex-1 items-center justify-center px-4 py-10 sm:px-6">
      <form class="w-full max-w-md rounded-2xl bg-white p-7 shadow-xl ring-1 ring-slate-200 sm:p-9" @submit.prevent="handleSubmit">
        <h2 class="text-2xl font-bold text-slate-800">Đăng nhập</h2>
        <p class="mt-1 text-sm text-slate-500">Dành cho tài khoản giảng viên</p>

        <label class="mt-7 block">
          <span class="mb-1.5 block text-sm font-semibold text-slate-700">Mã cán bộ</span>
          <input
            v-model="username"
            required
            autofocus
            placeholder="Ví dụ: GV1001"
            class="w-full rounded-lg border border-slate-300 px-3.5 py-2.5 uppercase outline-none placeholder:normal-case focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
        </label>

        <label class="mt-5 block">
          <span class="mb-1.5 block text-sm font-semibold text-slate-700">Mật khẩu</span>
          <span class="relative block">
            <input
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              required
              class="w-full rounded-lg border border-slate-300 py-2.5 pr-16 pl-3.5 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
            <button type="button" class="absolute top-1/2 right-2 -translate-y-1/2 rounded px-2 py-1 text-xs font-semibold text-slate-500 hover:bg-slate-100" @click="showPassword = !showPassword">
              {{ showPassword ? 'Ẩn' : 'Hiện' }}
            </button>
          </span>
          <span class="mt-1.5 block text-xs text-slate-500">Mật khẩu mặc định là số căn cước công dân (12 chữ số).</span>
        </label>

        <p v-if="errorMessage" class="mt-5 rounded-lg bg-red-50 px-3.5 py-2.5 text-sm text-red-700">{{ errorMessage }}</p>

        <button
          type="submit"
          :disabled="loading"
          class="mt-7 w-full rounded-lg bg-brand-600 py-3 font-semibold text-white shadow-sm hover:bg-brand-700 disabled:opacity-60"
        >
          {{ loading ? 'Đang đăng nhập...' : 'Đăng nhập' }}
        </button>
      </form>
    </main>
  </div>
</template>

<script setup lang="ts">
// POPUP HỒ SƠ SINH VIÊN (mở khi bấm vào tên sinh viên)
// Ảnh lấy từ thư mục image/students của project, backend phục vụ ở đường dẫn /images/students/...
import { ref, watch } from 'vue'
import { getErrorMessage, getStudent } from '../api'
import type { StudentProfile } from '../types'
import { formatDate, initials } from '../utils'
import BaseModal from './BaseModal.vue'

const props = defineProps<{ studentId: string | null }>()
const emit = defineEmits<{ close: [] }>()

const student = ref<StudentProfile | null>(null)
const loading = ref(false)
const errorMessage = ref('')

watch(
  () => props.studentId,
  async (studentId) => {
    student.value = null
    errorMessage.value = ''
    if (studentId === null) return
    loading.value = true
    try {
      student.value = await getStudent(studentId)
    } catch (error) {
      errorMessage.value = getErrorMessage(error)
    } finally {
      loading.value = false
    }
  },
)

// Danh sách [tên thông tin, giá trị] để hiển thị thành bảng 2 cột
function profileFields(s: StudentProfile): [string, string][] {
  return [
    ['Mã số sinh viên', s.student_code],
    ['Họ và tên', s.full_name],
    ['Giới tính', s.gender],
    ['Ngày sinh', formatDate(s.date_of_birth)],
    ['Số điện thoại', s.phone],
    ['Email trường cấp', s.school_email],
    ['Email cá nhân', s.personal_email ?? '—'],
    ['Lớp đào tạo', s.training_class],
    ['Ngành học', s.major],
    ['Đơn vị đào tạo', s.training_unit],
    ['Hệ đào tạo', s.education_program],
    ['Khóa đào tạo', s.cohort],
  ]
}
</script>

<template>
  <BaseModal :open="studentId !== null" width="md" :z-index="60" @close="emit('close')">
    <div class="flex items-center justify-between border-b border-slate-200 px-5 py-3.5">
      <h2 class="text-lg font-semibold text-slate-800">Thông tin sinh viên</h2>
      <button class="rounded p-1 text-slate-500 hover:bg-slate-100" aria-label="Đóng" @click="emit('close')">
        <svg width="20" height="20" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
      </button>
    </div>

    <div v-if="loading" class="px-5 py-12 text-center text-slate-500">Đang tải...</div>
    <p v-else-if="errorMessage" class="m-5 rounded-lg bg-red-50 px-4 py-3 text-sm text-red-700">{{ errorMessage }}</p>

    <div v-else-if="student" class="flex flex-col gap-6 p-5 sm:flex-row">
      <!-- Ảnh đại diện: chưa có file ảnh thì hiện chữ cái đầu của tên -->
      <div class="mx-auto h-48 w-36 shrink-0 overflow-hidden rounded-lg border border-slate-200 bg-slate-100 sm:mx-0">
        <img v-if="student.photo_url" :src="student.photo_url" :alt="'Ảnh ' + student.full_name" class="h-full w-full object-cover" />
        <div v-else class="grid h-full w-full place-items-center bg-gradient-to-b from-slate-200 to-slate-300 text-3xl font-bold text-slate-500">
          {{ initials(student.full_name) }}
        </div>
      </div>

      <dl class="grid flex-1 grid-cols-1 gap-x-6 gap-y-2.5 text-sm sm:grid-cols-[auto_1fr]">
        <template v-for="[label, value] in profileFields(student)" :key="label">
          <dt class="text-slate-500">{{ label }}</dt>
          <dd class="-mt-2 font-medium break-words text-slate-800 sm:mt-0">{{ value }}</dd>
        </template>
      </dl>
    </div>
  </BaseModal>
</template>

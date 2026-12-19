<script setup lang="ts">
// BẢNG CÁC LỚP HỌC CỦA KỲ (chế độ "Xem theo danh sách lớp học")
// Bấm "Xem chi tiết" để mở popup các tuần học của lớp đó.
import type { ClassInfo } from '../types'
import { lessonTimeText } from '../utils'

defineProps<{ classes: ClassInfo[]; showInstructor: boolean }>()
const emit = defineEmits<{ open: [classInfo: ClassInfo] }>()
</script>

<template>
  <div class="overflow-x-auto rounded-lg border border-head-line">
    <table class="w-full min-w-[1040px] border-collapse text-[15px]">
      <thead class="bg-head text-slate-800">
        <tr>
          <th class="w-14 border-r border-head-line px-2 py-3 font-semibold">STT</th>
          <th class="w-32 border-r border-head-line px-3 py-3 text-left font-semibold">Mã học phần</th>
          <th class="w-28 border-r border-head-line px-3 py-3 text-left font-semibold">Mã lớp</th>
          <th class="border-r border-head-line px-3 py-3 text-left font-semibold">Tên học phần</th>
          <th v-if="showInstructor" class="w-52 border-r border-head-line px-3 py-3 text-left font-semibold">Giảng viên</th>
          <th class="w-28 border-r border-head-line px-3 py-3 text-left font-semibold">Phòng học</th>
          <th class="w-80 border-r border-head-line px-3 py-3 text-left font-semibold">Lịch học cố định</th>
          <th class="w-36 px-3 py-3 font-semibold" />
        </tr>
      </thead>
      <tbody>
        <tr v-for="(classInfo, index) in classes" :key="classInfo.class_code" class="border-t border-slate-200 align-top hover:bg-slate-50">
          <td class="border-r border-slate-200 px-2 py-3.5 text-center">{{ index + 1 }}</td>
          <td class="border-r border-slate-200 px-3 py-3.5 font-medium">{{ classInfo.course_code }}</td>
          <td class="border-r border-slate-200 px-3 py-3.5 font-medium">{{ classInfo.class_code }}</td>
          <td class="border-r border-slate-200 px-3 py-3.5">
            <div class="font-medium text-slate-800">{{ classInfo.course_name }}</div>
            <div class="text-xs text-slate-500">{{ classInfo.class_type }} · {{ classInfo.credits }} tín chỉ · {{ classInfo.student_count }} sinh viên</div>
          </td>
          <td v-if="showInstructor" class="border-r border-slate-200 px-3 py-3.5">{{ classInfo.instructor_name }}</td>
          <td class="border-r border-slate-200 px-3 py-3.5">{{ classInfo.room_code }}</td>
          <td class="border-r border-slate-200 px-3 py-3.5 text-sm text-slate-700">
            {{ lessonTimeText(classInfo.weekday, classInfo.start_time, classInfo.end_time) }}
          </td>
          <td class="px-3 py-3 text-center">
            <button
              class="rounded-md bg-yellow-300 px-3.5 py-1.5 text-sm font-bold whitespace-nowrap text-red-700 shadow-sm ring-1 ring-yellow-400 hover:bg-yellow-400"
              @click="emit('open', classInfo)"
            >
              Xem chi tiết
            </button>
          </td>
        </tr>
        <tr v-if="classes.length === 0">
          <td colspan="8" class="px-4 py-14 text-center text-slate-500">Không có lớp nào phù hợp</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

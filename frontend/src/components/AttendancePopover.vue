<script setup lang="ts">
// Ô NHỎ HIỆN CHI TIẾT ĐIỂM DANH khi bấm vào biểu tượng trạng thái của 1 sinh viên:
// thời gian ghi nhận, giờ check-in, giờ check-out, lý do xin nghỉ, minh chứng, người sửa.
// Ô được đặt ngay dưới nút vừa bấm (anchor là vị trí của nút đó trên màn hình).
import { computed } from 'vue'
import type { LessonStudentRow } from '../types'
import { formatDateTime, STATUS_LABEL } from '../utils'
import StatusIcon from './StatusIcon.vue'

const props = defineProps<{ row: LessonStudentRow; anchor: DOMRect }>()
const emit = defineEmits<{ close: [] }>()

const BOX_WIDTH = 300

// Đặt ô dưới nút; nếu sát mép dưới màn hình thì đặt lên trên nút
const position = computed(() => {
  let left = props.anchor.left + props.anchor.width / 2 - BOX_WIDTH / 2
  left = Math.max(8, Math.min(left, window.innerWidth - BOX_WIDTH - 8))
  let top = props.anchor.bottom + 8
  if (top + 260 > window.innerHeight) top = Math.max(8, props.anchor.top - 260)
  return { left: left + 'px', top: top + 'px', width: BOX_WIDTH + 'px' }
})

const info = computed(() => props.row.attendance)
</script>

<template>
  <Teleport to="body">
    <!-- Lớp trong suốt phủ cả màn hình: bấm ra ngoài thì đóng ô chi tiết -->
    <div class="fixed inset-0 z-[70]" @mousedown="emit('close')" @wheel="emit('close')">
      <div class="fixed rounded-lg border border-slate-200 bg-white p-4 text-sm shadow-xl" :style="position" @mousedown.stop>
        <div class="mb-3 flex items-center gap-2.5 border-b border-slate-100 pb-2.5">
          <StatusIcon :status="row.status" />
          <div class="min-w-0">
            <div class="font-semibold text-slate-800">{{ row.status ? STATUS_LABEL[row.status] : 'Chưa điểm danh' }}</div>
            <div class="truncate text-xs text-slate-500">{{ row.full_name }} · {{ row.student_code }}</div>
          </div>
        </div>

        <p v-if="info === null && row.status === 'ABSENT'" class="text-slate-500">
          Sinh viên không điểm danh buổi này nên hệ thống tính là vắng không phép.
        </p>
        <p v-else-if="info === null" class="text-slate-500">Sinh viên chưa điểm danh buổi này.</p>

        <dl v-else class="grid grid-cols-[110px_1fr] gap-x-2 gap-y-1.5">
          <dt class="text-slate-500">Ghi nhận lúc</dt>
          <dd class="font-medium text-slate-800">{{ formatDateTime(info.recorded_at) }}</dd>

          <!-- Chỉ hiện lý do, minh chứng khi kết quả đang là "Vắng có phép".
               Nếu giảng viên sửa sang kết quả khác thì ẩn đi (dữ liệu vẫn giữ trong database) -->
          <template v-if="row.status === 'EXCUSED'">
            <dt class="text-slate-500">Lý do xin nghỉ</dt>
            <dd class="font-medium break-words text-slate-800">{{ info.leave_reason ?? '—' }}</dd>
            <dt class="text-slate-500">Minh chứng</dt>
            <dd>
              <a v-if="info.leave_evidence_url" :href="info.leave_evidence_url" target="_blank" rel="noopener noreferrer" class="font-medium text-link underline">Xem minh chứng</a>
              <span v-else class="text-slate-400">Không có</span>
            </dd>
          </template>

          <template v-if="info.check_in_time">
            <dt class="text-slate-500">Check-in</dt>
            <dd class="font-medium text-slate-800">{{ formatDateTime(info.check_in_time) }}</dd>
            <dt class="text-slate-500">Check-out</dt>
            <dd class="font-medium" :class="info.check_out_time ? 'text-slate-800' : 'text-red-600'">
              {{ info.check_out_time ? formatDateTime(info.check_out_time) : 'Chưa check-out' }}
            </dd>
          </template>

          <dt class="text-slate-500">Người ghi nhận</dt>
          <dd class="font-medium text-slate-800">{{ info.updated_by_name ?? 'Sinh viên (qua app)' }}</dd>
        </dl>
      </div>
    </div>
  </Teleport>
</template>

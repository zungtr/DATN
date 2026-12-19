<script setup lang="ts">
// POPUP ĐIỂM DANH CỦA 1 BUỔI HỌC
// - Bảng sinh viên: MSSV, họ tên, trạng thái buổi này, tổng số buổi theo từng trạng thái tính đến buổi này.
// - Bấm vào biểu tượng trạng thái: xem thời gian ghi nhận, giờ check-in/out, lý do xin nghỉ.
// - Bấm vào tên: xem hồ sơ sinh viên.
// - Nút "Chỉnh sửa điểm danh":
//     giảng viên: chỉ đổi được trạng thái
//     admin: đổi được trạng thái, giờ check-in, giờ check-out, lý do xin nghỉ
// - Di chuột vào con số thống kê: hiện các ngày có kết quả đó. Bấm vào 1 ngày thì mở popup
//   của buổi ngày đó đè lên trên (chính component LessonModal này, lồng vào bên trong).
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { getErrorMessage, getLessonDetail, updateAttendance } from '../api'
import { now, syncWithServer } from '../clock'
import type { AttendanceChange, AttendanceStatus, Lesson, LessonDetail, LessonStudentRow } from '../types'
import {
  formatDate,
  formatTime,
  getPhase,
  lessonTimeText,
  removeAccents,
  STATUS_COUNT_KEY,
  STATUS_LABEL,
  STATUS_LIST,
  STATUS_SHORT_LABEL,
  WEEKDAY_NAMES,
  weekdayOf,
} from '../utils'
import AttendancePopover from './AttendancePopover.vue'
import BaseModal from './BaseModal.vue'
import PhaseBadge from './PhaseBadge.vue'
import QrButton from './QrButton.vue'
import StatusIcon from './StatusIcon.vue'
import StudentModal from './StudentModal.vue'

// zIndex: popup lồng bên trong (mở từ ô thống kê) thì có zIndex cao hơn để nằm đè lên popup hiện tại
const props = withDefaults(defineProps<{ classCode: string | null; lessonDate: string | null; zIndex?: number }>(), {
  zIndex: 50,
})
const emit = defineEmits<{ close: []; updated: []; qr: [lesson: Lesson] }>()

const detail = ref<LessonDetail | null>(null)
const loading = ref(false)
const loadError = ref('')
const searchText = ref('')

// ================= Tải dữ liệu =================
async function loadDetail() {
  if (props.classCode === null || props.lessonDate === null) return
  loading.value = true
  loadError.value = ''
  try {
    detail.value = await getLessonDetail(props.classCode, props.lessonDate)
    syncWithServer(detail.value.server_time)
  } catch (error) {
    loadError.value = getErrorMessage(error)
  } finally {
    loading.value = false
  }
}

// Mỗi khi mở popup cho 1 buổi học khác thì xóa dữ liệu cũ và tải lại
watch(
  () => [props.classCode, props.lessonDate],
  () => {
    detail.value = null
    editing.value = false
    searchText.value = ''
    popover.value = null
    openStudentId.value = null
    otherLessonDate.value = null
    loadDetail()
  },
)

// Danh sách sinh viên sau khi lọc theo ô tìm kiếm (tìm theo tên không dấu hoặc MSSV)
const visibleRows = computed(() => {
  if (detail.value === null) return []
  const keyword = removeAccents(searchText.value.trim())
  if (keyword === '') return detail.value.students
  return detail.value.students.filter(
    (row) => removeAccents(row.full_name).includes(keyword) || row.student_code.includes(keyword),
  )
})

// ================= Chỉnh sửa điểm danh =================
// Bản nháp của những sinh viên đang được sửa. Khóa là id sinh viên.
interface Draft {
  status: AttendanceStatus
  checkIn: string // 'HH:MM' hoặc '' (chỉ admin dùng)
  checkOut: string
  reason: string
}
const editing = ref(false)
const drafts = reactive<Record<string, Draft>>({})
const saving = ref(false)
const saveError = ref('')

function startEditing() {
  for (const studentId of Object.keys(drafts)) delete drafts[studentId]
  saveError.value = ''
  editing.value = true
}

function cancelEditing() {
  if (changes.value.length > 0 && !confirm('Bỏ các thay đổi chưa lưu?')) return
  editing.value = false
}

// Giờ 'HH:MM' của 1 thời điểm, không có thì trả về ''
function timeOrEmpty(moment: string | null | undefined): string {
  return moment ? formatTime(moment) : ''
}

// Bấm vào 1 biểu tượng trạng thái trong chế độ sửa
function chooseStatus(row: LessonStudentRow, status: AttendanceStatus) {
  if (drafts[row.student_id]) {
    drafts[row.student_id].status = status
  } else {
    drafts[row.student_id] = {
      status: status,
      checkIn: timeOrEmpty(row.attendance?.check_in_time),
      checkOut: timeOrEmpty(row.attendance?.check_out_time),
      reason: row.attendance?.leave_reason ?? '',
    }
  }
}

// Trạng thái đang hiển thị của 1 sinh viên (ưu tiên bản nháp nếu đang sửa)
function shownStatus(row: LessonStudentRow): AttendanceStatus | null {
  if (drafts[row.student_id]) return drafts[row.student_id].status
  return row.status
}

// Bản nháp có khác dữ liệu gốc không
function isChanged(row: LessonStudentRow): boolean {
  const draft = drafts[row.student_id]
  if (!draft) return false
  if (draft.status !== row.status) return true
  if (!detail.value?.is_admin) return false
  return (
    draft.checkIn !== timeOrEmpty(row.attendance?.check_in_time) ||
    draft.checkOut !== timeOrEmpty(row.attendance?.check_out_time) ||
    draft.reason.trim() !== (row.attendance?.leave_reason ?? '')
  )
}

// Danh sách thay đổi sẽ gửi lên backend
const changes = computed(() => {
  const list: AttendanceChange[] = []
  for (const row of detail.value?.students ?? []) {
    if (!isChanged(row)) continue
    const draft = drafts[row.student_id]
    if (detail.value?.is_admin) {
      list.push({
        student_id: row.student_id,
        status: draft.status,
        check_in_time: draft.checkIn || null,
        check_out_time: draft.checkOut || null,
        leave_reason: draft.reason.trim() || null,
      })
    } else {
      list.push({ student_id: row.student_id, status: draft.status })
    }
  }
  return list
})

async function saveChanges() {
  if (detail.value === null || changes.value.length === 0) return
  saving.value = true
  saveError.value = ''
  try {
    detail.value = await updateAttendance(detail.value.class_code, detail.value.lesson_date, changes.value)
    editing.value = false
    emit('updated') // báo cho trang chủ tải lại thời khóa biểu (để số liệu tổng hợp được cập nhật)
  } catch (error) {
    saveError.value = getErrorMessage(error)
  } finally {
    saving.value = false
  }
}

function closeModal() {
  if (editing.value && changes.value.length > 0 && !confirm('Bạn có thay đổi chưa lưu. Đóng và bỏ thay đổi?')) return
  emit('close')
}

// ================= Popup phụ =================
const popover = ref<{ row: LessonStudentRow; anchor: DOMRect } | null>(null)
const openStudentId = ref<string | null>(null)

function showAttendanceInfo(row: LessonStudentRow, event: MouseEvent) {
  const button = event.currentTarget as HTMLElement
  popover.value = { row: row, anchor: button.getBoundingClientRect() }
}

// ================= Mini popup các ngày (di chuột vào con số thống kê) =================
// Các buổi của 1 sinh viên có đúng trạng thái status, buổi gần nhất lên đầu
function datesOf(row: LessonStudentRow, status: AttendanceStatus) {
  const list = row.history.filter((item) => item.status === status)
  return list.reverse()
}

// Popup của buổi học khác (mở khi bấm vào 1 ngày trong mini popup), null = không mở
const otherLessonDate = ref<string | null>(null)

// Popup lồng bên trong vừa sửa điểm danh -> tải lại số liệu của popup hiện tại
function onOtherLessonUpdated() {
  loadDetail()
  emit('updated')
}

// Popup lồng bên trong được tạo ra lúc đã có sẵn classCode, nên phải tự tải dữ liệu khi vừa hiện ra
onMounted(loadDetail)

// Cứ 10 giây tải lại 1 lần để thấy ngay sinh viên vừa check-in / check-out,
// và để nút "Chỉnh sửa điểm danh" tự hiện ra khi QR hết hiệu lực hoặc hết khung giờ check-out.
// Không tải lại khi giảng viên đang sửa (tránh làm rối lúc đang chọn trạng thái).
// Sinh viên check-out muộn (nhờ vé QR) thì tối đa 10 giây sau web tự đổi từ "Vắng" thành "Có mặt".
const reloadTimer = window.setInterval(() => {
  if (detail.value !== null && !editing.value && !loading.value) loadDetail()
}, 10000)
onUnmounted(() => window.clearInterval(reloadTimer))

// Màu của ô tổng số buổi khi trùng với trạng thái của buổi này
const TOTAL_COLOR: Record<AttendanceStatus, string> = {
  PRESENT: 'bg-green-100 text-green-800 ring-green-300',
  LATE: 'bg-yellow-100 text-yellow-900 ring-yellow-300',
  ABSENT: 'bg-red-100 text-red-700 ring-red-300',
  EXCUSED: 'bg-amber-100 text-amber-800 ring-amber-300',
  CHECKED_IN: 'bg-green-100 text-green-800 ring-green-300',
}
</script>

<template>
  <BaseModal :open="classCode !== null" width="xl" :z-index="zIndex" @close="closeModal">
    <div class="flex h-[94vh] max-h-[960px] flex-col">
      <!-- Vùng cuộn chung: tiêu đề, thông tin buổi học và bảng sinh viên cùng cuộn lên/xuống với nhau.
           Riêng dòng tiêu đề cột của bảng (thead sticky) thì dính lại ở trên cùng khi cuộn. -->
      <div class="thin-scroll min-h-0 flex-1 overflow-auto">
      <!-- ===== Tiêu đề ===== -->
      <div class="flex shrink-0 items-start justify-between gap-4 bg-brand-600 px-5 py-3.5 text-white sm:px-6">
        <div class="min-w-0">
          <div class="flex flex-wrap items-center gap-2">
            <h2 class="text-lg font-semibold sm:text-xl">{{ detail ? detail.course_name : 'Đang tải...' }}</h2>
            <span v-if="detail" class="rounded bg-white px-0.5 py-0.5"><PhaseBadge :phase="getPhase(detail, now)" /></span>
          </div>
          <div v-if="detail" class="mt-0.5 text-sm text-white/85">
            Mã lớp {{ detail.class_code }} · Mã HP {{ detail.course_code }} ({{ detail.class_type }}) · Tuần học {{ detail.week }} ·
            {{ WEEKDAY_NAMES[weekdayOf(detail.lesson_date)] }}, {{ formatDate(detail.lesson_date) }}
          </div>
        </div>
        <div class="flex shrink-0 items-center gap-3">
          <div v-if="detail" class="rounded-lg bg-white px-2 py-1"><QrButton :lesson="detail" small @open="emit('qr', $event)" /></div>
          <button class="rounded p-1 hover:bg-white/15" aria-label="Đóng" @click="closeModal">
            <svg width="24" height="24" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="currentColor" stroke-width="2" stroke-linecap="round" /></svg>
          </button>
        </div>
      </div>

      <div v-if="loading && !detail" class="py-24 text-center text-slate-500">Đang tải danh sách sinh viên...</div>
      <p v-else-if="loadError" class="m-6 rounded-lg bg-red-50 px-4 py-3 text-red-700">{{ loadError }}</p>

      <template v-else-if="detail">
        <!-- ===== Thông tin buổi học ===== -->
        <div class="shrink-0 border-b border-slate-200 bg-slate-50 px-5 py-3 text-sm sm:px-6">
          <dl class="grid grid-cols-2 gap-x-6 gap-y-2 md:grid-cols-4">
            <div class="col-span-2">
              <dt class="text-xs text-slate-500">Thời gian học</dt>
              <dd class="font-semibold">{{ lessonTimeText(weekdayOf(detail.lesson_date), detail.start_time, detail.end_time) }}</dd>
            </div>
            <div><dt class="text-xs text-slate-500">Phòng học</dt><dd class="font-semibold">{{ detail.room_code }}</dd></div>
            <div><dt class="text-xs text-slate-500">Sĩ số</dt><dd class="font-semibold">{{ detail.student_count }} sinh viên</dd></div>
            <div class="col-span-2"><dt class="text-xs text-slate-500">Giảng viên</dt><dd class="font-semibold">{{ detail.instructor_name }}</dd></div>
          </dl>
        </div>

        <!-- ===== Tổng hợp buổi này + công cụ ===== -->
        <div class="flex shrink-0 flex-wrap items-center gap-x-5 gap-y-2 px-5 py-3 sm:px-6">
          <div class="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-sm">
            <span class="font-semibold text-slate-700">Điểm danh:</span>
            <span class="inline-flex items-center gap-1.5"><StatusIcon status="PRESENT" :size="18" /> {{ detail.counts.present }}</span>
            <span class="inline-flex items-center gap-1.5"><StatusIcon status="LATE" /> {{ detail.counts.late }}</span>
            <span class="inline-flex items-center gap-1.5"><StatusIcon status="ABSENT" :size="18" /> {{ detail.counts.absent }}</span>
            <span class="inline-flex items-center gap-1.5"><StatusIcon status="EXCUSED" :size="18" /> {{ detail.counts.excused }}</span>
            <span v-if="detail.counts.checked_in > 0" class="inline-flex items-center gap-1.5">
              <StatusIcon status="CHECKED_IN" :size="18" /> {{ detail.counts.checked_in }} đã check-in
            </span>
            <span v-if="detail.counts.not_yet > 0" class="inline-flex items-center gap-1.5 text-slate-500">
              <StatusIcon :status="null" /> {{ detail.counts.not_yet }} chưa điểm danh
            </span>
          </div>
          <div class="ml-auto flex flex-wrap items-center gap-2">
            <input
              v-model="searchText"
              placeholder="Tìm tên hoặc MSSV"
              class="w-52 rounded-lg border border-slate-300 px-3 py-1.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
            <template v-if="!editing">
              <button
                v-if="detail.can_edit"
                class="rounded-lg border border-brand-600 px-3 py-1.5 text-sm font-semibold text-brand-600 hover:bg-brand-50"
                @click="startEditing"
              >
                ✎ Chỉnh sửa điểm danh
              </button>
              <span v-else class="rounded-lg bg-slate-100 px-3 py-1.5 text-xs text-slate-500">{{ detail.edit_message }}, chưa thể chỉnh sửa</span>
            </template>
          </div>
        </div>

        <!-- ===== Bảng sinh viên ===== -->
        <div class="border-t border-slate-200">
          <table class="w-full min-w-[760px] border-collapse text-sm">
            <thead class="sticky top-0 z-10 bg-head text-slate-800">
              <tr>
                <th rowspan="2" class="w-12 border-r border-b border-head-line px-2 py-2 font-semibold">STT</th>
                <th rowspan="2" class="w-28 border-r border-b border-head-line px-3 py-2 text-left font-semibold">MSSV</th>
                <th rowspan="2" class="border-r border-b border-head-line px-3 py-2 text-left font-semibold">Họ và tên</th>
                <th rowspan="2" class="border-r border-b border-head-line px-2 py-2 font-semibold" :class="editing ? 'w-52' : 'w-24'">Điểm danh</th>
                <th colspan="4" class="border-b border-head-line px-2 py-1.5 text-xs font-semibold">
                  Thống kê kết quả điểm danh ({{ detail.lessons_so_far }} buổi)
                </th>
              </tr>
              <tr class="text-xs">
                <th v-for="status in STATUS_LIST" :key="status" class="w-[92px] border-r border-b border-head-line px-1 py-1.5 font-semibold last:border-r-0">
                  <span class="flex flex-col items-center gap-1"><StatusIcon :status="status" :size="16" />{{ STATUS_SHORT_LABEL[status] }}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              <template v-for="(row, index) in visibleRows" :key="row.student_id">
                <tr class="border-b border-slate-200" :class="isChanged(row) ? 'bg-yellow-50' : 'hover:bg-slate-50'">
                  <td class="border-r border-slate-200 px-2 py-2 text-center text-slate-500">{{ index + 1 }}</td>
                  <td class="border-r border-slate-200 px-3 py-2 tabular-nums">{{ row.student_code }}</td>
                  <td class="border-r border-slate-200 px-3 py-2">
                    <button class="text-left font-medium text-link underline-offset-2 hover:underline" @click="openStudentId = row.student_id">
                      {{ row.full_name }}
                    </button>
                  </td>

                  <!-- Cột "Điểm danh": chế độ xem thì là 1 biểu tượng, chế độ sửa thì là 4 nút để chọn -->
                  <td class="border-r border-slate-200 px-2 py-1.5 text-center">
                    <div v-if="editing" class="flex justify-center gap-1">
                      <button
                        v-for="status in STATUS_LIST"
                        :key="status"
                        :title="STATUS_LABEL[status]"
                        class="grid h-9 w-11 place-items-center rounded-md border"
                        :class="shownStatus(row) === status ? 'border-brand-500 bg-white ring-2 ring-brand-300' : 'border-transparent opacity-35 hover:border-slate-300 hover:opacity-100'"
                        @click="chooseStatus(row, status)"
                      >
                        <StatusIcon :status="status" :size="19" />
                      </button>
                    </div>
                    <button v-else class="rounded-md px-2 py-1 hover:bg-slate-100" @click="showAttendanceInfo(row, $event)">
                      <StatusIcon :status="row.status" />
                    </button>
                  </td>

                  <!-- 4 cột tổng số buổi -->
                  <td v-for="status in STATUS_LIST" :key="status" class="border-r border-slate-200 px-1 py-2 text-center tabular-nums last:border-r-0">
                    <!-- "group": di chuột vào con số thì mini popup bên trong (group-hover:block) mới hiện ra -->
                    <div class="group relative inline-block">
                      <span
                        class="inline-block min-w-8 rounded-full px-2 py-0.5"
                        :class="row.status === status ? 'font-bold ring-1 ' + TOTAL_COLOR[status] : row.totals[STATUS_COUNT_KEY[status]] > 0 ? 'text-slate-700' : 'text-slate-300'"
                      >{{ row.totals[STATUS_COUNT_KEY[status]] }}</span>

                      <!-- Mini popup các ngày: nằm ngay bên trái con số (right-full).
                           pr-1 là khoảng đệm trong suốt để rê chuột từ con số sang popup không bị tắt -->
                      <div v-if="row.totals[STATUS_COUNT_KEY[status]] > 0" class="absolute top-0 right-full z-20 hidden pr-1 group-hover:block">
                        <ul class="thin-scroll max-h-52 w-48 overflow-y-auto rounded-lg border border-slate-200 bg-white py-1 text-left text-sm shadow-xl">
                          <li v-for="item in datesOf(row, status)" :key="item.lesson_date">
                            <!-- Buổi đang xem thì để chữ xám, không bấm được -->
                            <div v-if="item.lesson_date === detail.lesson_date" class="flex items-center gap-2 px-3 py-1.5 text-slate-400">
                              <StatusIcon :status="status" :size="14" />
                              <span>{{ formatDate(item.lesson_date) }}</span>
                              <span class="ml-auto text-xs">Tuần {{ item.week }}</span>
                            </div>
                            <button v-else class="flex w-full items-center gap-2 px-3 py-1.5 hover:bg-slate-100" @click="otherLessonDate = item.lesson_date">
                              <StatusIcon :status="status" :size="14" />
                              <span class="font-medium text-link">{{ formatDate(item.lesson_date) }}</span>
                              <span class="ml-auto text-xs text-slate-500">Tuần {{ item.week }}</span>
                            </button>
                          </li>
                        </ul>
                      </div>
                    </div>
                  </td>
                </tr>

                <!-- Dòng phụ chỉ admin có: sửa giờ check-in, check-out và lý do xin nghỉ -->
                <tr v-if="editing && detail.is_admin && drafts[row.student_id]" class="border-b border-slate-200 bg-yellow-50">
                  <td colspan="3" class="px-3 py-2 text-right text-xs text-slate-500">Chi tiết của {{ row.full_name }}:</td>
                  <td colspan="5" class="px-2 py-2">
                    <div class="flex flex-wrap items-center gap-3 text-xs text-slate-600">
                      <label>Check-in <input v-model="drafts[row.student_id].checkIn" type="time" class="ml-1 rounded border border-slate-300 px-1.5 py-1 text-sm" /></label>
                      <label>Check-out <input v-model="drafts[row.student_id].checkOut" type="time" class="ml-1 rounded border border-slate-300 px-1.5 py-1 text-sm" /></label>
                      <input
                        v-model="drafts[row.student_id].reason"
                        maxlength="500"
                        placeholder="Lý do xin nghỉ"
                        class="min-w-[200px] flex-1 rounded border border-slate-300 px-2 py-1 text-sm"
                      />
                    </div>
                  </td>
                </tr>
              </template>
              <tr v-if="visibleRows.length === 0">
                <td colspan="8" class="px-4 py-10 text-center text-slate-500">Không có sinh viên phù hợp</td>
              </tr>
            </tbody>
          </table>
        </div>
      </template>
      </div>
      <!-- hết vùng cuộn chung -->

      <!-- ===== Thanh lưu (chỉ hiện khi đang sửa, luôn nằm cố định ở đáy popup) ===== -->
      <div v-if="detail && editing" class="flex shrink-0 flex-wrap items-center gap-3 border-t border-slate-200 bg-white px-5 py-3 sm:px-6">
        <span class="text-sm text-slate-600">Đã thay đổi <b>{{ changes.length }}</b> sinh viên</span>
        <span v-if="saveError" class="text-sm text-red-600">{{ saveError }}</span>
        <div class="ml-auto flex gap-2">
          <button class="rounded-lg px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100" @click="cancelEditing">Hủy</button>
          <button
            :disabled="changes.length === 0 || saving"
            class="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:cursor-not-allowed disabled:opacity-50"
            @click="saveChanges"
          >
            {{ saving ? 'Đang lưu...' : 'Lưu thay đổi' }}
          </button>
        </div>
      </div>
    </div>

    <AttendancePopover v-if="popover" :row="popover.row" :anchor="popover.anchor" @close="popover = null" />
    <StudentModal :student-id="openStudentId" @close="openStudentId = null" />
    <!-- Popup của buổi học khác, đè lên popup này. v-if để chỉ tạo ra khi cần (tránh lồng vô hạn) -->
    <LessonModal
      v-if="otherLessonDate"
      :class-code="classCode"
      :lesson-date="otherLessonDate"
      :z-index="zIndex + 2"
      @close="otherLessonDate = null"
      @updated="onOtherLessonUpdated"
      @qr="emit('qr', $event)"
    />
  </BaseModal>
</template>

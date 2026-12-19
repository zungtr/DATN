<script setup lang="ts">
// KHUNG POPUP DÙNG CHUNG: nền tối phủ toàn màn hình + hộp trắng ở giữa.
// Nội dung bên trong do component cha truyền vào qua <slot />.
//   open:            true thì hiện popup
//   width:           độ rộng của hộp ('sm' nhỏ, 'md' vừa, 'xl' rất rộng)
//   zIndex:          popup nào có zIndex lớn hơn thì nằm đè lên trên
//   closeOnBackdrop: bấm ra vùng nền tối bên ngoài có đóng popup không (mặc định true)
// Bấm ra vùng nền tối (trừ thanh cuộn) thì phát sự kiện 'close' để component cha đóng popup.
const props = withDefaults(
  defineProps<{ open: boolean; width?: 'sm' | 'md' | 'xl'; zIndex?: number; closeOnBackdrop?: boolean }>(),
  {
    width: 'md',
    zIndex: 40,
    closeOnBackdrop: true,
  },
)
const emit = defineEmits<{ close: [] }>()

const WIDTH_CLASS = { sm: 'max-w-md', md: 'max-w-2xl', xl: 'max-w-7xl' }

// Bấm vào vùng nền tối thì đóng popup.
// Nhưng KHÔNG đóng khi bấm vào thanh cuộn: thanh cuộn nằm ngoài clientWidth của khung nền.
function onBackdropMouseDown(event: MouseEvent) {
  if (!props.closeOnBackdrop) return
  const backdrop = event.currentTarget as HTMLElement
  if (event.clientX >= backdrop.clientWidth) return
  emit('close')
}
</script>

<template>
  <!-- Teleport: đưa popup ra thẳng thẻ <body> để không bị các thẻ cha che mất -->
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 flex items-start justify-center overflow-y-auto bg-slate-900/55 p-2 sm:items-center sm:p-4"
      :style="{ zIndex: zIndex }"
      @mousedown.self="onBackdropMouseDown"
    >
      <div role="dialog" class="relative my-auto w-full overflow-hidden rounded-xl bg-white shadow-2xl" :class="WIDTH_CLASS[width]">
        <slot />
      </div>
    </div>
  </Teleport>
</template>

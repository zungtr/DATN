<script setup lang="ts">
// LOGO: dùng file frontend/public/logo.png. Nếu không có file đó thì vẽ 1 biểu tượng tạm bằng SVG.
import { ref } from 'vue'

withDefaults(defineProps<{ size?: number }>(), { size: 56 })
const imageMissing = ref(false)
</script>

<template>
  <img
    v-if="!imageMissing"
    src="/logo.png"
    alt="Logo trường"
    class="block object-contain"
    :style="{ height: size + 'px', width: 'auto' }"
    @error="imageMissing = true"
  />
  <svg v-else :width="size * 0.82" :height="size" viewBox="0 0 82 100" class="block shrink-0">
    <rect x="1" y="1" width="80" height="98" rx="4" fill="#a51d2d" />
    <rect x="7" y="7" width="68" height="62" rx="2" fill="#fff" />
    <path d="M22 40l12 12 26-28" fill="none" stroke="#a51d2d" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" />
    <text x="41" y="88" text-anchor="middle" font-family="Arial, sans-serif" font-size="14" font-weight="700" fill="#ffd54a">HUST</text>
  </svg>
</template>

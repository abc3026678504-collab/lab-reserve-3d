<script setup lang="ts">
defineProps<{ page: number; pages: number; total: number }>()
defineEmits<{ change: [page: number] }>()
</script>
<template>
  <nav class="pages" aria-label="列表分页">
    <span>共 {{ total }} 条 · 第 {{ page }} / {{ Math.max(1, pages) }} 页</span>
    <button class="btn btn--sm" :disabled="page <= 1" @click="$emit('change', page - 1)">上一页</button>
    <button class="btn btn--sm" :disabled="page >= pages" @click="$emit('change', page + 1)">
      下一页
    </button>
  </nav>
</template>
<style scoped>
.pages {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 10px;
  padding: 12px;
  color: var(--c-text-2);
  font-size: 13px;
}
</style>

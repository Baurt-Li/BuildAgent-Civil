<script setup lang="ts">
import { computed } from 'vue'
import DOMPurify from 'dompurify'
import { marked } from 'marked'

import type { Message } from '@/types'

const props = defineProps<{ message: Message }>()

// 渲染 Markdown 并做 XSS 消毒
const html = computed(() => {
  const raw = marked.parse(props.message.content, { async: false }) as string
  return DOMPurify.sanitize(raw)
})
</script>

<template>
  <div class="msg" :class="message.role">
    <div class="bubble" v-html="html"></div>
  </div>
</template>

<style scoped>
.msg {
  display: flex;
  margin-bottom: 16px;
}

.msg.user {
  justify-content: flex-end;
}

.bubble {
  max-width: 720px;
  padding: 12px 16px;
  border-radius: var(--radius-md);
  font-size: 15px;
  line-height: 1.5;
  letter-spacing: -0.2px;
  word-break: break-word;
}

/* 用户：蓝色气泡 */
.msg.user .bubble {
  background: var(--accent);
  color: var(--white);
}

/* 助手：浅灰卡片，无边框 */
.msg.assistant .bubble {
  background: var(--bg-light);
  color: var(--text-primary);
}

/* Markdown 内容排版 */
.bubble :deep(p) {
  margin: 6px 0;
}

.bubble :deep(h1),
.bubble :deep(h2),
.bubble :deep(h3),
.bubble :deep(h4) {
  margin: 12px 0 6px;
  font-weight: 600;
  line-height: 1.2;
}

.bubble :deep(ul),
.bubble :deep(ol) {
  margin: 6px 0;
  padding-left: 20px;
}

.bubble :deep(li) {
  margin: 3px 0;
}

.bubble :deep(code) {
  font-family: 'SF Mono', ui-monospace, Menlo, monospace;
  font-size: 13px;
  background: rgba(0, 0, 0, 0.06);
  padding: 1px 5px;
  border-radius: 4px;
}

.msg.user .bubble :deep(code) {
  background: rgba(255, 255, 255, 0.2);
}

.bubble :deep(strong) {
  font-weight: 600;
}
</style>

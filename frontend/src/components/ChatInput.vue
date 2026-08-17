<script setup lang="ts">
import { ref } from 'vue'

import { useChatStore } from '@/stores/chat'

const store = useChatStore()
const text = ref('')

function submit() {
  if (!text.value.trim() || store.streaming) return
  store.sendMessage(text.value)
  text.value = ''
}
</script>

<template>
  <div class="input-bar">
    <div class="input-wrap">
      <textarea
        v-model="text"
        rows="1"
        placeholder="输入建筑问题，如：长 10m 宽 5m 深 2m 的基坑土方量是多少？"
        @keydown.enter.exact.prevent="submit"
      ></textarea>
      <button class="send" :disabled="store.streaming || !text.trim()" @click="submit">
        发送
      </button>
    </div>
  </div>
</template>

<style scoped>
.input-bar {
  padding: 16px 24px 24px;
  background: var(--white);
}

.input-wrap {
  max-width: 980px;
  margin: 0 auto;
  display: flex;
  align-items: flex-end;
  gap: 10px;
  padding: 10px 12px;
  background: var(--bg-light);
  border: 3px solid rgba(0, 0, 0, 0.04);
  border-radius: 11px;
}

textarea {
  flex: 1;
  border: none;
  background: transparent;
  resize: none;
  font-family: var(--font-text);
  font-size: 17px;
  line-height: 1.4;
  letter-spacing: -0.2px;
  color: var(--text-primary);
  outline: none;
}

textarea::placeholder {
  color: var(--text-tertiary);
}

.send {
  flex-shrink: 0;
  padding: 8px 15px;
  background: var(--accent);
  color: var(--white);
  font-size: 15px;
  border-radius: var(--radius-pill);
  transition: opacity 0.2s ease;
}

.send:hover:not(:disabled) {
  opacity: 0.88;
}

.send:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>

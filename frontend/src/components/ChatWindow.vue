<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'

import ChatInput from '@/components/ChatInput.vue'
import MessageBubble from '@/components/MessageBubble.vue'
import TracePanel from '@/components/TracePanel.vue'
import { useChatStore } from '@/stores/chat'

const store = useChatStore()
const scroller = ref<HTMLElement | null>(null)

watch(
  () => store.messages.length + store.trace.length,
  async () => {
    await nextTick()
    scroller.value?.scrollTo({ top: scroller.value.scrollHeight, behavior: 'smooth' })
  },
)
</script>

<template>
  <main class="chat">
    <div ref="scroller" class="messages">
      <div v-if="!store.messages.length" class="empty">
        <h1>建工智脑</h1>
        <p>输入工程量、造价、进度、安全质量、材料或规范问题开始对话</p>
        <div class="suggestions">
          <span>“长 10m 宽 5m 深 2m 的基坑土方量是多少？”</span>
          <span>“C30 混凝土柱 500 方造价大概多少？”</span>
          <span>“高层住宅抗震设防有哪些要求？”</span>
        </div>
      </div>

      <MessageBubble v-for="m in store.messages" :key="m.id" :message="m" />

      <!-- 运行过程百叶窗：流式期间展示 -->
      <TracePanel v-if="store.streaming || store.trace.length" />

      <div v-if="store.streaming" class="streaming">
        <span class="spinner"></span>
        <span>{{ store.currentStep }}</span>
      </div>
    </div>

    <ChatInput />
  </main>
</template>

<style scoped>
.chat {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  background: var(--white);
}

.messages {
  flex: 1;
  overflow-y: auto;
  padding: 32px 24px;
}

.empty {
  max-width: 560px;
  margin: 15vh auto 0;
  text-align: center;
}

.empty h1 {
  font-family: var(--font-display);
  font-size: 40px;
  font-weight: 600;
  line-height: 1.1;
  letter-spacing: -0.2px;
  color: var(--text-primary);
}

.empty p {
  margin-top: 12px;
  font-size: 17px;
  color: var(--text-secondary);
}

.suggestions {
  margin-top: 24px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.suggestions span {
  font-size: 13px;
  color: var(--text-tertiary);
  background: var(--bg-light);
  padding: 10px 14px;
  border-radius: var(--radius-sm);
}

.streaming {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 16px 0;
  font-size: 13px;
  color: var(--text-tertiary);
}

.spinner {
  width: 12px;
  height: 12px;
  border: 2px solid var(--accent);
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>

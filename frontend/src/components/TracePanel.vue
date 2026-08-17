<script setup lang="ts">
import { useChatStore } from '@/stores/chat'
import type { TraceEntry } from '@/types'

const store = useChatStore()

const KIND_ICON: Record<TraceEntry['kind'], string> = {
  intent: '🎯',
  agent: '🤖',
  rag: '📚',
  synthesize: '✍️',
}

function toggle(entry: TraceEntry) {
  entry.expanded = !entry.expanded
}

function fmtArgs(args: Record<string, unknown>): string {
  return Object.entries(args)
    .map(([k, v]) => `${k}=${typeof v === 'string' ? `"${v}"` : JSON.stringify(v)}`)
    .join(', ')
}
</script>

<template>
  <div class="trace-panel">
    <div class="trace-header">
      <span>运行过程</span>
      <span v-if="store.streaming" class="live">● 进行中</span>
    </div>

    <div class="trace-list">
      <!-- 每个阶段一条：折叠百叶窗 -->
      <div
        v-for="entry in store.trace"
        :key="entry.id"
        class="blade"
        :class="[`blade-${entry.kind}`, { running: entry.status === 'running' }]"
      >
        <button class="blade-head" @click="toggle(entry)">
          <span class="blade-icon">{{ KIND_ICON[entry.kind] }}</span>
          <span class="blade-label">{{ entry.label }}</span>
          <span v-if="entry.status === 'running'" class="spinner"></span>
          <span v-else class="done">✓</span>
          <span class="chevron" :class="{ open: entry.expanded }">▾</span>
        </button>

        <div v-if="entry.expanded" class="blade-body">
          <p v-if="entry.summary" class="summary">{{ entry.summary }}</p>

          <!-- Agent 的工具调用子项 -->
          <div v-if="entry.kind === 'agent' && entry.tools.length" class="tools">
            <div v-for="(t, i) in entry.tools" :key="i" class="tool-item">
              <div class="tool-line">
                <span class="tool-status" :class="t.status">
                  {{ t.status === 'running' ? '⏳' : '✓' }}
                </span>
                <code class="tool-name">{{ t.tool }}</code>
                <span class="tool-args">({{ fmtArgs(t.args) }})</span>
              </div>
              <p v-if="t.status === 'done' && t.result" class="tool-result">
                {{ t.result.slice(0, 120) }}<template v-if="t.result.length > 120">…</template>
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Apple 极简：浅灰卡片，无边框，柔和圆角 */
.trace-panel {
  max-width: 720px;
  margin: 4px 0 16px;
}

.trace-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-tertiary);
  letter-spacing: -0.12px;
  margin-bottom: 8px;
}

.live {
  color: var(--link-dark);
  font-weight: 400;
}

.trace-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.blade {
  background: var(--bg-light);
  border-radius: var(--radius-md);
  overflow: hidden;
}

.blade-head {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  letter-spacing: -0.2px;
  text-align: left;
}

.blade-head:hover {
  background: rgba(0, 0, 0, 0.03);
}

.blade-icon {
  font-size: 14px;
}

.blade-label {
  flex: 1;
}

.spinner {
  width: 10px;
  height: 10px;
  border: 2px solid var(--accent);
  border-top-color: transparent;
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

.done {
  color: var(--link);
  font-size: 12px;
}

.chevron {
  font-size: 10px;
  color: var(--text-tertiary);
  transition: transform 0.2s ease;
}

.chevron.open {
  transform: rotate(180deg);
}

.blade-body {
  padding: 0 14px 12px;
}

.summary {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
}

.tools {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.tool-item {
  background: var(--white);
  border-radius: var(--radius-sm);
  padding: 8px 10px;
}

.tool-line {
  display: flex;
  align-items: baseline;
  gap: 6px;
  flex-wrap: wrap;
  font-size: 13px;
}

.tool-status {
  font-size: 11px;
}

.tool-name {
  font-family: 'SF Mono', ui-monospace, Menlo, monospace;
  font-size: 12px;
  font-weight: 600;
  color: var(--link);
}

.tool-args {
  font-size: 12px;
  color: var(--text-tertiary);
}

.tool-result {
  margin-top: 4px;
  font-size: 12px;
  color: var(--text-secondary);
  line-height: 1.5;
  word-break: break-all;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}
</style>

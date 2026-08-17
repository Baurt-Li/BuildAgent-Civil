<script setup lang="ts">
import { useChatStore } from '@/stores/chat'

const store = useChatStore()
</script>

<template>
  <aside class="sidebar">
    <h2 class="sidebar-title">子 Agent</h2>
    <p class="sidebar-sub">LangGraph 编排 · 多智能体协作</p>

    <div class="agent-list">
      <div v-for="a in store.agents" :key="a.key" class="agent-card">
        <div class="agent-head">
          <span class="agent-dot" :class="`dot-${a.key}`"></span>
          <span class="agent-name">{{ a.name }}</span>
        </div>
        <p class="agent-desc">{{ a.description }}</p>
        <div class="agent-tags">
          <span v-for="c in a.capabilities" :key="c" class="tag">{{ c }}</span>
        </div>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  width: 280px;
  flex-shrink: 0;
  padding: 28px 20px;
  overflow-y: auto;
  background: var(--bg-light);
  border-right: 1px solid rgba(0, 0, 0, 0.04);
}

.sidebar-title {
  font-family: var(--font-display);
  font-size: 21px;
  font-weight: 600;
  letter-spacing: -0.2px;
  color: var(--text-primary);
}

.sidebar-sub {
  margin-top: 4px;
  margin-bottom: 20px;
  font-size: 12px;
  color: var(--text-tertiary);
  letter-spacing: -0.12px;
}

.agent-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.agent-card {
  background: var(--white);
  border-radius: var(--radius-md);
  padding: 16px;
  box-shadow: var(--shadow-card);
}

.agent-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.agent-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent);
}

.dot-spec {
  background: var(--link-dark);
}

.agent-name {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
}

.agent-desc {
  margin-top: 6px;
  font-size: 13px;
  line-height: 1.4;
  color: var(--text-secondary);
}

.agent-tags {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag {
  font-size: 11px;
  color: var(--link);
  background: var(--bg-light);
  padding: 3px 8px;
  border-radius: var(--radius-pill);
  letter-spacing: -0.08px;
}
</style>

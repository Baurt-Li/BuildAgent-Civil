<script setup lang="ts">
import { onMounted } from 'vue'

import AgentSidebar from '@/components/AgentSidebar.vue'
import ChatWindow from '@/components/ChatWindow.vue'
import { useChatStore } from '@/stores/chat'

const store = useChatStore()

onMounted(() => {
  store.loadAgents()
})
</script>

<template>
  <div class="app">
    <nav class="nav">
      <div class="nav-inner">
        <span class="nav-logo">🏗</span>
        <span class="nav-title">建工智脑</span>
        <span class="nav-sub">BuildAgent · 建筑工程多智能体</span>
      </div>
    </nav>
    <div class="body">
      <AgentSidebar />
      <ChatWindow />
    </div>
  </div>
</template>

<style scoped>
.app {
  display: flex;
  flex-direction: column;
  height: 100%;
}

/* Apple 玻璃导航：translucent dark + blur，非不透明 */
.nav {
  position: sticky;
  top: 0;
  z-index: 10;
  height: 48px;
  background: rgba(0, 0, 0, 0.8);
  backdrop-filter: saturate(180%) blur(20px);
  -webkit-backdrop-filter: saturate(180%) blur(20px);
}

.nav-inner {
  max-width: 1200px;
  height: 100%;
  margin: 0 auto;
  padding: 0 20px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.nav-logo {
  font-size: 20px;
}

.nav-title {
  color: #ffffff;
  font-size: 14px;
  font-weight: 600;
  letter-spacing: -0.2px;
}

.nav-sub {
  color: rgba(255, 255, 255, 0.64);
  font-size: 12px;
  letter-spacing: -0.12px;
}

.body {
  flex: 1;
  display: flex;
  min-height: 0;
}
</style>

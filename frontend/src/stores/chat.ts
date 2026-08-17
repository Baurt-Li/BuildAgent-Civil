import { defineStore } from 'pinia'

import { fetchAgents, streamChat } from '@/api/chat'
import type { AgentInfo, Message, ToolCall, TraceEntry } from '@/types'

let seq = 0
const nextId = () => `msg-${++seq}-${Date.now()}`

let traceSeq = 0

export const useChatStore = defineStore('chat', {
  state: () => ({
    messages: [] as Message[],
    agents: [] as AgentInfo[],
    sessionId: null as string | null,
    streaming: false,
    currentStep: '',
    trace: [] as TraceEntry[],
  }),

  actions: {
    async loadAgents() {
      try {
        this.agents = await fetchAgents()
      } catch (err) {
        console.error(err)
      }
    },

    /** 根据后端 trace 事件增量更新百叶窗面板。 */
    handleTrace(ev: Record<string, unknown>) {
      const type = ev.type as string
      const push = (entry: TraceEntry) => this.trace.push(entry)

      switch (type) {
        case 'intent': {
          const intents = (ev.intents as string[]) ?? []
          const summary =
            intents.length > 0 ? `识别到意图：${intents.join('、')}` : (ev.summary as string)
          push({ id: ++traceSeq, kind: 'intent', label: '意图识别', status: 'done', summary, tools: [], expanded: true })
          break
        }
        case 'agent_start': {
          push({
            id: ++traceSeq,
            kind: 'agent',
            label: ev.agent as string,
            status: 'running',
            summary: (ev.summary as string) || undefined,
            tools: [],
            expanded: true,
          })
          break
        }
        case 'tool_call': {
          const agent = ev.agent as string
          const entry = [...this.trace].reverse().find((t) => t.kind === 'agent' && t.label === agent)
          if (!entry) break
          const tool = ev.tool as string
          const status = ev.status as 'running' | 'done'
          if (status === 'running') {
            entry.tools.push({ tool, args: (ev.args as Record<string, unknown>) ?? {}, status: 'running' })
          } else {
            const last = [...entry.tools].reverse().find((t) => t.tool === tool)
            if (last) {
              last.status = 'done'
              last.result = (ev.result as string) || ''
            }
          }
          break
        }
        case 'agent_end': {
          const agent = ev.agent as string
          const entry = [...this.trace].reverse().find((t) => t.kind === 'agent' && t.label === agent)
          if (entry) entry.status = 'done'
          break
        }
        case 'rag_start': {
          push({ id: ++traceSeq, kind: 'rag', label: '规范检索（A2A → RAG）', status: 'running', summary: `检索：${ev.query ?? ''}`, tools: [], expanded: true })
          break
        }
        case 'rag_end': {
          const entry = [...this.trace].reverse().find((t) => t.kind === 'rag')
          if (entry) entry.status = 'done'
          break
        }
        case 'synthesize': {
          push({ id: ++traceSeq, kind: 'synthesize', label: '汇总生成', status: 'done', summary: (ev.summary as string) || undefined, tools: [], expanded: true })
          break
        }
      }
    },

    async sendMessage(text: string) {
      const content = text.trim()
      if (!content || this.streaming) return

      this.messages.push({ id: nextId(), role: 'user', content })
      this.streaming = true
      this.currentStep = '正在分析意图…'
      this.trace = [] // 新一轮对话，清空上次运行过程
      traceSeq = 0

      let gotAnswer = false
      try {
        for await (const evt of streamChat(content, this.sessionId)) {
          if (evt.event === 'step') {
            const payload = JSON.parse(evt.data)
            this.currentStep = payload.step ?? this.currentStep
          } else if (evt.event === 'trace') {
            try {
              this.handleTrace(JSON.parse(evt.data))
            } catch {
              /* 忽略解析失败的单条 trace */
            }
          } else if (evt.event === 'final') {
            const payload = JSON.parse(evt.data)
            const answer: string = payload.answer ?? ''
            if (answer) {
              this.messages.push({ id: nextId(), role: 'assistant', content: answer })
              gotAnswer = true
            }
          } else if (evt.event === 'done') {
            const payload = JSON.parse(evt.data)
            this.sessionId = payload.session_id ?? this.sessionId
          }
        }
        // 兜底：流正常结束却始终没有收到 final，提示重试
        if (!gotAnswer) {
          this.messages.push({
            id: nextId(),
            role: 'assistant',
            content: '抱歉，本次没有收到有效回复。请重试或换一种问法。',
          })
        }
      } catch (err) {
        const msg = err instanceof Error ? err.message : '未知错误'
        this.messages.push({ id: nextId(), role: 'assistant', content: `处理出错：${msg}` })
      } finally {
        this.streaming = false
        this.currentStep = ''
      }
    },
  },
})

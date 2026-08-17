export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
}

export interface AgentInfo {
  key: string
  name: string
  description: string
  capabilities: string[]
}

export interface SSEEvent {
  event: string
  data: string
}

/** 一次工具调用的 trace 记录 */
export interface ToolCall {
  tool: string
  args: Record<string, unknown>
  result?: string
  status: 'running' | 'done'
}

/** 百叶窗面板里的一条运行过程 */
export interface TraceEntry {
  id: number
  kind: 'intent' | 'agent' | 'rag' | 'synthesize'
  label: string
  status: 'running' | 'done'
  summary?: string
  tools: ToolCall[]
  expanded: boolean
}

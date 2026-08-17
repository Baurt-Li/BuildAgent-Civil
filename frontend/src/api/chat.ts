import type { AgentInfo, SSEEvent } from '@/types'

/** 解析单个 SSE 事件块（以空行分隔）。兼容 \r\n 行尾。 */
function parseSSE(raw: string): SSEEvent | null {
  let event = 'message'
  let data = ''
  for (const line of raw.split('\n')) {
    const l = line.endsWith('\r') ? line.slice(0, -1) : line
    if (l.startsWith('event:')) event = l.slice(6).trim()
    else if (l.startsWith('data:')) data += l.slice(5).trim()
  }
  if (!data) return null
  return { event, data }
}

/**
 * 流式对话。后端 /api/chat 返回 text/event-stream。
 * 兼容 \r\n 与 \n 两种事件分隔符（不同代理/服务器可能不同）。
 */
export async function* streamChat(
  message: string,
  sessionId: string | null,
): AsyncGenerator<SSEEvent> {
  const resp = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  })

  if (!resp.ok || !resp.body) {
    throw new Error(`请求失败 (${resp.status})`)
  }

  const reader = resp.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    // 统一 \r\n -> \n 后按空行切分事件
    const normalized = buffer.replace(/\r\n/g, '\n')
    const parts = normalized.split('\n\n')
    buffer = parts.pop() ?? ''
    for (const part of parts) {
      const evt = parseSSE(part)
      if (evt) yield evt
    }
  }

  // 收尾：处理 buffer 中可能残留的最后一个事件
  if (buffer.trim()) {
    const evt = parseSSE(buffer)
    if (evt) yield evt
  }
}

/** 拉取子 Agent 列表。 */
export async function fetchAgents(): Promise<AgentInfo[]> {
  const resp = await fetch('/api/agents')
  if (!resp.ok) throw new Error('加载 Agent 列表失败')
  const data = await resp.json()
  return data.agents as AgentInfo[]
}

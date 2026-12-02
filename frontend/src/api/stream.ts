// SSE 流式对话

import type { ChatRequest } from '@/models/defination'
import { getToken } from '@/utils/auth'

type AgentStreamEvent =
    | { type: 'status'; message: string }
    | { type: 'tool_start'; name: string; label: string }
    | { type: 'tool_end'; name: string; label: string; preview: string }
    | { type: 'token'; content: string }
    | { type: 'done' }
    | { type: 'error'; message: string }

export async function streamApi(data: ChatRequest, onEvent: (event: AgentStreamEvent) => void) {
    const token = getToken()
    const res = await fetch('/api/agent/stream', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Accept: 'text/event-stream',
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify(data),
    })
    if (res.status === 401) {
        throw new Error('登录已经失效, 请重新登录')
    }
    if (!res.ok || !res.body) {
        throw new Error('接口请求失败')
    }
    const type = res.headers.get('content-type') || ''
    // 如果拦截结果是普通json就不能安装
    if (!type.includes('text/event-stream')) {
        const payload = await res.json().catch(() => null)
        throw new Error(payload?.message || '接口返回异常')
    }

    // 直接读响应体
    const reader = res.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''
    try {
        while (true) {
            const { done, value } = await reader.read()
            // 在这里不能根据HTTP结束进行判断 要一直到业务结束
            if (done) throw new Error('响应中断')
            buffer += decoder.decode(value, { stream: true })
            const chunks = buffer.split('\n\n')
            buffer = chunks.pop() ?? ""
            for (const chunk of chunks) {
                const line = chunk
                    .split('\n')
                    .map((item) => item.trim())
                    .find((item) => item.startsWith('data:'))
                if (!line) continue
                const raw = line.slice(5).trim()
                if (!raw) continue
                // 完整帧到达此处
                const event = JSON.parse(raw)
                // 这里调用回调
                onEvent(event)
                if (event.type === 'done' || event.type === 'error') return
            }
        }
    } finally {
        try {
            await reader.cancel()
        } finally {
            reader.releaseLock()
        }
    }
}

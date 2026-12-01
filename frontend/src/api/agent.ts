import type { ChatRequest, ChatResult } from '@/models/defination'
import service from '@/utils/request'

export function chatApi(data: ChatRequest) {
    return service<ChatResult, ChatResult, ChatRequest>({
        url: '/api/agent/replies',
        method: 'post',
        data,
        timeout: 60000,
    })
}

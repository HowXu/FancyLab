import type { UploadFileResult } from "@/models/defination"
import service from "@/utils/request"


export function uploadFileApi(file: File) {
    const formData = new FormData()
    formData.append('file', file)
    return service<UploadFileResult, UploadFileResult, FormData>({
        url: '/api/files/upload',
        method: 'POST',
        data: formData
    })
}

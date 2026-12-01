import type {
    EmptyResult,
    LabCreateRequest,
    LabInfoResult,
    LabPageListRequest,
    LabPageListResponse,
    LabUpdateRequest,
} from '@/models/defination'
import service from '@/utils/request'

export function getLabPageListApi(params: LabPageListRequest) {
    return service<LabPageListResponse, LabPageListResponse, LabPageListRequest>({
        url: '/api/labs',
        method: 'GET',
        params,
    })
}

export function getLabApi(labId: number) {
    return service<LabInfoResult, LabInfoResult>({
        url: `/api/labs/${labId}`,
        method: 'get',
    })
}
export function createLabApi(data: LabCreateRequest) {
    return service<LabInfoResult, LabInfoResult, LabCreateRequest>({
        url: '/api/labs',
        method: 'post',
        data,
    })
}

export function updateLabApi(labId: number, data: LabUpdateRequest) {
    return service<LabInfoResult, LabInfoResult, LabUpdateRequest>({
        url: `/api/labs/${labId}`,
        method: 'PUT',
        data,
    })
}

export function deleteLabApi(labId: number) {
    return service<EmptyResult, EmptyResult>({
        url: `/api/labs/${labId}`,
        method: 'DELETE',
    })
}

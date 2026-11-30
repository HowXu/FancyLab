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
        url: '/api/lab/list',
        method: 'GET',
        params,
    })
}

export function getLabApi(labId: number) {
    return service<LabInfoResult, LabInfoResult>({
        url: `/api/lab/${labId}`,
        method: 'get',
    })
}
export function createLabApi(data: LabCreateRequest) {
    return service<LabInfoResult, LabInfoResult, LabCreateRequest>({
        url: '/api/lab/create',
        method: 'post',
        data,
    })
}

export function updateLabApi(labId: number, data: LabUpdateRequest) {
    return service<LabInfoResult, LabInfoResult, LabUpdateRequest>({
        url: `/api/lab/update/${labId}`,
        method: 'PUT',
        data,
    })
}

export function deleteLabApi(labId: number) {
    return service<EmptyResult, EmptyResult>({
        url: `/api/lab/delete/${labId}`,
        method: 'DELETE',
    })
}

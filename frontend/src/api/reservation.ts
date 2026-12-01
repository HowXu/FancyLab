import type {
    AuditReservationRequest,
    EmptyResult,
    ReservationCreateRequest,
    ReservationPageListRequest,
    ReservationPageListResponse,
} from '@/models/defination'
import service from '@/utils/request'

export function createReservationApi(data: ReservationCreateRequest) {
    return service<EmptyResult, EmptyResult>({
        url: '/api/reservations',
        method: 'post',
        data,
    })
}

export function getReservationPageListApi(params: ReservationPageListRequest) {
    return service<
        ReservationPageListResponse,
        ReservationPageListResponse,
        ReservationPageListRequest
    >({
        url: '/api/reservations',
        method: 'GET',
        params,
    })
}

export function cancelReservationApi(id: number) {
    return service<EmptyResult, EmptyResult>({
        url: `/api/reservations/${id}/cancellation`,
        method: 'PUT',
    })
}

export function auditReservationApi(id: number, req: AuditReservationRequest) {
    return service<EmptyResult, EmptyResult>({
        url: `/api/reservations/${id}/review`,
        method: 'PUT',
        data: req,
    })
}

import type { EmptyResult, ReservationCreateRequest } from '@/models/defination'
import service from '@/utils/request'

export function createReservationApi(data: ReservationCreateRequest) {
    return service<EmptyResult, EmptyResult>({
        url: '/api/reservation',
        method: 'post',
        data,
    })
}

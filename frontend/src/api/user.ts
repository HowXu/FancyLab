import type { EmptyResult, UpdatePasswordRequest, UpdateUserInfoRequest, UserInfoResult } from '@/models/defination'
import request from '@/utils/request'

export function getUserInfoApi() {
    return request<UserInfoResult, UserInfoResult>({
        url: '/api/me/info',
        method: 'get'
    })
}


export function updateUserInfoApi(data: UpdateUserInfoRequest) {
    return request<UserInfoResult, UserInfoResult, UpdateUserInfoRequest>({
        url: '/api/me/update',
        method: 'put',
        data: data
    })
}

export function updatePasswordApi(data: UpdatePasswordRequest) {
    return request<EmptyResult, EmptyResult, UpdatePasswordRequest>({
        url: '/api/me/password',
        method: 'POST',
        data: data
    })
}

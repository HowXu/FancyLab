import type { AdminCreateUserRequest, AdminUserUpdateRequest, EmptyResult, UserInfoResult, UserPageListRequest, UserPageListResponse } from "@/models/defination";
import service from "@/utils/request";


export function getUserPageListApi(param: UserPageListRequest) {
    return service<UserPageListResponse, UserPageListResponse, UserPageListRequest>({
        url: '/api/users',
        method: 'GET',
        params: param
    })
}
/**
 * 新增用户
 */
export function createUserApi(data: AdminCreateUserRequest) {
    return service<UserInfoResult, UserInfoResult, AdminCreateUserRequest>({
        url: '/api/users',
        method: 'post',
        data
    })
}

/**
 * 修改用户
 */
export function updateUserApi(userId: number, data: AdminUserUpdateRequest) {
    return service<UserInfoResult, UserInfoResult, AdminUserUpdateRequest>({
        url: `/api/users/${userId}`,
        method: 'put',
        data
    })
}

/**
 * 删除用户
 */
export function deleteUserApi(userId: number) {
    return service<EmptyResult,EmptyResult>({
        url: `/api/users/${userId}`,
        method: 'delete'
    })
}


import type { UserPageListRequest, UserPageListResponse } from "@/models/defination";
import service from "@/utils/request";


export function getUserPageListApi(param: UserPageListRequest) {
    return service<UserPageListResponse, UserPageListResponse, UserPageListRequest>({
        url: '/api/admin/list',
        method: 'GET',
        params: param
    })
}

import type { LoginData, LoginResult, RegisterData, EmptyResult } from "@/models/defination";
import request from "@/utils/request";

export function loginApi(data: LoginData) {
    return request<LoginResult, LoginResult, LoginData>({
        url: '/api/sessions',
        method: 'POST',
        data: data
    })
}

export function registerApi(data: RegisterData) {
    return request<EmptyResult, EmptyResult, RegisterData>({
        url: '/api/registrations',
        method: 'POST',
        data: data
    })
}


export interface UserInfo {
    id: number
    username: string
    name: string
    role: 'student' | 'admin'
    status: 0 | 1
    phone: string | null
    email: string | null
    avatar: string | null
}

export interface AccountSessionData {
    token: string
    user: UserInfo
}

export interface LoginData {
    username: string
    password: string
}

export interface LoginResult {
    code: number
    message: string
    data: AccountSessionData | null
}

export interface RegisterData {
    username: string
    password: string
    name: string
}


export interface EmptyResult {
    code: number
    message: string
    data: null
}

export interface UserInfoResult {
    code: number
    message: string
    data: UserInfo | null
}

export interface UpdateUserInfoRequest {
    name?: string | null
    email?: string | null
    phone?: string | null
    avatar?: string | null
}

export interface UploadFileResult {
    code: number
    message: string
    data: FileReturn | null
}

export interface FileReturn {
    original_name: string
    disk_name: string
    size: number | null
    url: string
}

export interface UpdatePasswordRequest {
    old_password: string
    new_password: string
}

export interface UserPageListRequest {
    page?: number,
    page_size?: number,
    keywords?: string
}

export interface UserPageListResponse {
    code: number
    message: string
    data?: {
        list: UserInfo[]
        total: number
    }
}

export interface AdminCreateUserRequest extends UpdateUserInfoRequest {
    username: string
    password: string
    role?: UserInfo['role']
    status?: UserInfo['status']
}

export interface AdminUserUpdateRequest extends UpdateUserInfoRequest {
    role: UserInfo['role']
    status: UserInfo['status']
}

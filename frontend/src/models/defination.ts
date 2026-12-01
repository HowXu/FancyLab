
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

export type LabStatus = 0 | 1 // 0：关闭，1：开放

export interface LabInfo {
    id: number
    name: string
    location: string | null
    capacity: number
    open_time: string | null
    close_time: string | null
    description: string | null
    img: string | null
    status: LabStatus
}

export interface LabPageListRequest {
    status?: LabStatus
    page?: number
    page_size?: number
    keywords?: string
}

export interface LabPageListResponse {
    code: number
    message: string
    data: { list: LabInfo[]; total: number } | null
}

export interface LabCreateRequest {
    name: string
    location?: string | null
    capacity?: number
    open_time?: string | null
    close_time?: string | null
    description?: string | null
    img?: string | null
    status?: LabStatus
}

export interface LabUpdateRequest {
    name?: string | null
    location?: string | null
    capacity?: number | null
    open_time?: string | null
    close_time?: string | null
    description?: string | null
    img?: string | null
    status?: LabStatus | null
}

export interface LabIdParams {
    lab_id: number
}

export interface LabInfoResult {
    code: number
    message: string
    data: LabInfo | null
}

export interface EquipmentInfo {
    id: number
    lab_id: number
    lab_name: string | null
    name: string
    description: string | null
    img: string | null
    spec: string | null
    quantity: number
    status: 0 | 1
}

export interface EquipmentPageListRequest {
    page?: number
    page_size?: number
    keywords?: string
    lab_id?: number
}

export interface EquipmentPageListResponse {
    code: number
    message: string
    data: { list: EquipmentInfo[]; total: number } | null
}

export interface EquipmentCreateRequest {
    lab_id: number
    name: string
    description?: string | null
    img?: string | null
    spec?: string | null
    quantity?: number
    status?: EquipmentInfo['status']
}

export interface EquipmentUpdateRequest {
    lab_id?: number | null
    name?: string | null
    description?: string | null
    img?: string | null
    spec?: string | null
    quantity?: number | null
    status?: EquipmentInfo['status'] | null
}

export interface EquipmentInfoResult {
    code: number
    message: string
    data: EquipmentInfo | null
}

export type ReservationStatus = 0 | 1 | 2 | 3 // 0：待审核，1：已通过，2：已拒绝，3：已取消

export interface ReservationCreateRequest {
    lab_id: number
    equipment_id?: number | null
    date: string // YYYY-MM-DD
    start_time: string // HH:mm
    end_time: string // HH:mm
    remark?: string | null
}

export interface ReservationInfo {
    id: number
    user_id: number
    user_name: string | null
    lab_id: number
    lab_name: string | null
    equipment_id: number | null
    equipment_name: string | null
    type: string | null
    date: string
    start_time: string
    end_time: string
    remark: string | null
    status: ReservationStatus
}

export interface ReservationPageListRequest {
    page?: number
    page_size?: number
    status?: ReservationStatus
}

export interface ReservationPageListResponse {
    code: number
    message: string
    data: { list: ReservationInfo[]; total: number } | null
}

export interface AuditReservationRequest {
    status: 1 | 2
}

export interface ChatMessage {
    role: 'user' | 'assistant'
    content: string
}

export interface ChatRequest {
    messages: ChatMessage[]
}

export interface ChatResult {
    code: number
    message: string
    data: (ChatMessage & { role: 'assistant' }) | null
}

import type {
    EmptyResult,
    EquipmentCreateRequest,
    EquipmentInfoResult,
    EquipmentPageListRequest,
    EquipmentPageListResponse,
    EquipmentUpdateRequest,
} from '@/models/defination'
import request from '@/utils/request'

/**
 * 分页模糊查询列表
 */
export function getEquipmentPageList(params: EquipmentPageListRequest) {
    return request<EquipmentPageListResponse, EquipmentPageListResponse, EquipmentPageListRequest>({
        url: '/api/equipment/list',
        method: 'get',
        params,
    })
}

/**
 * 新增
 */
export function createEquipmentApi(data: EquipmentCreateRequest) {
    return request<EquipmentInfoResult, EquipmentInfoResult, EquipmentCreateRequest>({
        url: '/api/equipment/create',
        method: 'post',
        data,
    })
}

/**
 * 修改
 */
export function updateEquipmentApi(equipmentId: number, data: EquipmentUpdateRequest) {
    return request<EquipmentInfoResult, EquipmentInfoResult, EquipmentUpdateRequest>({
        url: `/api/equipment/update/${equipmentId}`,
        method: 'put',
        data,
    })
}

/**
 * 删除
 */
export function deleteEquipmentApi(equipmentId: number) {
    return request<EmptyResult, EmptyResult>({
        url: `/api/equipment/${equipmentId}`,
        method: 'delete',
    })
}

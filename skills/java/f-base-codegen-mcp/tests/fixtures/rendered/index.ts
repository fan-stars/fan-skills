import request from '@/config/axios'
import type { Dayjs } from 'dayjs';

/** 明细信息 */
export interface Item {
          id: number; // 编号
          title: string; // 标题
          orderId: number; // 订单编号
}

/** 地址信息 */
export interface Address {
          id: number; // 编号
          title: string; // 标题
          orderId: number; // 订单编号
}

/** 订单信息 */
export interface Order {
          id: number; // 编号
          name: string; // 名称
          status: number; // 状态
          remark: string; // 备注
          createTime: string | Dayjs; // 创建时间
  }

// 订单 API
export const OrderApi = {
  // 查询订单分页
  getOrderPage: async (params: any) => {
    return await request.get({ url: `/demo/order/page`, params })
  },

  // 查询订单详情
  getOrder: async (id: number) => {
    return await request.get({ url: `/demo/order/get?id=` + id })
  },

  // 新增订单
  createOrder: async (data: Order) => {
    return await request.post({ url: `/demo/order/create`, data })
  },

  // 修改订单
  updateOrder: async (data: Order) => {
    return await request.put({ url: `/demo/order/update`, data })
  },

  // 删除订单
  deleteOrder: async (id: number) => {
    return await request.delete({ url: `/demo/order/delete?id=` + id })
  },

  /** 批量删除订单 */
  deleteOrderList: async (ids: number[]) => {
    return await request.delete({ url: `/demo/order/delete-list?ids=${ids.join(',')}` })
  },

  // 导出订单 Excel
  exportOrder: async (params) => {
    return await request.download({ url: `/demo/order/export-excel`, params })
  },

  // 下载订单导入模板
  importOrderTemplate: async () => {
    return await request.download({ url: `/demo/order/get-import-template` })
  },

  // 导入订单
  importOrder: async (data: FormData) => {
    return await request.upload({ url: `/demo/order/import`, data })
  },

// ==================== 子表（明细） ====================

  // 获得明细分页
  getItemPage: async (params) => {
    return await request.get({ url: `/demo/order/item/page`, params })
  },
  // 新增明细
  createItem: async (data: Item) => {
    return await request.post({ url: `/demo/order/item/create`, data })
  },

  // 修改明细
  updateItem: async (data: Item) => {
    return await request.put({ url: `/demo/order/item/update`, data })
  },

  // 删除明细
  deleteItem: async (id: number) => {
    return await request.delete({ url: `/demo/order/item/delete?id=` + id })
  },

  /** 批量删除明细 */
  deleteItemList: async (ids: number[]) => {
    return await request.delete({ url: `/demo/order/item/delete-list?ids=${ids.join(',')}` })
  },

  // 获得明细
  getItem: async (id: number) => {
    return await request.get({ url: `/demo/order/item/get?id=` + id })
  },

// ==================== 子表（地址） ====================

  // 获得地址分页
  getAddressPage: async (params) => {
    return await request.get({ url: `/demo/order/address/page`, params })
  },
  // 新增地址
  createAddress: async (data: Address) => {
    return await request.post({ url: `/demo/order/address/create`, data })
  },

  // 修改地址
  updateAddress: async (data: Address) => {
    return await request.put({ url: `/demo/order/address/update`, data })
  },

  // 删除地址
  deleteAddress: async (id: number) => {
    return await request.delete({ url: `/demo/order/address/delete?id=` + id })
  },

  /** 批量删除地址 */
  deleteAddressList: async (ids: number[]) => {
    return await request.delete({ url: `/demo/order/address/delete-list?ids=${ids.join(',')}` })
  },

  // 获得地址
  getAddress: async (id: number) => {
    return await request.get({ url: `/demo/order/address/get?id=` + id })
  }
}

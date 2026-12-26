package cn.fanstars.module.demo.service.order;

import java.util.*;
import jakarta.validation.*;
import cn.fanstars.module.demo.controller.admin.order.vo.*;
import cn.fanstars.module.demo.dal.dataobject.order.DemoOrderDO;
import cn.fanstars.module.demo.dal.dataobject.order.DemoItemDO;
import cn.fanstars.module.demo.dal.dataobject.order.DemoAddressDO;
import cn.fanstars.framework.common.pojo.PageResult;
import cn.fanstars.framework.common.pojo.PageParam;

/**
 * 订单 Service 接口
 *
 * @author fan
 */
public interface DemoOrderService {

    /**
     * 创建订单
     *
     * @param createReqVO 创建信息
     * @return 编号
     */
    Long createOrder(@Valid DemoOrderSaveReqVO createReqVO);

    /**
     * 导入订单
     *
     * @param importList 导入信息
     * @return 导入结果
     */
    DemoOrderImportRespVO importOrderList(List<DemoOrderImportExcelVO> importList);

    /**
     * 更新订单
     *
     * @param updateReqVO 更新信息
     */
    void updateOrder(@Valid DemoOrderSaveReqVO updateReqVO);

    /**
     * 删除订单
     *
     * @param id 编号
     */
    void deleteOrder(Long id);

    /**
    * 批量删除订单
    *
    * @param ids 编号
    */
    void deleteOrderListByIds(List<Long> ids);

    /**
     * 获得订单
     *
     * @param id 编号
     * @return 订单
     */
    DemoOrderDO getOrder(Long id);

    /**
     * 获得订单分页
     *
     * @param pageReqVO 分页查询
     * @return 订单分页
     */
    PageResult<DemoOrderDO> getOrderPage(DemoOrderPageReqVO pageReqVO);

    // ==================== 子表（明细） ====================

    /**
     * 获得明细分页
     *
     * @param pageReqVO 分页查询
     * @param orderId 订单编号
     * @return 明细分页
     */
    PageResult<DemoItemDO> getItemPage(PageParam pageReqVO, Long orderId);

    /**
     * 创建明细
     *
     * @param item 创建信息
     * @return 编号
     */
    Long createItem(@Valid DemoItemDO item);

    /**
     * 更新明细
     *
     * @param item 更新信息
     */
    void updateItem(@Valid DemoItemDO item);

    /**
     * 删除明细
     *
     * @param id 编号
     */
    void deleteItem(Long id);

    /**
    * 批量删除明细
    *
    * @param ids 编号
    */
    void deleteItemListByIds(List<Long> ids);

	/**
	 * 获得明细
	 *
	 * @param id 编号
     * @return 明细
	 */
    DemoItemDO getItem(Long id);

    // ==================== 子表（地址） ====================

    /**
     * 获得地址分页
     *
     * @param pageReqVO 分页查询
     * @param orderId 订单编号
     * @return 地址分页
     */
    PageResult<DemoAddressDO> getAddressPage(PageParam pageReqVO, Long orderId);

    /**
     * 创建地址
     *
     * @param address 创建信息
     * @return 编号
     */
    Long createAddress(@Valid DemoAddressDO address);

    /**
     * 更新地址
     *
     * @param address 更新信息
     */
    void updateAddress(@Valid DemoAddressDO address);

    /**
     * 删除地址
     *
     * @param id 编号
     */
    void deleteAddress(Long id);

    /**
    * 批量删除地址
    *
    * @param ids 编号
    */
    void deleteAddressListByIds(List<Long> ids);

	/**
	 * 获得地址
	 *
	 * @param id 编号
     * @return 地址
	 */
    DemoAddressDO getAddress(Long id);

}

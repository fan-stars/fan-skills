package cn.fanstars.module.demo.service.order;

import cn.hutool.core.collection.CollUtil;
import org.springframework.stereotype.Service;
import jakarta.annotation.Resource;
import org.springframework.validation.annotation.Validated;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;
import java.util.concurrent.atomic.AtomicInteger;
import cn.fanstars.module.demo.controller.admin.order.vo.*;
import cn.fanstars.module.demo.dal.dataobject.order.DemoOrderDO;
import cn.fanstars.module.demo.dal.dataobject.order.DemoItemDO;
import cn.fanstars.module.demo.dal.dataobject.order.DemoAddressDO;
import cn.fanstars.framework.common.pojo.PageResult;
import cn.fanstars.framework.common.pojo.PageParam;
import cn.fanstars.framework.common.util.object.BeanUtils;

import cn.fanstars.module.demo.dal.mysql.order.DemoOrderMapper;
import cn.fanstars.module.demo.dal.mysql.order.DemoItemMapper;
import cn.fanstars.module.demo.dal.mysql.order.DemoAddressMapper;

import static cn.fanstars.framework.common.exception.util.ServiceExceptionUtil.exception;
import static cn.fanstars.framework.common.util.collection.CollectionUtils.convertList;
import static cn.fanstars.framework.common.util.collection.CollectionUtils.diffList;
import static cn.fanstars.module.demo.enums.ErrorCodeConstants.*;

/**
 * 订单 Service 实现类
 *
 * @author fan
 */
@Service
@Validated
public class DemoOrderServiceImpl implements DemoOrderService {

    @Resource
    private DemoOrderMapper orderMapper;
    @Resource
    private DemoItemMapper itemMapper;
    @Resource
    private DemoAddressMapper addressMapper;

    @Override
    public Long createOrder(DemoOrderSaveReqVO createReqVO) {
        DemoOrderDO order = BeanUtils.toBean(createReqVO, DemoOrderDO.class);
        orderMapper.insert(order);

        return order.getId();
    }

    @Override
    @Transactional(rollbackFor = Exception.class) // 添加事务，异常则回滚所有导入
    public DemoOrderImportRespVO importOrderList(List<DemoOrderImportExcelVO> importList) {
        if (CollUtil.isEmpty(importList)) {
            return DemoOrderImportRespVO.builder()
                    .successCount(0).failureCount(0).failureRows(new LinkedHashMap<>()).build();
        }
        // 遍历，逐个创建
        DemoOrderImportRespVO respVO = DemoOrderImportRespVO.builder()
                .successCount(0).failureCount(0).failureRows(new LinkedHashMap<>()).build();
        AtomicInteger index = new AtomicInteger(1);
        importList.forEach(importItem -> {
            int currentIndex = index.getAndIncrement();
            try {
                createOrder(BeanUtils.toBean(importItem, DemoOrderSaveReqVO.class));
                respVO.setSuccessCount(respVO.getSuccessCount() + 1);
            } catch (Exception ex) {
                respVO.getFailureRows().put(currentIndex, ex.getMessage());
            }
        });
        respVO.setFailureCount(respVO.getFailureRows().size());
        return respVO;
    }

    @Override
    public void updateOrder(DemoOrderSaveReqVO updateReqVO) {
        validateOrderExists(updateReqVO.getId());
        DemoOrderDO updateObj = BeanUtils.toBean(updateReqVO, DemoOrderDO.class);
        orderMapper.updateById(updateObj);
    }

    @Override
    @Transactional(rollbackFor = Exception.class)
    public void deleteOrder(Long id) {
        validateOrderExists(id);
        orderMapper.deleteById(id);

        deleteItemByOrderId(id);
        deleteAddressByOrderId(id);
    }

    @Override
        @Transactional(rollbackFor = Exception.class)
    public void deleteOrderListByIds(List<Long> ids) {
        orderMapper.deleteByIds(ids);

            deleteItemByOrderIds(ids);
            deleteAddressByOrderIds(ids);
    }

    private void validateOrderExists(Long id) {
        if (orderMapper.selectById(id) == null) {
            throw exception(ORDER_NOT_EXISTS);
        }
    }

    @Override
    public DemoOrderDO getOrder(Long id) {
        return orderMapper.selectById(id);
    }

    @Override
    public PageResult<DemoOrderDO> getOrderPage(DemoOrderPageReqVO pageReqVO) {
        return orderMapper.selectPage(pageReqVO);
    }

    // ==================== 子表（明细） ====================

    @Override
    public PageResult<DemoItemDO> getItemPage(PageParam pageReqVO, Long orderId) {
        return itemMapper.selectPage(pageReqVO, orderId);
    }

    @Override
    public Long createItem(DemoItemDO item) {
        item.clean(); // 清理掉创建、更新时间等相关属性值
        itemMapper.insert(item);
        return item.getId();
    }

    @Override
    public void updateItem(DemoItemDO item) {
        validateItemExists(item.getId());
        item.clean(); // 解决更新情况下：updateTime 不更新
        itemMapper.updateById(item);
    }

    @Override
    public void deleteItem(Long id) {
        itemMapper.deleteById(id);
    }

	@Override
	public void deleteItemListByIds(List<Long> ids) {
        itemMapper.deleteByIds(ids);
	}

    @Override
    public DemoItemDO getItem(Long id) {
        return itemMapper.selectById(id);
    }

    private void validateItemExists(Long id) {
        if (itemMapper.selectById(id) == null) {
            throw exception(ITEM_NOT_EXISTS);
        }
    }

    private void deleteItemByOrderId(Long orderId) {
        itemMapper.deleteByOrderId(orderId);
    }

	private void deleteItemByOrderIds(List<Long> orderIds) {
        itemMapper.deleteByOrderIds(orderIds);
	}

    // ==================== 子表（地址） ====================

    @Override
    public PageResult<DemoAddressDO> getAddressPage(PageParam pageReqVO, Long orderId) {
        return addressMapper.selectPage(pageReqVO, orderId);
    }

    @Override
    public Long createAddress(DemoAddressDO address) {
        // 校验是否已经存在
        if (addressMapper.selectByOrderId(address.getOrderId()) != null) {
            throw exception(ADDRESS_EXISTS);
        }
        address.clean(); // 清理掉创建、更新时间等相关属性值
        addressMapper.insert(address);
        return address.getId();
    }

    @Override
    public void updateAddress(DemoAddressDO address) {
        validateAddressExists(address.getId());
        address.clean(); // 解决更新情况下：updateTime 不更新
        addressMapper.updateById(address);
    }

    @Override
    public void deleteAddress(Long id) {
        addressMapper.deleteById(id);
    }

	@Override
	public void deleteAddressListByIds(List<Long> ids) {
        addressMapper.deleteByIds(ids);
	}

    @Override
    public DemoAddressDO getAddress(Long id) {
        return addressMapper.selectById(id);
    }

    private void validateAddressExists(Long id) {
        if (addressMapper.selectById(id) == null) {
            throw exception(ADDRESS_NOT_EXISTS);
        }
    }

    private void deleteAddressByOrderId(Long orderId) {
        addressMapper.deleteByOrderId(orderId);
    }

	private void deleteAddressByOrderIds(List<Long> orderIds) {
        addressMapper.deleteByOrderIds(orderIds);
	}

}

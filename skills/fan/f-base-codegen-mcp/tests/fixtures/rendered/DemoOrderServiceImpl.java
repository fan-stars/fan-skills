package cn.fanstars.module.demo.service.order;

import cn.hutool.core.collection.CollUtil;
import cn.hutool.core.util.ObjectUtil;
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
    @Transactional(rollbackFor = Exception.class)
    public Long createOrder(DemoOrderSaveReqVO createReqVO) {
        DemoOrderDO order = BeanUtils.toBean(createReqVO, DemoOrderDO.class);
        orderMapper.insert(order);

        createItemList(order.getId(), createReqVO.getItems());
        createAddress(order.getId(), createReqVO.getAddress());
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
    @Transactional(rollbackFor = Exception.class)
    public void updateOrder(DemoOrderSaveReqVO updateReqVO) {
        validateOrderExists(updateReqVO.getId());
        DemoOrderDO updateObj = BeanUtils.toBean(updateReqVO, DemoOrderDO.class);
        orderMapper.updateById(updateObj);

        updateItemList(updateReqVO.getId(), updateReqVO.getItems());
        updateAddress(updateReqVO.getId(), updateReqVO.getAddress());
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
    public List<DemoItemDO> getItemListByOrderId(Long orderId) {
        return itemMapper.selectListByOrderId(orderId);
    }

    private void createItemList(Long orderId, List<DemoItemDO> list) {
        if (CollUtil.isEmpty(list)) {
            return;
        }
        list.forEach(o -> o.setOrderId(orderId).clean());
        itemMapper.insertBatch(list);
    }

    private void updateItemList(Long orderId, List<DemoItemDO> list) {
	    list.forEach(o -> o.setOrderId(orderId).clean());
	    List<DemoItemDO> oldList = itemMapper.selectListByOrderId(orderId);
	    List<List<DemoItemDO>> diffList = diffList(oldList, list, (oldVal, newVal) -> {
            boolean same = ObjectUtil.equal(oldVal.getId(), newVal.getId());
            if (same) {
                newVal.setId(oldVal.getId()).clean(); // 解决更新情况下：updateTime 不更新
            }
            return same;
	    });

	    // 第二步，批量添加、修改、删除
	    if (CollUtil.isNotEmpty(diffList.get(0))) {
	        itemMapper.insertBatch(diffList.get(0));
	    }
	    if (CollUtil.isNotEmpty(diffList.get(1))) {
	        itemMapper.updateBatch(diffList.get(1));
	    }
	    if (CollUtil.isNotEmpty(diffList.get(2))) {
	        itemMapper.deleteByIds(convertList(diffList.get(2), DemoItemDO::getId));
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
    public DemoAddressDO getAddressByOrderId(Long orderId) {
        return addressMapper.selectByOrderId(orderId);
    }

    private void createAddress(Long orderId, DemoAddressDO address) {
        if (address == null) {
            return;
        }
        address.setOrderId(orderId);
        addressMapper.insert(address);
    }

    private void updateAddress(Long orderId, DemoAddressDO address) {
        if (address == null) {
			return;
        }
        address.setOrderId(orderId).clean();// 解决更新情况下：updateTime 不更新
        addressMapper.insertOrUpdate(address);
    }

    private void deleteAddressByOrderId(Long orderId) {
        addressMapper.deleteByOrderId(orderId);
    }

	private void deleteAddressByOrderIds(List<Long> orderIds) {
        addressMapper.deleteByOrderIds(orderIds);
	}

}

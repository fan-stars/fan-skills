package cn.fanstars.module.demo.dal.mysql.order;

import java.util.*;

import cn.fanstars.framework.common.pojo.PageResult;
import cn.fanstars.framework.common.pojo.PageParam;
import cn.fanstars.framework.mybatis.core.query.LambdaQueryWrapperX;
import cn.fanstars.framework.mybatis.core.mapper.BaseMapperX;
import cn.fanstars.module.demo.dal.dataobject.order.DemoItemDO;
import org.apache.ibatis.annotations.Mapper;

/**
 * 明细 Mapper
 *
 * @author fan
 */
@Mapper
public interface DemoItemMapper extends BaseMapperX<DemoItemDO> {

    default PageResult<DemoItemDO> selectPage(PageParam reqVO, Long orderId) {
        return selectPage(reqVO, new LambdaQueryWrapperX<DemoItemDO>()
            .eq(DemoItemDO::getOrderId, orderId)
            .orderByDesc(DemoItemDO::getId));
    }

    default int deleteByOrderId(Long orderId) {
        return delete(DemoItemDO::getOrderId, orderId);
    }

	default int deleteByOrderIds(List<Long> orderIds) {
	    return deleteBatch(DemoItemDO::getOrderId, orderIds);
	}

}

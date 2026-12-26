package cn.fanstars.module.demo.controller.admin.order;

import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import jakarta.annotation.Resource;
import org.springframework.validation.annotation.Validated;
import org.springframework.security.access.prepost.PreAuthorize;
import io.swagger.v3.oas.annotations.tags.Tag;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.Operation;

import jakarta.validation.constraints.*;
import jakarta.validation.*;
import jakarta.servlet.http.*;
import java.util.*;
import java.io.IOException;

import cn.fanstars.framework.common.pojo.PageParam;
import cn.fanstars.framework.common.pojo.PageResult;
import cn.fanstars.framework.common.pojo.CommonResult;
import cn.fanstars.framework.common.util.object.BeanUtils;
import static cn.fanstars.framework.common.pojo.CommonResult.success;

import cn.fanstars.framework.excel.core.util.ExcelUtils;
import cn.fanstars.framework.apilog.core.annotation.ApiAccessLog;
import static cn.fanstars.framework.apilog.core.enums.OperateTypeEnum.*;

import cn.fanstars.module.demo.controller.admin.order.vo.*;
import cn.fanstars.module.demo.dal.dataobject.order.DemoOrderDO;
import cn.fanstars.module.demo.service.order.DemoOrderService;

@Tag(name = "管理后台 - 订单")
@RestController
@RequestMapping("/demo/order")
@Validated
public class DemoOrderController {

    @Resource
    private DemoOrderService orderService;

    @PostMapping("/create")
    @Operation(summary = "创建订单")
    @PreAuthorize("@ss.hasPermission('demo:order:create')")
    public CommonResult<Long> createOrder(@Valid @RequestBody DemoOrderSaveReqVO createReqVO) {
        return success(orderService.createOrder(createReqVO));
    }

    @PutMapping("/update")
    @Operation(summary = "更新订单")
    @PreAuthorize("@ss.hasPermission('demo:order:update')")
    public CommonResult<Boolean> updateOrder(@Valid @RequestBody DemoOrderSaveReqVO updateReqVO) {
        orderService.updateOrder(updateReqVO);
        return success(true);
    }

    @DeleteMapping("/delete")
    @Operation(summary = "删除订单")
    @Parameter(name = "id", description = "编号", required = true)
    @PreAuthorize("@ss.hasPermission('demo:order:delete')")
    public CommonResult<Boolean> deleteOrder(@RequestParam("id") Long id) {
        orderService.deleteOrder(id);
        return success(true);
    }

    @DeleteMapping("/delete-list")
    @Parameter(name = "ids", description = "编号", required = true)
    @Operation(summary = "批量删除订单")
                @PreAuthorize("@ss.hasPermission('demo:order:delete')")
    public CommonResult<Boolean> deleteOrderList(@RequestParam("ids") List<Long> ids) {
        orderService.deleteOrderListByIds(ids);
        return success(true);
    }

    @GetMapping("/get")
    @Operation(summary = "获得订单")
    @Parameter(name = "id", description = "编号", required = true, example = "1024")
    @PreAuthorize("@ss.hasPermission('demo:order:query')")
    public CommonResult<DemoOrderRespVO> getOrder(@RequestParam("id") Long id) {
        DemoOrderDO order = orderService.getOrder(id);
        return success(BeanUtils.toBean(order, DemoOrderRespVO.class));
    }

    @GetMapping("/page")
    @Operation(summary = "获得订单分页")
    @PreAuthorize("@ss.hasPermission('demo:order:query')")
    public CommonResult<PageResult<DemoOrderRespVO>> getOrderPage(@Valid DemoOrderPageReqVO pageReqVO) {
        PageResult<DemoOrderDO> pageResult = orderService.getOrderPage(pageReqVO);
        return success(BeanUtils.toBean(pageResult, DemoOrderRespVO.class));
    }

    @GetMapping("/export-excel")
    @Operation(summary = "导出订单 Excel")
    @PreAuthorize("@ss.hasPermission('demo:order:export')")
    @ApiAccessLog(operateType = EXPORT)
    public void exportOrderExcel(@Valid DemoOrderPageReqVO pageReqVO,
              HttpServletResponse response) throws IOException {
        pageReqVO.setPageSize(PageParam.PAGE_SIZE_NONE);
        List<DemoOrderDO> list = orderService.getOrderPage(pageReqVO).getList();
        // 导出 Excel
        ExcelUtils.write(response, "订单.xls", "数据", DemoOrderRespVO.class,
                        BeanUtils.toBean(list, DemoOrderRespVO.class));
    }

    @GetMapping("/get-import-template")
    @Operation(summary = "获得导入订单模板")
    @PreAuthorize("@ss.hasPermission('demo:order:import')")
    public void importTemplate(HttpServletResponse response) throws IOException {
        ExcelUtils.write(response, "订单导入模板.xls", "数据",
                DemoOrderImportExcelVO.class, Collections.emptyList());
    }

    @PostMapping("/import")
    @Operation(summary = "导入订单")
    @Parameter(name = "file", description = "Excel 文件", required = true)
    @PreAuthorize("@ss.hasPermission('demo:order:import')")
    public CommonResult<DemoOrderImportRespVO> importExcel(@RequestParam("file") MultipartFile file) throws Exception {
        List<DemoOrderImportExcelVO> list = ExcelUtils.read(file, DemoOrderImportExcelVO.class);
        return success(orderService.importOrderList(list));
    }

}

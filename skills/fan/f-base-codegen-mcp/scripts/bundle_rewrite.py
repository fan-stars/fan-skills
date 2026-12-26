"""落盘前改写解压副本：前缀映射、关闭导出、示例文案、Controller 类注释。

生成模板在远程 MCP 服务端，这里只改解压副本，不改模板。所有改写都发生在合并与基线保存之前。
"""

from __future__ import annotations

import json
import re
from pathlib import Path, PurePosixPath

try:
    from scripts.project_config import ConfigError, ProjectConfig
except ModuleNotFoundError:  # 直接运行脚本时，脚本目录在 sys.path 上
    from project_config import ConfigError, ProjectConfig

# 生成端写死的逻辑前缀，见服务端 CodegenEngine 的文件路径模板
SOURCE_BACKEND_PREFIX = "yudao-module-"
SOURCE_FRONTEND_PREFIX = "yudao-ui-admin-vue3/"

# 生成端 CodegenBuilder#processColumnExample 写死的示例值；「测试站」来自已生成代码
EXAMPLE_REPLACEMENTS = {
    "张三": "示例名称",
    "李四": "示例名称",
    "王五": "示例名称",
    "赵六": "示例名称",
    "芋艿": "示例名称",
    "测试站": "示例名称",
    "https://www.iocoder.cn": "https://example.com",
    "不喜欢": "示例原因",
    "不对": "示例原因",
    "不好": "示例原因",
    "不香": "示例原因",
    "你猜": "示例备注",
    "随便": "示例备注",
    "你说的对": "示例备注",
}


class BundleShapeError(RuntimeError):
    """生成物与已知模板形状不一致，不能安全改写。"""


# ---------------------------------------------------------------- 前缀映射


def check_logical_path(logical: str) -> None:
    path = PurePosixPath(logical)
    if (not path.parts or logical != path.as_posix() or "\\" in logical or ":" in logical
            or path.is_absolute() or ".." in path.parts):
        raise ConfigError(f"unsafe manifest path: {logical!r}")


def _map_prefix(logical: str, source: str, target: str, label: str, key: str) -> str:
    if logical.startswith(target):
        return logical
    if logical.startswith(source):
        return target + logical[len(source):]
    raise ConfigError(
        f"无法识别的{label}路径前缀：实际 {logical}；"
        f"期望 {target}（配置 {key}）或 {source}（生成端固定前缀）")


def normalize_prefixes(manifest: dict, workdir: Path, config: ProjectConfig) -> bool:
    """把清单路径与解压副本改成项目前缀，后续步骤只认项目前缀。"""
    front_type = manifest.get("frontType")
    changes: dict[tuple[str, str], list[tuple[str, str]]] = {}
    seen: set[str] = set()
    for item in manifest["files"]:
        logical, kind = item["path"], item["kind"]
        check_logical_path(logical)
        mapped = logical
        if kind in ("backend", "manual"):
            source, target = SOURCE_BACKEND_PREFIX, config.backend_path_prefix
            mapped = _map_prefix(logical, source, target, "后端", "backendPathPrefix")
        elif kind == "frontend" and front_type == 20:
            source, target = SOURCE_FRONTEND_PREFIX, config.frontend_path_prefix
            mapped = _map_prefix(logical, source, target, "前端", "frontendPathPrefix")
            if not mapped[len(target):].startswith("src/"):
                raise ConfigError(f"前端路径在前缀之后必须以 src/ 开头：{logical}")
            check_logical_path(mapped[len(target) + len("src/"):])
        else:
            continue  # 参考 SQL 不落盘；非 vue3 前端由 copy_sources 跳过
        check_logical_path(mapped)
        if not (workdir / mapped).resolve().is_relative_to(workdir.resolve()):
            raise ConfigError(f"unsafe manifest path: {mapped!r}")
        if mapped in seen:
            raise ConfigError(f"映射后路径重复：{mapped}")
        seen.add(mapped)
        if not (workdir / logical).is_file():
            raise ConfigError(f"清单列出但包内没有：{logical}")
        if mapped != logical:
            changes.setdefault((source, target), []).append((logical, mapped))
            item["path"] = mapped
    for (source, target), files in changes.items():
        print(f"prefix map: {source} -> {target}")
        for logical, mapped in files:
            destination = workdir / mapped
            destination.parent.mkdir(parents=True, exist_ok=True)
            (workdir / logical).replace(destination)
            print(f"  {logical} -> {mapped}")
    return bool(changes)


# ---------------------------------------------------------------- 模板形状

_PLACEHOLDERS = {
    "W": r"\w+",
    "T": r'[^"\n]*',  # 双引号字符串内容
    "S": r"[^'\n]*",  # 单引号字符串内容
    "U": r"[^`\n]*?",  # 模板字符串里的路径前半段
    "C": r"[^\n]*",  # 行尾注释
    "A": r"(?::\s*\w+)?",  # 可选的参数类型
}


def _shape(snippet: str) -> str:
    """把模板片段转成正则：空白宽松，其余逐字匹配，<<X>> 为占位。"""
    result = []
    for part in re.split(r"(\s+|<<\w>>)", snippet.strip()):
        if not part:
            continue
        if part.isspace():
            result.append(r"\s*")
        elif part.startswith("<<") and part.endswith(">>") and len(part) == 5:
            result.append(_PLACEHOLDERS[part[2]])
        else:
            result.append(re.escape(part))
    return "".join(result)


def _script_shape(snippet: str) -> str:
    """前端脚本片段：分号可有可无。"""
    return _shape(snippet).replace(";", ";?")


_ARGS = r'\((?:[^"()\n]|"[^"\n]*")*\)'
_ANNOTATION = (r"(?:@(?:Parameter|Operation|PreAuthorize)" + _ARGS
               + r"|@ApiAccessLog\(operateType = EXPORT\))\s*")
_JAVADOC = r"/\*\*(?:(?!\*/)[\s\S])*\*/\s*"
_OVERRIDE = (r"@Override\s*(?:@Transactional\(rollbackFor = Exception\.class\)"
             r"[ \t]*(?://[^\n]*)?\s*)?")


def _endpoint(method: str, name: str, signature: str) -> re.Pattern:
    mapping = rf'@{method}Mapping\("(?:/[\w-]+)?/{name}"\)\s*'
    return re.compile(rf"(?:{_ANNOTATION})*{mapping}(?:{_ANNOTATION})*" + _shape(signature))


_JAVA_MEMBERS = [
    ("批量删除接口", _endpoint("Delete", "delete-list", """
        public CommonResult<Boolean> delete<<W>>List(@RequestParam("ids") List<<<W>>> ids) {
            <<W>>.delete<<W>>ListByIds(ids);
            return success(true);
        }""")),
    ("导出接口", _endpoint("Get", "export-excel", """
        public void export<<W>>Excel(@Valid <<W>>PageReqVO pageReqVO,
                HttpServletResponse response) throws IOException {
            pageReqVO.setPageSize(PageParam.PAGE_SIZE_NONE);
            List<<<W>>> list = <<W>>.get<<W>>Page(pageReqVO).getList();
            // 导出 Excel
            ExcelUtils.write(response, "<<T>>", "数据", <<W>>.class,
                    BeanUtils.toBean(list, <<W>>.class));
        }""")),
    ("导出接口", _endpoint("Get", "export-excel", """
        public void export<<W>>Excel(@Valid <<W>>ListReqVO listReqVO,
                HttpServletResponse response) throws IOException {
            List<<<W>>> list = <<W>>.get<<W>>List(listReqVO);
            // 导出 Excel
            ExcelUtils.write(response, "<<T>>", "数据", <<W>>.class,
                    BeanUtils.toBean(list, <<W>>.class));
        }""")),
    ("导入模板接口", _endpoint("Get", "get-import-template", """
        public void importTemplate(HttpServletResponse response) throws IOException {
            ExcelUtils.write(response, "<<T>>", "数据",
                    <<W>>ImportExcelVO.class, Collections.emptyList());
        }""")),
    ("导入接口", _endpoint("Post", "import", """
        public CommonResult<<<W>>ImportRespVO> importExcel(@RequestParam("file") MultipartFile file) throws Exception {
            List<<<W>>ImportExcelVO> list = ExcelUtils.read(file, <<W>>ImportExcelVO.class);
            return success(<<W>>.import<<W>>List(list));
        }""")),
    ("批量删除声明", re.compile(_JAVADOC + _shape(
        "void delete<<W>>ListByIds(List<<<W>>> ids);"))),
    ("导入声明", re.compile(_JAVADOC + _shape(
        "<<W>>ImportRespVO import<<W>>List(List<<<W>>ImportExcelVO> importList);"))),
    ("批量删除实现", re.compile(_OVERRIDE + _shape("""
        public void delete<<W>>ListByIds(List<<<W>>> ids) {
            <<W>>Mapper.deleteByIds(ids);""") + r"(?:\s*delete\w+\(ids\);)*\s*\}")),
    ("子表批量删除", re.compile(_shape("""
        private void delete<<W>>By<<W>>(List<<<W>>> <<W>>) {
            <<W>>Mapper.deleteBy<<W>>(<<W>>);
        }"""))),
    ("导入实现", re.compile(_OVERRIDE + _shape("""
        public <<W>>ImportRespVO import<<W>>List(List<<<W>>ImportExcelVO> importList) {
            if (CollUtil.isEmpty(importList)) {
                return <<W>>ImportRespVO.builder()
                        .successCount(0).failureCount(0).failureRows(new LinkedHashMap<>()).build();
            }
            // 遍历，逐个创建
            <<W>>ImportRespVO respVO = <<W>>ImportRespVO.builder()
                    .successCount(0).failureCount(0).failureRows(new LinkedHashMap<>()).build();
            AtomicInteger index = new AtomicInteger(1);
            importList.forEach(importItem -> {
                int currentIndex = index.getAndIncrement();
                try {
                    create<<W>>(BeanUtils.toBean(importItem, <<W>>.class));
                    respVO.setSuccessCount(respVO.getSuccessCount() + 1);
                } catch (Exception ex) {
                    respVO.getFailureRows().put(currentIndex, ex.getMessage());
                }
            });
            respVO.setFailureCount(respVO.getFailureRows().size());
            return respVO;
        }"""))),
    ("按关联字段批量删除", re.compile(_shape("""
        default int deleteBy<<W>>(List<<<W>>> <<W>>) {
            return deleteBatch(<<W>>::get<<W>>, <<W>>);
        }"""))),
]

_JAVA_ANNOTATIONS = [
    ("Excel 注解", re.compile(r"^[ \t]*@ExcelIgnoreUnannotated[ \t]*$", re.M)),
    ("Excel 注解", re.compile(r"^[ \t]*@ExcelProperty" + _ARGS + r"[ \t]*$", re.M)),
    ("Excel 注解", re.compile(r'^[ \t]*@DictFormat\("[^"\n]*"\)[ \t]*(?://[^\n]*)?$', re.M)),
]

_TS_COMMENT = r"(?:[ \t]*(?:/\*\*[^\n]*\*/|//[^\n]*)[ \t]*\n[ \t]*)?"
_TS_MEMBERS = [
    ("批量删除方法", re.compile(_TS_COMMENT + _script_shape("""
        delete<<W>>List: async (ids: number[]) => {
            return await request.delete({ url: `<<U>>/delete-list?ids=${ids.join(',')}` })
        }""") + ",?")),
    ("导出方法", re.compile(_TS_COMMENT + _script_shape("""
        export<<W>>: async (params<<A>>) => {
            return await request.download({ url: `<<U>>/export-excel`, params })
        }""") + ",?")),
    ("导入模板方法", re.compile(_TS_COMMENT + _script_shape("""
        import<<W>>Template: async () => {
            return await request.download({ url: `<<U>>/get-import-template` })
        }""") + ",?")),
    ("导入方法", re.compile(_TS_COMMENT + _script_shape("""
        import<<W>>: async (data: FormData) => {
            return await request.upload({ url: `<<U>>/import`, data })
        }""") + ",?")),
]


def _button(handler: str, icon: str, text: str, extra: str) -> re.Pattern:
    attr = (r'(?:type="\w+"|plain|v-hasPermi="\[\'[\w:-]+\'\]"' + (f"|{extra}" if extra else "")
            + r")\s+")
    last = attr[:-1] + "*"  # 最后一个属性后面可以没有空白
    return re.compile(
        rf'<el-button\s+(?:{attr})*@click="{handler}"\s*(?:{attr})*(?:{last})?>\s*'
        rf'<Icon icon="ep:{icon}" class="mr-5px" />\s*{text}\s*</el-button>')


_VUE_PARTS = [
    ("导入按钮", _button("handleImport", "upload", "导入", "")),
    ("导出按钮", _button("handleExport", "download", "导出", r':loading="exportLoading"')),
    ("批量删除按钮", _button("handleDeleteBatch", "delete", "批量删除",
                       r':disabled="isEmpty\(checkedIds\)"')),
    ("勾选事件", re.compile(r'[ \t]*@selection-change="handleRowCheckboxChange"')),
    ("勾选列", re.compile(r'<el-table-column type="selection" width="55" />')),
    ("导入弹窗", re.compile(
        r'<!-- 导入弹窗 -->\s*<\w+ImportForm ref="importRef" @success="getList" />')),
    ("导入弹窗引用", re.compile(r"import (\w+ImportForm) from '\./\1\.vue';?")),
    ("导出状态", re.compile(r"const exportLoading = ref\(false\);?[ \t]*(?://[^\n]*)?")),
    ("导入状态", re.compile(r"const importRef = ref\(\);?[ \t]*(?://[^\n]*)?")),
    ("导入处理", re.compile(r"(?:/\*\* 导入按钮操作 \*/\s*)?" + _script_shape("""
        const handleImport = () => {
            importRef.value.open();
        }"""))),
    ("批量删除处理", re.compile(r"(?:/\*\* 批量删除[^\n]*\*/\s*)?" + _script_shape("""
        const handleDeleteBatch = async () => {
            try {
                // 删除的二次确认
                await message.delConfirm();
                await <<W>>Api.delete<<W>>List(checkedIds.value);
                checkedIds.value = [];
                message.success(t('common.delSuccess'));
                await getList();
            } catch {}
        }"""))),
    ("勾选状态", re.compile(r"const checkedIds = ref<number\[\]>\(\[\]\);?")),
    ("勾选处理", re.compile(_script_shape("""
        const handleRowCheckboxChange = (records: <<W>>[]) => {
            checkedIds.value = records.map((item) => item.id!);
        }"""))),
    ("导出处理", re.compile(r"(?:/\*\* 导出按钮操作 \*/\s*)?" + _script_shape("""
        const handleExport = async () => {
            try {
                // 导出的二次确认
                await message.exportConfirm();
                // 发起导出
                exportLoading.value = true;
                const data = await <<W>>Api.export<<W>>(queryParams);
                download.excel(data, '<<S>>');
            } catch {
            } finally {
                exportLoading.value = false;
            }
        }"""))),
]

# ---------------------------------------------------------------- 残留标记

_JAVA_ENDPOINT_LEFT = re.compile(
    r'@\w+Mapping\([^)\n]*"(?:[^"\n]*/)?(?:delete-list|export-excel|get-import-template)"')
_JAVA_IMPORT_ENDPOINT_LEFT = re.compile(
    r'@(?:Get|Post|Put|Delete|Patch)Mapping\([^)\n]*"(?:[^"\n]*/)?import"')
_JAVA_LEFT = re.compile(
    r"\bdelete\w+ListByIds\b|\bimport\w+List\s*\(|\bdelete\w*By\w+\s*\(\s*List<"
    r"|\bdeleteBatch\s*\(|\bExcelUtils\b|\bMultipartFile\b|operateType\s*=\s*EXPORT\b"
    r"|@Excel\w+|@DictFormat\b|\bfesod\b")
_TS_LEFT = re.compile(
    r"/(?:delete-list|export-excel|get-import-template)\b|\brequest\.(?:upload|download)\b"
    r"|\bdelete\w+List\s*:\s*async\s*\(\s*ids\b|\b(?:export|import)\w+\s*:\s*async\b")
_VUE_LEFT = re.compile(
    r"\bconst\s+(?:handle(?:Import|Export|DeleteBatch|RowCheckboxChange)|exportLoading|importRef|checkedIds)\b"
    r'|(?:@click|@selection-change)="handle(?:Import|Export|DeleteBatch|RowCheckboxChange)\b'
    r'|\bref="importRef"|:loading="exportLoading"|:disabled="isEmpty\(checkedIds\)"'
    r'|\b(?:exportLoading|importRef|checkedIds)\.value\b|type="selection"|\bdownload\.excel\b'
    r"|\b\w*Api\.(?:export|import)\w+\("
    r"|v-hasPermi=\"\[[^\]]*:(?:export|import)'")

# 通配导入 → 判断是否仍被使用的标识符
_WILDCARD_USES = [
    (re.compile(r"import org\.apache\.fesod\.sheet\.annotation\.\*;"), r"Excel\w+"),
    (re.compile(r"import (?:jakarta|javax)\.servlet\.http\.\*;"), r"HttpServlet\w+"),
    (re.compile(r"import static [\w.]+\.OperateTypeEnum\.\*;"), r"EXPORT"),
    (re.compile(r"import java\.util\.\*;"),
     r"List|Collections|Map|LinkedHashMap|HashMap|Set|HashSet|LinkedHashSet|ArrayList|LinkedList"
     r"|Collection|Arrays|Objects|Optional|Iterator|Date|UUID|Comparator"),
]
_JAVA_OPAQUE = re.compile(
    r'"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])\'|//[^\n]*|/\*[\s\S]*?\*/')


def _mask_java(text: str) -> str:
    """抹掉注释与字符串，保留换行，行号不变。"""
    return _JAVA_OPAQUE.sub(lambda match: re.sub(r"[^\n]", " ", match.group(0)), text)


def _cut(text: str, start: int, end: int) -> str:
    """删除一段；独占整行时连行一起删，并收掉多出来的空行。"""
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", end)
    line_end = len(text) if line_end < 0 else line_end
    if text[line_start:start].strip() or text[end:line_end].strip():
        return text[:start] + text[end:]
    before, after = text[:line_start], text[line_end + 1:]
    if re.search(r"(?:^|\n|\{)[ \t]*\n$", before):
        after = re.sub(r"^(?:[ \t]*\n)+", "", after)
    if re.match(r"[ \t]*\}", after):
        before = before.rstrip() + "\n"
    return before + after


def _java_boundary(text: str, start: int) -> bool:
    """成员必须从头开始匹配：前面不能还挂着未识别的注解或注释。"""
    before = text[:start].rstrip()
    last_line = before[before.rfind("\n") + 1:].strip()
    return before[-1:] in ("{", "}", ";") or last_line.startswith("// ====")


def _remove(text: str, rules: list, boundary=None) -> tuple[str, list[str], str]:
    """按规则删除，返回新文本、命中的规则名和被删掉的原文。"""
    labels: list[str] = []
    removed: list[str] = []
    for label, pattern in rules:
        position = 0
        while True:
            match = pattern.search(text, position)
            if match is None:
                break
            if boundary is not None and not boundary(text, match.start()):
                position = match.end()
                continue
            removed.append(match.group(0))
            labels.append(label)
            text = _cut(text, match.start(), match.end())
            position = max(0, match.start() - 1)
    return text, labels, "\n".join(removed)


def _drop_unused_java_imports(text: str, removed: str) -> str:
    """只清因删除而不再使用的导入；原本就没用到的不动。"""
    removed_code = _mask_java(removed)
    body = re.sub(r"(?m)^import [^\n]*$", "", _mask_java(text))
    lines = []
    for line in text.splitlines(keepends=True):
        statement = line.strip()
        names = None
        single = re.fullmatch(r"import (?:static )?[\w.]+\.(\w+);", statement)
        if single:
            names = re.escape(single.group(1))
        else:
            names = next((uses for pattern, uses in _WILDCARD_USES
                          if pattern.fullmatch(statement)), None)
        if names is not None:
            used = re.compile(rf"\b(?:{names})\b")
            if used.search(removed_code) and not used.search(body):
                continue
        lines.append(line)
    kept = "".join(lines)
    if kept == text:
        return text
    head_end = max((item.end() for item in re.finditer(r"(?m)^import [^\n]*$", kept)), default=0)
    return re.sub(r"\n(?:[ \t]*\n){2,}", "\n\n", kept[:head_end]) + kept[head_end:]


def _left(path: str, text: str, patterns: list[re.Pattern], scanned: str | None = None) -> list[str]:
    """列出残留标记的位置。scanned 是与 text 行号一致的待扫描文本。"""
    scanned = text if scanned is None else scanned
    source = text.splitlines()
    found = {scanned.count("\n", 0, match.start())
             for pattern in patterns for match in pattern.finditer(scanned)}
    return [f"{path}:{line + 1}: {source[line].strip()}" for line in sorted(found)]


def strip_java(path: str, text: str, class_name: str) -> tuple[str, list[str], list[str]]:
    """删除 Java 里的导入、导出、批量删除；返回新文本、命中项、残留位置。"""
    text, labels, members = _remove(text, _JAVA_MEMBERS, _java_boundary)
    text, more, annotations = _remove(text, _JAVA_ANNOTATIONS)
    labels += more
    if labels:
        text = _drop_unused_java_imports(text, members + "\n" + annotations)
    import_vo = re.compile(rf"\b(?:App)?{re.escape(class_name)}Import(?:Excel|Resp)VO\b")
    # 接口路径写在字符串里，要看原文；其余标记看去掉注释与字符串后的文本
    problems = (_left(path, text, [_JAVA_ENDPOINT_LEFT, _JAVA_IMPORT_ENDPOINT_LEFT])
                + _left(path, text, [_JAVA_LEFT, import_vo], _mask_java(text)))
    return text, labels, problems


def strip_api_ts(path: str, text: str) -> tuple[str, list[str], list[str]]:
    """删除 API 文件里的导入、导出、批量删除方法。"""
    original = text
    text, labels, _removed = _remove(text, _TS_MEMBERS)
    if labels and not re.search(r"\},\s*\n\}", original):
        text = re.sub(r"\},(\s*\n\})", r"}\1", text)
    return text, labels, _left(path, text, [_TS_LEFT])


def strip_vue(path: str, text: str) -> tuple[str, list[str], list[str]]:
    """删除列表页里的导入、导出、批量删除按钮与脚本。"""
    text, labels, removed = _remove(text, _VUE_PARTS)
    for name, statement in (
        ("download", r"import download from '@/utils/download';?"),
        ("isEmpty", r"import \{ isEmpty \} from '@/utils/is';?"),
    ):
        used = re.compile(rf"\b{name}\b")
        match = re.search(statement, text)
        if match and used.search(removed) and not used.search(
                text[:match.start()] + text[match.end():]):
            text = _cut(text, match.start(), match.end())
    return text, labels, _left(path, text, [_VUE_LEFT])


# ---------------------------------------------------------------- 文件级处理


def _dropped_file(path: str, text: str, class_name: str, all_paths: set[str]) -> bool:
    """是否为导入专用文件。同名业务类（如类名本身以 Import 结尾）不算。"""
    pure = PurePosixPath(path)
    if pure.name in {f"{prefix}{class_name}Import{kind}VO.java"
                     for prefix in ("", "App") for kind in ("Excel", "Resp")}:
        return True
    match = re.fullmatch(r"(\w+)ImportForm\.vue", pure.name)
    if not match or str(pure.with_name(f"{match.group(1)}Form.vue")) not in all_paths:
        return False
    if "<el-upload" not in text or f"name: '{match.group(1)}ImportForm'" not in text:
        raise BundleShapeError(f"文件名像导入弹窗，但内容不是已知模板：{path}")
    return True


def strip_export_features(manifest: dict, workdir: Path) -> None:
    """exportEnable 明确为 false 时，去掉导入、导出、批量删除。形状不明就停。"""
    if manifest.get("exportEnable", True) is not False:
        return
    class_name = manifest.get("className")
    if not class_name:
        raise BundleShapeError("exportEnable=false 需要 manifest.className 才能识别导入 VO")
    vue3 = manifest.get("frontType") == 20
    all_paths = {item["path"] for item in manifest["files"]}
    kept, dropped, writes, logs, problems = [], [], {}, [], []
    for item in manifest["files"]:
        path, kind = item["path"], item["kind"]
        suffix = PurePosixPath(path).suffix
        if not (kind == "backend" and suffix == ".java"
                or kind == "frontend" and vue3 and suffix in (".vue", ".ts")):
            kept.append(item)
            continue
        text = (workdir / path).read_text(encoding="utf-8")
        if _dropped_file(path, text, class_name, all_paths):
            dropped.append(path)
            continue
        kept.append(item)
        if suffix == ".java":
            updated, labels, left = strip_java(path, text, class_name)
        elif suffix == ".ts":
            updated, labels, left = strip_api_ts(path, text)
        else:
            updated, labels, left = strip_vue(path, text)
        problems.extend(left)
        if updated != text:
            writes[path] = updated
            logs.append(f"  {path}: 去掉{'、'.join(dict.fromkeys(labels))}")
    if problems:
        raise BundleShapeError(
            "exportEnable=false，但以下位置与已知模板不一致，未落盘：\n  " + "\n  ".join(problems))
    print("export off: 去掉导入、导出、批量删除")
    for path in dropped:
        (workdir / path).unlink()
        print(f"  {path}: 不落盘")
    for path, text in writes.items():
        (workdir / path).write_text(text, encoding="utf-8")
    for line in logs:
        print(line)
    manifest["files"] = kept
    _strip_menu_buttons(workdir / "menu.plan.json")


def _strip_menu_buttons(menu_file: Path) -> None:
    if not menu_file.exists():
        return
    plan = json.loads(menu_file.read_text(encoding="utf-8"))
    buttons = plan.get("buttons") or []
    kept = [button for button in buttons
            if not str(button.get("permission", "")).endswith((":export", ":import"))]
    if len(kept) == len(buttons):
        return
    for button in buttons:
        if button not in kept:
            print(f"  menu.plan.json: 去掉按钮 {button.get('name')} {button.get('permission')}")
    plan["buttons"] = kept
    menu_file.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")


_SCHEMA_EXAMPLE = re.compile(
    r'(@Schema\((?:[^"()]|"(?:\\.|[^"\\\n])*")*?\bexample\s*=\s*")((?:\\.|[^"\\\n])*)(")')


def neutralize_examples(text: str) -> str:
    """把 @Schema 里写死的示例值换成中性值；整值相同才换，不动其他文字。"""
    return _SCHEMA_EXAMPLE.sub(
        lambda match: match.group(1)
        + EXAMPLE_REPLACEMENTS.get(match.group(2), match.group(2)) + match.group(3), text)


_CONTROLLER_CLASS = re.compile(r"^(?:@[^\n]*\n)*public class \w+Controller\b", re.M)


def ensure_controller_javadoc(text: str) -> str:
    """Controller 没有类注释时，用 @Tag 的名称补上。"""
    match = _CONTROLLER_CLASS.search(text)
    if match is None:
        return text
    imports_end = max((item.end() for item in re.finditer(r"(?m)^import [^\n]*;$", text)),
                      default=0)
    if "/**" in text[imports_end:match.end()]:
        return text
    tag = re.search(r'@Tag\(name = "([^"\n]+)"', match.group(0))
    if tag is None:
        return text
    title = tag.group(1).split(" - ", 1)[-1].replace("*/", "").strip()
    return text[:match.start()] + f"/**\n * {title}\n */\n" + text[match.start():]


def polish_java(manifest: dict, workdir: Path) -> None:
    """统一处理后端 Java 的示例文案与 Controller 类注释。"""
    for item in manifest["files"]:
        path = item["path"]
        if item["kind"] != "backend" or not path.endswith(".java"):
            continue
        file = workdir / path
        text = file.read_text(encoding="utf-8")
        updated = neutralize_examples(text)
        if updated != text:
            print(f"neutral example: {path}")
        if path.endswith("Controller.java"):
            documented = ensure_controller_javadoc(updated)
            if documented != updated:
                print(f"controller javadoc: {path}")
            elif "/**" not in updated:
                print(f"warning: controller 缺类注释且没有可用的 @Tag: {path}")
            updated = documented
        if updated != text:
            file.write_text(updated, encoding="utf-8")

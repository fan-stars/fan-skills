## 模板、数据库与运行边界

### 模板来源

远程名都是 `fan-base`。地址是 `git@gitee.com:fan-stars/fan-base.git` 与 `git@gitee.com:fan-stars/fan-base-vue3.git`。只读：禁止 push、创建远程分支或标签、创建合并请求、让当前分支跟踪它们。后端上游 `https://gitee.com/zhijiantianya/ruoyi-vue-pro`。前端上游 `https://gitee.com/yudaocode/yudao-ui-admin-vue3`。目标远程和任何远程写操作要用户明确授权。公共模板缺陷停下来，说明模板、文件和建议，等用户改模板仓后再继续。

### 数据库安全边界

库名是 ${库名}。未经授权不创建、不重命名、不删除真实库。

### 运行与编码期配置

脚本在 `scripts/runtime/${os}/`。开发或修代码时不改 `application*.yml|yaml`、`bootstrap*`、`.env*`、`package.json`、`vite.config.*`、`pom.xml`、`build.gradle*`、`settings.gradle*`。运行覆盖只写 `scripts/runtime/${os}/config/`。这条规则不撤销初始化已经做过的那一次身份迁移。可执行模块保持 `fan-server`，产物保持 `fan-server.jar`。

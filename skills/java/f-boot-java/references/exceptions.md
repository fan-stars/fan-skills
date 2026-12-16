# 存量例外

示例，以 `project.yaml` 为准。下表是当前存量，路径按本仓现状记录，不构成新代码的先例。表前缀 `<backendRoot>/`，包路径前缀以 `java.basePackage` 为准。不读 `profile.yaml`。

下表原因都是「表有 tenant_id，类仍继承 BaseDO」，处置都是「不迁移」。

| 文件 | 处置 |
|---|---|
| `yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/dal/dataobject/logger/ApiAccessLogDO.java` | 不迁移 |
| `yudao-module-infra/src/main/java/cn/iocoder/yudao/module/infra/dal/dataobject/logger/ApiErrorLogDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/logger/LoginLogDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/notice/NoticeDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/notify/NotifyMessageDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/oauth2/OAuth2ApproveDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/oauth2/OAuth2CodeDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/logger/OperateLogDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/dept/PostDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/sms/SmsCodeDO.java` | 不迁移；该类同时 `@TenantIgnore`，列不参与隔离，默认值见 `sqlReadme` |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/social/SocialUserDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/social/SocialUserBindDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/dept/UserPostDO.java` | 不迁移 |
| `yudao-module-system/src/main/java/cn/iocoder/yudao/module/system/dal/dataobject/permission/UserRoleDO.java` | 不迁移 |

`yudao-module-system/pom.xml` 依赖 `yudao-module-infra`，处置是不迁移。`<basePackage>.framework.common.biz.api.ConfigApi` 没有 Common 后缀，这是存量例外，处置同样是不迁移。

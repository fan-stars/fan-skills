#!/usr/bin/env bash
# 造最小 SQL 夹具：只覆盖 fan SQL 跟随需要的输入文件（上游 SQL、fan 增量、基线）。
set -euo pipefail

ROOT="${1:?workspace root}"
created=0
if [[ ! -d "$ROOT" ]]; then mkdir -p "$ROOT"; created=1; fi
ROOT="$(cd "$ROOT" && pwd -P)"
if [[ "$ROOT" == "/" || "$ROOT" == "$HOME" ]]; then echo "refuse ROOT=$ROOT" >&2; exit 1; fi
if [[ "$created" == 0 && -n "$(ls -A "$ROOT" 2>/dev/null)" && ! -f "$ROOT/.fixture-root" ]]; then
  echo "refuse: $ROOT is not a fixture root" >&2; exit 1
fi
# 复用已存在的夹具根时先清空，避免旧 *.sql 残留污染快照与断言。
rm -rf "$ROOT"
mkdir -p "$ROOT"
touch "$ROOT/.fixture-root"

mkdir -p "$ROOT/.fan-skills/f-yudao-upstream-upgrade/sql" \
         "$ROOT/yudao-boot-mini/sql/mysql"

cat > "$ROOT/yudao-boot-mini/sql/mysql/ruoyi-vue-pro.sql" <<'SQL'
CREATE TABLE `demo_mail` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `timeout` int NOT NULL DEFAULT 0 COMMENT 'SMTP读取超时，毫秒，0表示不限制',
  `remark` varchar(64) NULL COMMENT '备注',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `deleted_time` datetime NULL COMMENT '删除时间',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 10001 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '演示邮件';

INSERT INTO `demo_mail` (`id`, `timeout`, `remark`, `parent_id`, `deleted_time`) VALUES (1, 0, 'upstream seed', 0, NULL);

CREATE TABLE `system_config` (
  `id` bigint NOT NULL,
  `config_key` varchar(128) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '参数配置';

CREATE TABLE `yudao_demo01_contact` (
  `id` bigint NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'demo1';
CREATE TABLE `yudao_demo02_category` (
  `id` bigint NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'demo2';
CREATE TABLE `yudao_demo03_course` (
  `id` bigint NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'demo3';
CREATE TABLE `yudao_demo03_grade` (
  `id` bigint NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'demo4';
CREATE TABLE `yudao_demo03_student` (
  `id` bigint NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = 'demo5';
SQL

cat > "$ROOT/yudao-boot-mini/sql/mysql/fan-module-system.sql" <<'SQL'
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

-- ----------------------------
-- Table structure for demo_mail
-- ----------------------------
CREATE TABLE `demo_mail` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `remark` varchar(64) NULL COMMENT '备注',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父编号',
  `deleted_time` datetime NULL COMMENT '删除时间',
  PRIMARY KEY (`id`) USING BTREE
) ENGINE = InnoDB AUTO_INCREMENT = 10001 CHARACTER SET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '演示邮件';

INSERT INTO `demo_mail` (`id`, `remark`, `parent_id`, `deleted_time`) VALUES (1, 'upstream seed', 99, '2020-01-01 00:00:00');

SET FOREIGN_KEY_CHECKS = 1;
SQL

cat > "$ROOT/yudao-boot-mini/sql/mysql/fan-module-infra.sql" <<'SQL'
SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;
SET FOREIGN_KEY_CHECKS = 1;
SQL

cat > "$ROOT/yudao-boot-mini/sql/mysql/quartz.sql" <<'SQL'
CREATE TABLE `QRTZ_TRIGGERS` (
  `SCHED_NAME` varchar(120) NOT NULL,
  PRIMARY KEY (`SCHED_NAME`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;
SQL

cat > "$ROOT/yudao-boot-mini/sql/mysql/fan-drop.sql" <<'SQL'
-- DROP TABLE IF EXISTS `demo_mail`;
SQL

cat > "$ROOT/.fan-skills/f-yudao-upstream-upgrade/sql/baseline.md" <<'MD'
# fan SQL 有意差异基线

<!-- sql-baseline:start -->
```tsv
```
<!-- sql-baseline:end -->
MD

# 系统架构与隔离边界

本文档基于 [run.py](../run.py) 与 [manager/](../manager) 源码说明多账号管理面板的进程编排机制、目录隔离模型、只读数据边界与本地存储结构。

![BilibiliDanmuRobot 多账号管理架构与数据边界](../assets/readme/architecture.svg)

## 1. 为什么需要目录隔离与进程编排

上游项目 [BilibiliDanmuRobot](https://github.com/xbclub/BilibiliDanmuRobot)（Go + Wails）单实例仅维护一套本地工作目录（可执行文件、`etc/bilidanmaku-api.yaml`、`token/`、`db/`、`logs/`）。要在同一台主机稳定运行多个 B 站弹幕机器人账号，必须为每个账号提供互不干扰的文件系统根目录与独立子进程。

本面板在**不修改上游机器人源码与配置文件**的前提下，于外层提供：

1. **目录骨架初始化**：基于 `data/template/` 创建 `accounts/<昵称>/` 独立根目录。
2. **脱离式子进程托管**：以各账号自身工作目录为 `cwd` 启动独立进程，面板退出不影响机器人运行。
3. **跨账号状态与只读数据聚合**：统一展示在线状态、配置文件、Token 登录态、最新日志与按自然月统计的盲盒盈亏。

---

## 2. 红线边界与数据所有权

为避免与上游 GUI 写入冲突或破坏用户手动调整的参数，面板严格划分读写权限：

| 目标文件 / 目录 | 访问权限 | 处理模块 | 行为约束 |
| --- | --- | --- | --- |
| `etc/bilidanmaku-api.yaml` | **严格只读** | [config_reader.py](../manager/config_reader.py) | 仅通过 `yaml.safe_load` 读取；新增账号时由 `account_manager.py` 使用 `shutil.copy2` 原样复制模板，绝不改写任何字段 |
| `db/sqliteDataBase.db` | **严格只读** | [blindbox_stats.py](../manager/blindbox_stats.py) | 优先以 SQLite 只读 URI（`?mode=ro`）打开，仅查询盲盒表 |
| `logs/applog/*` | **严格只读** | [log_viewer.py](../manager/log_viewer.py) | 通过 `os.path.basename` 限制路径穿越，仅读取末尾 `256 KB` |
| `token/bili_token.json` & `.txt` | **读写 + 校验** | [token_manager.py](../manager/token_manager.py) | 登录凭证允许读取与导入覆盖；敏感字段绝不写入操作日志 |
| `data/manager.db` | **面板独占读写** | [db.py](../manager/db.py) | 仅存储管理端注册表、进程状态快照与审计日志 |

> [!NOTE]
> `config_reader.py` 的 `_ci_get()` 采用键名大小写不敏感匹配，以同时兼容上游 `v1.3.8`（PascalCase + 中文注释）与 `v1.3.10+`（小写无注释）两种 `bilidanmaku-api.yaml` 格式，提取 `roomid`、`robotname`、`robotmode` 供总览缓存展示。

---

## 3. 目录隔离与便携路径解析

### 3.1 账号工作目录兼容

[paths.py](../manager/paths.py) 负责将数据库中的相对路径解析为运行时路径，使整个仓库文件夹可以直接移动至其他盘符或目录：

- **`account_dir(account)`**：若 `accounts.dir_path` 为相对路径（如 `accounts/<昵称>`），自动拼接到 `BASE_DIR`；若为历史导入的绝对路径则原样兼容，并在模块初始化时由 `account_manager.migrate_to_relative_paths()` 自动转为相对路径。
- **`workdir(account)`**：同时兼容两种目录布局：
  - **扁平布局**：`<account>/etc/bilidanmaku-api.yaml` 直接位于账号根目录。
  - **嵌套布局**：自动扫描一级子目录（如解压自带的 `GUI-.../` 目录），定位包含 `etc/bilidanmaku-api.yaml` 的子目录作为真实工作目录。

### 3.2 `data/manager.db` 表结构

由 [db.py](../manager/db.py) 的 `init_db()` 自动建表：

| 表名 | 主要字段 | 职责说明 |
| --- | --- | --- |
| `accounts` | `id`, `nickname`, `dir_path`, `version`, `exe_name`, `has_token`, `roomid`, `robotname`, `robotmode`, `created_at`, `updated_at` | 账号注册信息与只读配置摘要缓存；`exe_name` 默认 `GUI-BilibiliDanmuRobot.exe` |
| `process_state` | `account_id` (PK/FK), `pid`, `started_at`, `last_status` | 记录最近一次托管状态（`running` / `stopped` / `crashed`），级联删除（`ON DELETE CASCADE`） |
| `op_log` | `id`, `account_id`, `action`, `detail`, `created_at` | 操作审计记录（`create` / `start` / `stop` / `token_import` / `delete`） |

---

## 4. 进程编排、识别与看门狗

[process_manager.py](../manager/process_manager.py) 的核心实现：

1. **脱离父进程启动**：
   - Windows 使用 `creationflags = _DETACHED_PROCESS | _CREATE_NEW_PROCESS_GROUP`（`0x00000008 | 0x00000200`）。
   - 非 Windows 使用 `start_new_session=True`。
   - 标准输入/输出/错误均重定向至 `subprocess.DEVNULL`，避免阻塞或继承控制台句柄。
2. **基于可执行文件全路径的进程识别**：
   - `_scan_running()` 遍历 `psutil.process_iter(["pid", "exe"])` 并规范化路径（`os.path.normpath(p).lower()`）。
   - 即使账号是由用户手动双击账号目录内的 `.exe` 启动，只要可执行文件全路径匹配，面板也会准确识别为「运行」并允许停止或重启。
3. **停止与删除防护**：
   - `stop()` 先调用 `psutil.Process(pid).terminate()`，等待 `5` 秒超时后再调用 `kill()`。
   - `account_manager.delete_account()` 在删除目录前必须确认 `stop()` 成功且 `is_alive()` 为 `False`，否则中止删除并保留原目录与注册记录。
4. **可选崩溃自启看门狗**：
   - [run.py](../run.py) 与 [app.py](../manager/app.py) 启动时会拉起后台守护线程 `_watchdog_loop()`。
   - 当 `manager/config.py` 中 `WATCHDOG_ENABLED = True` 时，每隔 `WATCHDOG_INTERVAL`（默认 `30` 秒）检查 `process_state.last_status = 'running'` 的账号；若进程不在运行，则写入 `crashed` 状态并重新拉起。默认配置下 `WATCHDOG_ENABLED = False`（关闭）。

---

## 5. 日志只读与盲盒统计机制

### 5.1 日志查看器（`log_viewer.py`）

- 仅枚举并读取 `<workdir>/logs/applog/` 下的普通文件，按文件名降序排列。
- 读取前通过 `os.path.basename(name)` 清洗文件名防止目录穿越。
- 针对大日志文件仅 `seek` 至末尾 `256 KB` 读取并跳过可能截断的首行，随后按 `utf-8` → `gbk` → `latin-1` 依次解码，返回最后 `tail` 行（默认 `300` 行）。

### 5.2 盲盒盈亏统计（`blindbox_stats.py`）

- 按主播（单个 `account_id`）独立聚合，不跨账号混算。
- 扫描表名匹配 `^blind_\d+$` 的 SQLite 表，并显式跳过 `blind_3`（上游默认模板的空房间占位表）。
- 聚合字段说明：
  - **开盒次数**：`SUM(cnt)`
  - **成本**：`SUM(original_gift_price * cnt)`
  - **收入**：`SUM(price * cnt)`
  - **盈亏**：`SUM((price - original_gift_price) * cnt)`
- 原始数据单位为千分之一元（千鸟 / 电池），前端与统计接口通过 `PRICE_UNIT = 1000` 换算为人民币元显示。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://shieldcn.dev/header/graph.svg?title=BilibiliDanmuRobot+MultiAccount&subtitle=Local+Web+Manager+for+Isolated+Account+Directories+%26+Processes&logo=python&align=left&mode=dark" />
    <img alt="BilibiliDanmuRobot 多账号管理面板" src="https://shieldcn.dev/header/graph.svg?title=BilibiliDanmuRobot+MultiAccount&subtitle=Local+Web+Manager+for+Isolated+Account+Directories+%26+Processes&logo=python&align=left&mode=light" />
  </picture>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://shieldcn.dev/github/license/Hello-Moeka/BilibiliDanmuRobot-MultiAccount.svg?variant=secondary" alt="AGPL-3.0-only License" /></a>
  <a href="#快速开始"><img src="https://shieldcn.dev/badge/Python-3.10%2B-52525b.svg?variant=secondary&logo=python" alt="Python 3.10+" /></a>
  <a href="manager/requirements.txt"><img src="https://shieldcn.dev/badge/Flask-3.0%2B-52525b.svg?variant=secondary&logo=flask" alt="Flask 3.0+" /></a>
  <a href="start.bat"><img src="https://shieldcn.dev/badge/Platform-Windows-52525b.svg?variant=secondary" alt="Platform Windows" /></a>
</p>

<p align="center">
  面向 <a href="https://github.com/xbclub/BilibiliDanmuRobot">BilibiliDanmuRobot</a> 的本地多账号 Web 编排面板：为每个账号隔离独立工作目录与子进程，严守配置与数据库只读边界。
</p>

<p align="center">
  <a href="#核心功能">核心功能</a> · <a href="#系统架构">系统架构</a> · <a href="#快速开始">快速开始</a> · <a href="#使用流程">使用流程</a> · <a href="#延伸文档">延伸文档</a> · <a href="#许可证">许可证</a>
</p>

---

> [!IMPORTANT]
> **红线边界**：面板绝不改写任何账号的 `etc/bilidanmaku-api.yaml`（仅只读解析）；新增账号仅从 `data/template/` 原样复制默认配置与可执行文件，房间号与机器人参数均由用户在上游 GUI 内自行配置。`token/bili_token.json` 与 `.txt` 属于登录凭证，单独支持导入与登录态校验。

## 适合谁

- 需要在同一台电脑上同时运行多个 [BilibiliDanmuRobot](https://github.com/xbclub/BilibiliDanmuRobot)（Go + Wails）实例，并集中查看进程状态、日志与 Token 有效性的用户。
- 希望按自然月统计各主播盲盒开盒盈亏，同时要求管理工具绝不触碰或覆盖机器人业务配置的用户。

## 核心功能

| 模块 | 能力说明 | 对应实现 |
| --- | --- | --- |
| **账号建档与目录隔离** | 支持单个或批量创建账号目录骨架（`etc/`、`token/`、`db/`、`logs/applog/`），原样复制模板文件并记录相对路径，支持整体目录迁移 | [account_manager.py](manager/account_manager.py) · [paths.py](manager/paths.py) |
| **进程编排与看门狗** | 单个 / 批量启动、停止、重启；以脱离父进程方式拉起机器人，按可执行文件全路径扫描 PID（每 5 秒刷新）；可选崩溃自重启看门狗 | [process_manager.py](manager/process_manager.py) |
| **Token 管理与校验** | 读取或导入 JSON / `k=v;` 格式 Cookie（同步写入 `.json` 与 `.txt`），调用 B 站 `nav` 接口一键检测登录态是否过期 | [token_manager.py](manager/token_manager.py) |
| **配置与日志只读** | 大小写兼容解析 `etc/bilidanmaku-api.yaml`（`v1.3.8` / `v1.3.10+`）；末尾 `256 KB` 只读查看 `logs/applog/`（自动尝试 UTF-8 / GBK / Latin-1） | [config_reader.py](manager/config_reader.py) · [log_viewer.py](manager/log_viewer.py) |
| **盲盒盈亏看板** | 以 SQLite 只读模式（`?mode=ro`）读取各账号 `db/sqliteDataBase.db`，按主播与自然月统计开盒数、成本、收入与盈亏排行 | [blindbox_stats.py](manager/blindbox_stats.py) |

## 系统架构

上游机器人原生按单目录运行，本面板通过外层 `manager/` 编排层将控制台存储（`data/manager.db`、`data/template/`）与各账号隔离实例（`accounts/<昵称>/`）解耦：

![BilibiliDanmuRobot 多账号管理架构与数据边界](assets/readme/architecture.svg)

更深入的进程脱离标志、表结构、只读聚合公式与路径兼容说明请参阅 [docs/architecture.md](docs/architecture.md)。

## 目录结构

```text
BilibiliDanmuRobot多账号管理/
├── manager/                    # Flask Web 管理面板源码
│   ├── app.py                  # 页面路由与 REST API 入口
│   ├── account_manager.py      # 账号注册、批量建档、刷新与安全删除
│   ├── process_manager.py      # 脱离式进程启停、PID 扫描与可选看门狗
│   ├── token_manager.py        # bili_token.json/.txt 读写与 B 站 nav 校验
│   ├── blindbox_stats.py       # 盲盒数据库只读按月聚合
│   ├── config_reader.py        # YAML 只读解析（兼容新旧键名大小写）
│   ├── log_viewer.py           # logs/applog 只读 tail（防路径穿越）
│   ├── paths.py                # 相对路径与扁平/嵌套工作目录解析
│   ├── db.py / config.py       # data/manager.db 建表与全局配置
│   ├── templates/              # Bootstrap 5 + Chart.js 前端模板
│   └── requirements.txt        # Python 依赖清单
├── docs/                       # 二级核心文档
│   ├── architecture.md         # 系统架构、红线边界与存储结构
│   └── guide.md                # 操作指南、配置参数与 HTTP API 参考
├── assets/readme/              # README 架构图资源
├── data/                       # [运行时/不入库] manager.db 与 template/ 干净模板
├── accounts/                   # [运行时/不入库] 各账号独立工作目录
├── run.py                      # 面板启动入口（拉起看门狗、打开浏览器并运行 Flask）
├── start.bat                   # Windows 一键启动脚本（自动检查并安装缺失依赖）
└── LICENSE                     # GNU Affero General Public License v3.0
```

## 快速开始

### 前置要求

- **Python 3.10+**（安装时勾选加入系统 `PATH`）
- 准备好上游机器人可执行文件（`GUI-BilibiliDanmuRobot.exe`）与默认 `etc/bilidanmaku-api.yaml`，放入 `data/template/`

### 启动面板

- **方式一（推荐）**：直接双击根目录 [start.bat](start.bat)。脚本仅在缺少依赖时自动安装 `manager/requirements.txt`，随后启动服务。
- **方式二（手动命令行）**：

```powershell
pip install -r manager/requirements.txt
python run.py
```

启动后浏览器会自动打开 **http://127.0.0.1:8765**；关闭终端窗口或按 `Ctrl+C` 即停止管理面板（已启动的机器人子进程不受影响，会继续在后台独立运行）。

## 使用流程

1. **创建账号**：进入「新增账号」页（`/deploy`），确认模板就绪后输入单个昵称或批量昵称列表，自动生成隔离工作目录。
2. **首次配置**：回到总览页（`/`）点击「启动」打开机器人 GUI，在 GUI 内填写直播间房间号并扫码登录，随后回面板点击「刷新配置缓存」。
3. **运维监控**：勾选账号可批量启动/停止，状态圆点每 `5` 秒自动刷新；进入账号详情页（`/accounts/<id>`）可查看只读 YAML、导入/校验 Token 与查看日志。
4. **盲盒统计**：进入「盲盒盈亏」页（`/blindbox`）选择主播与年份，查看月度盈亏柱状图与各盲盒盈亏排行（金额单位为元，由原始千分单位 `÷ 1000` 换算）。

<details>
<summary>展开查看：技术栈依赖、config.py 默认参数与常用 API 速查</summary>

- **Python 依赖**（[manager/requirements.txt](manager/requirements.txt)）：`Flask>=3.0`、`PyYAML>=6.0`、`psutil>=5.9`、`requests>=2.31`
- **前端 CDN**（[manager/templates/base.html](manager/templates/base.html)）：`Bootstrap 5.3.3`、`Chart.js 4.4.1`（`cdn.jsdelivr.net`）
- **核心默认配置**（[manager/config.py](manager/config.py)）：
  - `HOST = "127.0.0.1"` / `PORT = 8765`
  - `DEFAULT_EXE_NAME = "GUI-BilibiliDanmuRobot.exe"`（可在 `manager.db` 的 `accounts.exe_name` 中切换为上游 `cli/bilidanmaku.go` 编译出的无头程序）
  - `WATCHDOG_ENABLED = False` / `WATCHDOG_INTERVAL = 30`（秒）
  - `PRICE_UNIT = 1000`
- **主要页面路由**：`/`（总览）、`/deploy`（新增账号）、`/accounts/<id>`（账号详情）、`/blindbox`（盲盒盈亏看板）；完整 JSON API 清单请参阅 [docs/guide.md](docs/guide.md)。

</details>

## 延伸文档

| 文档 | 内容摘要 |
| --- | --- |
| [docs/architecture.md](docs/architecture.md) | 进程脱离机制、只读边界、便携路径兼容与 SQLite 表结构详解 |
| [docs/guide.md](docs/guide.md) | 日常运维流程、CLI 无头模式切换、`config.py` 参数表与完整 HTTP API |

## 安全提示

> [!CAUTION]
> - 本面板默认仅绑定本地回环地址 `127.0.0.1:8765`，无内置登录鉴权，**请勿将其直接暴露到公网**。
> - 各账号 `token/bili_token.json` 与 `token/bili_token.txt` 包含真实 B 站 `SESSDATA` / `bili_jct` 等登录凭证，等同于账号密码，**切勿提交到仓库或外发给他人**（仓库 [.gitignore](.gitignore) 已默认忽略 `accounts/`、`data/` 与 `*.zip`）。

## 许可证

本仓库采用 **GNU Affero General Public License v3.0（`AGPL-3.0-only`）** 开源，完整条款见 [LICENSE](LICENSE)。面板源码与模板分发需同时遵守本仓库协议及上游项目 [xbclub/BilibiliDanmuRobot](https://github.com/xbclub/BilibiliDanmuRobot) 的开源许可。

# 操作指南、配置与本地 API 参考

本文档汇总日常使用流程、[manager/config.py](../manager/config.py) 配置参数、CLI 无头运行切换方式，以及 [manager/app.py](../manager/app.py) 提供的页面与 JSON 接口。

---

## 1. 环境准备与启动方式

### 1.1 前置要求

- **操作系统**：Windows（主要目标环境；[process_manager.py](../manager/process_manager.py) 对非 Windows 系统亦保留了 `start_new_session=True` 分支）
- **Python 版本**：`Python 3.10+`（需加入系统 `PATH`）
- **Python 依赖**（见 [manager/requirements.txt](../manager/requirements.txt)）：
  - `Flask>=3.0`
  - `PyYAML>=6.0`
  - `psutil>=5.9`
  - `requests>=2.31`
- **前端 CDN 依赖**（见 [manager/templates/base.html](../manager/templates/base.html)）：
  - `Bootstrap 5.3.3` 与 `Chart.js 4.4.1`（通过 `cdn.jsdelivr.net` 加载）

### 1.2 启动命令

- **方式一：Windows 一键脚本**
  双击根目录 [start.bat](../start.bat)。脚本为纯 ASCII 批处理，会自动设置 UTF-8 代码页（`chcp 65001`、`PYTHONUTF8=1`），检测 `flask` / `yaml` / `psutil` / `requests` 是否已安装（缺失时自动执行 `python -m pip install -r manager\requirements.txt`），随后运行 `python run.py`。
- **方式二：命令行手动启动**

  ```powershell
  pip install -r manager/requirements.txt
  python run.py
  ```

启动后 [run.py](../run.py) 会在 `1.5` 秒后自动打开浏览器访问 `http://127.0.0.1:8765`。关闭终端窗口或按 `Ctrl+C` 即停止 Web 服务（已脱离父进程运行的机器人子进程会继续保持运行）。

---

## 2. 日常使用流程

### 2.1 准备干净模板

1. 从上游 [BilibiliDanmuRobot](https://github.com/xbclub/BilibiliDanmuRobot) 获取机器人发行文件。
2. 将 `GUI-BilibiliDanmuRobot.exe`（文件名小写去除 `-` 后需包含 `guibilibilidanmurobot`）与默认 `etc/bilidanmaku-api.yaml` 放入 `data/template/` 目录。
3. 打开「新增账号」页（`/deploy`），页面会自动检测模板是否就绪。

### 2.2 新增账号与首次配置

1. 在 `/deploy` 页面填写账号昵称（支持单个新增，或按行/逗号分隔批量新增；昵称将作为 `accounts/<昵称>/` 目录名，不可包含 `\ / : * ? " < > |`，不可与现有账号重名）。
2. 程序自动建立 `etc/`、`token/`、`db/`、`logs/applog/` 骨架，并将模板可执行文件与默认 `bilidanmaku-api.yaml` 原样复制过去。
3. 回到总览页（`/`）点击「启动」，在弹出的机器人 GUI 中自行配置直播间房间号、机器人名称并扫码登录。
4. 回到面板点击「刷新配置缓存」，总览表即会同步显示只读解析出的房间号。

### 2.3 进程控制与无头 CLI 模式

- **总览监控**：总览页每 `5` 秒自动请求 `/api/accounts/status` 刷新运行状态圆点。
- **批量操作**：勾选多个账号后可点击「批量启动」或「批量停止」。
- **无头后台运行（可选）**：面板默认按 `DEFAULT_EXE_NAME` 启动 `GUI-BilibiliDanmuRobot.exe`。如需无弹窗的 CLI 模式，可将上游 `cli/bilidanmaku.go` 编译出的可执行文件放入对应账号工作目录，并将 `data/manager.db` 中 `accounts` 表对应记录的 `exe_name` 修改为该可执行文件名。

### 2.4 Token 导入与登录态校验

进入账号详情页（`/accounts/<id>`）切换到「Token 管理」标签：

- **导入 Token**：支持粘贴 JSON（`{"DedeUserID":"...","SESSDATA":"...","bili_jct":"..."}`）或 `k=v;` 文本格式，系统会同时写入 `token/bili_token.json` 与 `token/bili_token.txt` 以兼容上游程序。
- **校验登录态**：点击「校验登录态」，后端提取关键 Cookie 字段（`SESSDATA`、`bili_jct`、`DedeUserID`、`sid`、`DedeUserID__ckMd5`、`sec_ck`）请求 `https://api.bilibili.com/x/web-interface/nav`，返回当前登录 UID 与用户名或过期提示（`code == -101`）。

### 2.5 盲盒盈亏看板

进入 `/blindbox` 页面：

- 下拉选择主播账号与年份（可选「全部」或按存在数据的年份过滤）。
- 查看总开盒数、总成本、总收入、总盈亏、月度盈亏柱状图（正盈利为绿色，负亏损为红色）以及各盲盒名称的盈亏排行。

---

## 3. 全局配置参数（`manager/config.py`）

所有参数定义在 [manager/config.py](../manager/config.py)，修改后重启面板生效：

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `DEFAULT_EXE_NAME` | `"GUI-BilibiliDanmuRobot.exe"` | 新增账号时写入 `accounts.exe_name` 的默认可执行文件名 |
| `HOST` | `"127.0.0.1"` | Flask 监听地址；默认仅绑定回环地址以保护本地 Token |
| `PORT` | `8765` | Flask 监听端口 |
| `BILIBILI_NAV_API` | `"https://api.bilibili.com/x/web-interface/nav"` | B 站登录态校验接口地址 |
| `PRICE_UNIT` | `1000` | 盲盒金额换算分母（`1000 = 1 元`） |
| `WATCHDOG_ENABLED` | `False` | 是否开启崩溃自重启看门狗 |
| `WATCHDOG_INTERVAL` | `30` | 看门狗轮询间隔（秒） |

---

## 4. Web 页面与 HTTP API 清单

### 4.1 页面路由

| 方法 & 路径 | 说明 |
| --- | --- |
| `GET /` | 账号总览页（账号列表、实时进程状态、单个与批量启停、刷新缓存） |
| `GET /deploy` | 新增账号页（模板就绪检测、单个新增、批量新增） |
| `GET /accounts/<int:account_id>` | 账号详情页（只读 YAML 配置、Token 导入与校验、日志 tail 查看） |
| `GET /blindbox` | 盲盒盈亏看板（按主播与年份查看月度趋势与盲盒排行） |

### 4.2 JSON API

| 方法 & 路径 | 请求参数 / Body | 说明 |
| --- | --- | --- |
| `GET /api/accounts` | — | 返回全部账号及当前 `running`、`pid` 状态 |
| `POST /api/accounts/create` | JSON `{ "nickname": "...", "auto_start": false }` | 单个新增账号并复制模板 |
| `POST /api/accounts/create-batch` | JSON `{ "nicknames": "a\nb" }` | 批量新增账号（支持换行或逗号分隔） |
| `POST /api/accounts/refresh` | — | 刷新所有账号的只读 YAML 与 Token 存在状态缓存 |
| `POST /api/accounts/<id>/refresh` | — | 刷新单个账号配置与 Token 缓存 |
| `POST /api/accounts/<id>/delete` | Query `?purge=1`（默认）或 `?purge=0` | 先停止进程，成功后再删除账号；`purge=0` 时保留磁盘目录 |
| `POST /api/accounts/<id>/start` | — | 启动指定账号进程 |
| `POST /api/accounts/<id>/stop` | — | 停止指定账号进程 |
| `POST /api/accounts/<id>/restart` | — | 停止后等待 1 秒再启动 |
| `POST /api/accounts/batch` | JSON `{ "ids": [1, 2], "action": "start" \| "stop" }` | 批量启停选定账号 |
| `GET /api/accounts/status` | — | 扫描全部已注册账号的实时进程状态 |
| `GET /api/accounts/<id>/config` | — | 只读返回 `etc/bilidanmaku-api.yaml` 解析结果 |
| `GET /api/accounts/<id>/token` | — | 读取当前 `bili_token.json` 与 `bili_token.txt` |
| `POST /api/accounts/<id>/token` | JSON `{ "raw": "..." }` | 导入 JSON 或 `k=v;` 文本并同步写入 `.json` 与 `.txt` |
| `GET /api/accounts/<id>/login-check` | — | 调用 B 站 `nav` 接口校验当前 Token 登录态 |
| `GET /api/accounts/<id>/logs` | Query `?name=<file>&tail=300` | 不传 `name` 时返回日志文件列表；传入时返回末尾 `tail` 行 |
| `GET /api/blindbox` | Query `?account_id=<id>&year=<yyyy>` | 返回主播下拉列表与指定主播的月度统计及盲盒排行 |

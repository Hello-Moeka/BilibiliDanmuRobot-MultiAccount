# BilibiliDanmuRobot 多账号管理面板

基于 [BilibiliDanmuRobot](https://github.com/xbclub/BilibiliDanmuRobot)（Go + Wails 的 B 站弹幕机器人）的多账号本地 Web 管理辅助程序，用 **Python + Flask** 实现，便于批量部署与运维。

> 原项目不原生支持多账号，每账号需一份独立工作目录（exe + `etc/bilidanmaku-api.yaml` + `token/` + `db/` + `logs/`）+ 各自运行一个 exe。本面板在其之上做目录隔离与进程编排。

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="多账号面板将独立工作目录映射到进程状态，并展示只读统计边界。">
</p>

## 适合谁

- 一台机器要跑多个弹幕机器人账号，需要统一看进程、日志与 Token 状态的人
- 想按自然月看盲盒盈亏，但绝不希望面板改动机器人配置的人

## 核心功能

1. **新增账号** —— 自动建新目录 + 从模板复制项目文件（exe + 默认 yaml + 目录骨架）。**不写配置、不写 Token**；创建后启动 GUI，由你在 GUI 内自行填写房间号并扫码登录。
2. **进程启停监控** —— 单个 / 批量启动、停止、重启；状态实时刷新；可选看门狗崩溃自重启。
3. **Token 管理** —— 查看 / 导入 B 站 cookie（`token/bili_token.json` + `.txt`），一键校验登录态是否过期。
4. **盲盒盈亏看板** — 按自然月统计各账号盲盒盈亏（只读 `db/sqliteDataBase.db`），月度趋势图 + 账号 / 盲盒名排行。

### 红线约束

- 管理面板绝不修改任何账号的 `etc/bilidanmaku-api.yaml`，只读查看。
- 新增账号复制的是模板默认 yaml 原样副本（`RoomId:3`），不做字段改写；房间号等由 GUI 写入。
- Token 文件属凭证而非“配置文件”，Token 管理允许读写。

## 目录结构

```text
BilibiliDanmuRobot多账号管理/
├── manager/          # 管理面板源码
│   ├── app.py        # Flask 入口与路由
│   ├── account_manager.py     # 账号注册/新增/刷新/删除
│   ├── process_manager.py     # 进程启停/监控/看门狗
│   ├── token_manager.py       # Token 读写/导入/登录态校验
│   ├── blindbox_stats.py      # 盲盒盈亏按自然月统计
│   ├── config_reader.py       # 只读解析 yaml（绝不写）
│   ├── log_viewer.py          # 日志只读 tail
│   ├── db.py / config.py
│   ├── templates/  static/
│   └── requirements.txt
├── data/
│   ├── manager.db    # 账号注册表/操作日志
│   └── template/     # 干净模板（供新增账号复制）
├── accounts/         # 各账号工作目录（导入/新增生成）
├── run.py
├── start.bat
└── README.md
```

## 快速开始

1. 确保已装 **Python 3.10+** 并在 PATH。
2. 双击 `start.bat`（首次会自动 `pip install -r manager/requirements.txt`），或手动：

   ```text
   pip install -r manager/requirements.txt
   python run.py
   ```

3. 浏览器打开 **http://127.0.0.1:8765**

依赖原文：`Flask>=3.0`、`PyYAML>=6.0`、`psutil>=5.9`、`requests>=2.31`。前端 Bootstrap 5 + Chart.js 走 CDN。

## 使用流程

### 新增账号

- 确认 `data/template/` 内有新版 exe 与默认 `etc/bilidanmaku-api.yaml`。
- 「新增账号」页：填昵称 → 创建。程序自动建目录、复制 exe 与默认配置。
- 回到总览点「启动」打开 GUI → 在 GUI 内填写房间号 → 扫码登录。
- 回面板点「刷新配置缓存」即可在总览看到刚配置的房间号。

### 进程管理

- 总览勾选多个账号 → 批量启动 / 停止；或单行启动 / 停止 / 重启。状态徽章每 5 秒自动刷新。
- 默认启动 GUI 版 exe（会弹窗，同手动双击）。如需无头后台运行，可把 CLI 版二进制（`cli/bilidanmaku.go` 编译产物）重命名后放入账号目录并在面板内改 `exe_name`。

### Token 管理

- 账号详情 → 「Token 管理」标签：粘贴 JSON 或 `k=v;` 文本导入；点「校验登录态」调 B 站接口判断是否过期。

### 盲盒盈亏看板

- 「盲盒盈亏」页：默认显示全部月份汇总；可按年份筛选。月度盈亏柱状图（正绿负红）、账号盈亏排行、盲盒名盈亏排行。金额单位为元（原始千鸟 / 电池 ÷ 1000）。

## 安全提示

- 面板仅绑定 `127.0.0.1`，不对外暴露。Token 文件含真实 B 站 `SESSDATA` / `bili_jct`，等同于账号凭证，**切勿外发**。

## 许可证

原仓库含 `LICENSE`（GNU Affero General Public License v3.0 / `AGPL-3.0-only`）。面板源码与模板分发以该 LICENSE 与上游 [BilibiliDanmuRobot](https://github.com/xbclub/BilibiliDanmuRobot) 许可为准。

"""账号注册、新增账号（建目录+复制模板）、刷新缓存。

红线：新增账号只复制模板的默认 yaml 原样副本，绝不改写配置字段；
      管理器不修改任何账号的 bilidanmaku-api.yaml。
"""
import os
import re
import shutil
from datetime import datetime

import config_reader
import paths
from config import ACCOUNTS_DIR, BASE_DIR, DEFAULT_EXE_NAME, TEMPLATE_DIR
from db import get_conn, init_db, log_op

# 路径非法字符（Windows）
_ILLEGAL = re.compile(r'[\\/:*?"<>|]')


# --------------------------------------------------------------------------- #
# 辅助
# --------------------------------------------------------------------------- #
def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# --------------------------------------------------------------------------- #
# 账号查询
# --------------------------------------------------------------------------- #
def list_accounts():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM accounts ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_account(account_id):
    conn = get_conn()
    row = conn.execute("SELECT * FROM accounts WHERE id=?", (account_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# --------------------------------------------------------------------------- #
# 模板定位
# --------------------------------------------------------------------------- #
def _find_template_files():
    """在 data/template/ 下定位机器人 exe / yaml。返回 dict，可能为空。"""
    result = {"exe": None, "yaml": None}
    for root, _dirs, files in os.walk(TEMPLATE_DIR):
        for fn in files:
            full = os.path.join(root, fn)
            low = fn.lower()
            if low.endswith(".exe") and "guibilibilidanmurobot" in low.replace("-", ""):
                result["exe"] = full
            elif low == "bilidanmaku-api.yaml":
                result["yaml"] = full
    return result


# --------------------------------------------------------------------------- #
# 新增账号（建目录 + 复制模板，不写配置/不写 token）
# --------------------------------------------------------------------------- #
def _validate_nickname(nickname):
    if not nickname or not nickname.strip():
        return "昵称不能为空"
    nick = nickname.strip()
    if _ILLEGAL.search(nick):
        return "昵称含非法字符 \\ / : * ? \" < > |"
    # 不能与已存在目录或注册表重名
    conn = get_conn()
    row = conn.execute("SELECT id FROM accounts WHERE nickname=?", (nick,)).fetchone()
    conn.close()
    if row:
        return f"昵称已存在：{nick}"
    if os.path.exists(os.path.join(ACCOUNTS_DIR, nick)):
        return f"目录已存在：{nick}"
    return None


def create_account(nickname, auto_start=False):
    """新增账号：自动建目录骨架 + 从模板复制 exe 与默认 yaml（原样不改）+ 注册。

    不写配置、不写 token；首次启动 GUI 由用户自行配置 roomid/扫码登录。
    """
    err = _validate_nickname(nickname)
    if err:
        return {"ok": False, "msg": err}
    nick = nickname.strip()

    # 确保模板就绪
    tfiles = _find_template_files()
    if not tfiles["exe"] or not tfiles["yaml"]:
        return {"ok": False, "msg": "模板未就绪，请将机器人 exe 和 bilidanmaku-api.yaml 放入 data/template/"}

    dest_root = os.path.join(ACCOUNTS_DIR, nick)
    # 建目录骨架
    for sub in ("etc", "token", "db", os.path.join("logs", "applog")):
        os.makedirs(os.path.join(dest_root, sub), exist_ok=True)
    # 复制 exe（保留元数据）
    shutil.copy2(tfiles["exe"], os.path.join(dest_root, os.path.basename(tfiles["exe"])))
    # 复制默认 yaml 原样（不改字段）
    shutil.copy2(tfiles["yaml"], os.path.join(dest_root, "etc", "bilidanmaku-api.yaml"))
    now = _now()
    conn = get_conn()
    conn.execute(
        "INSERT INTO accounts(nickname,dir_path,exe_name,has_token,roomid,robotname,robotmode,created_at,updated_at) VALUES(?,?,?,0,NULL,NULL,NULL,?,?)",
        (nick, os.path.relpath(dest_root, BASE_DIR), DEFAULT_EXE_NAME, now, now),
    )
    conn.commit()
    aid = conn.execute("SELECT id FROM accounts WHERE nickname=?", (nick,)).fetchone()["id"]
    conn.close()
    log_op(aid, "create", f"新增账号目录 {dest_root}")

    result = {"ok": True, "id": aid, "nickname": nick, "dir_path": dest_root}
    if auto_start:
        # 延迟导入避免循环依赖
        import process_manager
        process_manager.start(get_account(aid))
    return result


def create_accounts_batch(nicknames):
    """批量新增。返回 {success:[...], failed:[{nickname, msg}]}。"""
    success, failed = [], []
    for nick in nicknames:
        nick = nick.strip()
        if not nick:
            continue
        r = create_account(nick)
        if r["ok"]:
            success.append(nick)
        else:
            failed.append({"nickname": nick, "msg": r["msg"]})
    return {"success": success, "failed": failed}


# --------------------------------------------------------------------------- #
# 刷新缓存（只读重读 yaml，不写文件）
# --------------------------------------------------------------------------- #
def refresh_account(account_id):
    acc = get_account(account_id)
    if not acc:
        return {"ok": False, "msg": "账号不存在"}
    s = config_reader.get_summary(acc)
    # 同时刷新 has_token
    import token_manager
    has_token = token_manager.has_token(acc)
    conn = get_conn()
    conn.execute(
        "UPDATE accounts SET roomid=?,robotname=?,robotmode=?,has_token=?,updated_at=? WHERE id=?",
        (str(s["roomid"]) if s["roomid"] is not None else None, s["robotname"], s["robotmode"], 1 if has_token else 0, _now(), account_id),
    )
    conn.commit()
    conn.close()
    return {"ok": True, **s, "has_token": has_token}


def refresh_all():
    conn = get_conn()
    rows = conn.execute("SELECT id FROM accounts").fetchall()
    conn.close()
    n = 0
    for r in rows:
        refresh_account(r["id"])
        n += 1
    return {"ok": True, "msg": f"已刷新 {n} 个账号"}


# --------------------------------------------------------------------------- #
# 删除账号
# --------------------------------------------------------------------------- #
def delete_account(account_id, purge_files=True):
    """删除账号。默认同步删除项目目录（含 exe/配置/Token/db/日志）。"""
    acc = get_account(account_id)
    if not acc:
        return {"ok": False, "msg": "账号不存在"}
    # 必须确认机器人已经退出；停止失败时保留注册记录和账号目录。
    import process_manager
    try:
        stop_result = process_manager.stop(acc)
        if not stop_result.get("ok"):
            return {"ok": False, "msg": f"停止机器人失败，账号目录已保留：{stop_result.get('msg', '未知错误')}"}
        if process_manager.is_alive(acc):
            return {"ok": False, "msg": "机器人进程仍在运行，账号目录已保留；请先手动停止后重试"}
    except Exception as e:
        return {"ok": False, "msg": f"无法确认机器人已停止，账号目录已保留：{e}"}

    abs_dir = paths.account_dir(acc)
    if purge_files and os.path.exists(abs_dir):
        try:
            shutil.rmtree(abs_dir)
        except Exception as e:
            return {"ok": False, "msg": f"机器人已停止，但账号目录删除失败，账号记录已保留：{e}"}

    conn = get_conn()
    conn.execute("DELETE FROM accounts WHERE id=?", (account_id,))
    conn.commit()
    conn.close()
    log_op(account_id, "delete", f"purge={purge_files} dir={abs_dir}")
    return {"ok": True, "msg": f"已删除 {acc['nickname']}（{ '并移除目录' if purge_files else '保留目录' }）"}


def migrate_to_relative_paths():
    """一次性迁移：把 accounts.dir_path 中的绝对路径转为相对 BASE_DIR 的相对路径。

    使已导入的旧数据也能随项目整体迁移到任意目录/盘符。
    """
    conn = get_conn()
    rows = conn.execute("SELECT id, dir_path FROM accounts").fetchall()
    changed = 0
    for r in rows:
        p = r["dir_path"]
        if p and os.path.isabs(p):
            try:
                rel = os.path.relpath(p, BASE_DIR)
                conn.execute("UPDATE accounts SET dir_path=? WHERE id=?", (rel, r["id"]))
                changed += 1
            except Exception:
                pass
    conn.commit()
    conn.close()
    return changed


# 初始化
init_db()
migrate_to_relative_paths()

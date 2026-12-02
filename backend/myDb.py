"""
数据库访问层：只写 SQL，不判断业务规则

约定：
- 每个函数自己开连接、自己关（with 语句），避免多线程共用连接报错
- 金额一律用"分"（整数），避免浮点误差
- 返回 sqlite3.Row 或 Row 列表，交给 main.py 转成 JSON
"""

import sqlite3
from pathlib import Path

# 用 __file__ 定位，保证在哪个目录启动都连同一个库
DB_PATH = Path(__file__).parent / "database.db"

# 允许通过 db_update_application 修改的字段（白名单，防 SQL 注入）
APP_UPDATE_FIELDS = {"status", "approved_cents", "actual_cents", "title", "amount_cents", "reason"}


def get_conn():
    """新建一个连接；row_factory 让查询结果能按列名取值。"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")   # 打开外键检查
    return conn


def init_db():
    """启动时建表；已存在就跳过，所以可以反复调用。"""
    with get_conn() as conn:
        # 用户表：role 用来区分身份（Admin / Member / Teacher / Finance）
        conn.execute("""
        CREATE TABLE IF NOT EXISTS user (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Member'
        )
        """)

        # 项目表：预算用"分"存；owner 是负责老师的用户名
        conn.execute("""
        CREATE TABLE IF NOT EXISTS project (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            budget_cents INTEGER NOT NULL,
            owner TEXT NOT NULL
        )
        """)

        # 申请表：三个金额分开存（申请 / 批准 / 实际），状态用字符串
        conn.execute("""
        CREATE TABLE IF NOT EXISTS application (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id INTEGER NOT NULL,
            applicant TEXT NOT NULL,
            title TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            approved_cents INTEGER,
            actual_cents INTEGER,
            status TEXT NOT NULL DEFAULT 'DRAFT',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (project_id) REFERENCES project(id)
        )
        """)

        # 兼容旧库：早期 user 表没有 role 列，这里自动补上
        cols = [row[1] for row in conn.execute("PRAGMA table_info(user)")]
        if "role" not in cols:
            conn.execute(
                "ALTER TABLE user ADD COLUMN role TEXT NOT NULL DEFAULT 'Member'"
            )

        # 兼容旧库：登录凭证列
        if "token" not in cols:
            conn.execute("ALTER TABLE user ADD COLUMN token TEXT")

        # 兼容旧库：取消/拒绝原因
        app_cols = [row[1] for row in conn.execute("PRAGMA table_info(application)")]
        if "reason" not in app_cols:
            conn.execute("ALTER TABLE application ADD COLUMN reason TEXT")

        # 项目成员关联：一个成员可以参加多个项目
        conn.execute("""
        CREATE TABLE IF NOT EXISTS project_member (
            project_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            PRIMARY KEY (project_id, username),
            FOREIGN KEY (project_id) REFERENCES project(id)
        )
        """)

        # 项目财务关联：财务只处理分配给自己的项目
        conn.execute("""
        CREATE TABLE IF NOT EXISTS project_finance (
            project_id INTEGER NOT NULL,
            username TEXT NOT NULL,
            PRIMARY KEY (project_id, username),
            FOREIGN KEY (project_id) REFERENCES project(id)
        )
        """)

        conn.commit()


# ---------- user ----------

def dbfind(username):
    """按用户名查用户；查不到返回 None。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM user WHERE username = ?", (username,)
        ).fetchone()


def dbadd(username, password, role="Member"):
    """新增用户（练习/初始化用）。"""
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO user (username, password, role) VALUES (?, ?, ?)",
            (username, password, role)
        )
        conn.commit()


def db_list_users():
    """账号列表；只取 id/username/role，不返回密码。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT id, username, role FROM user ORDER BY id"
        ).fetchall()


def db_set_token(username, token):
    """登录成功后保存凭证；同一账号只有最新一个有效。"""
    with get_conn() as conn:
        conn.execute(
            "UPDATE user SET token = ? WHERE username = ?", (token, username)
        )
        conn.commit()


def db_clear_token(username):
    """退出登录：让凭证失效。"""
    with get_conn() as conn:
        conn.execute(
            "UPDATE user SET token = NULL WHERE username = ?", (username,)
        )
        conn.commit()


def db_find_by_token(token):
    """根据凭证反查用户；查不到返回 None。"""
    if not token:
        return None
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM user WHERE token = ?", (token,)
        ).fetchone()


# ---------- project ----------

def db_add_project(name, budget_cents, owner):
    """新建项目，返回新项目的 id。"""
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO project (name, budget_cents, owner) VALUES (?, ?, ?)",
            (name, budget_cents, owner)
        )
        conn.commit()
        return cur.lastrowid


def db_list_projects():
    """全部项目，按 id 升序。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM project ORDER BY id"
        ).fetchall()


def db_get_project(project_id):
    """单个项目；不存在返回 None。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM project WHERE id = ?", (project_id,)
        ).fetchone()


def db_list_projects_by_owner(owner):
    """某个老师负责的项目（老师端按范围过滤时用）。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM project WHERE owner = ? ORDER BY id", (owner,)
        ).fetchall()


# ---------- project_member：成员与项目的关联 ----------

def db_add_project_member(project_id, username):
    """把成员加入项目；已存在则忽略。"""
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO project_member (project_id, username) VALUES (?, ?)",
            (project_id, username)
        )
        conn.commit()


def db_remove_project_member(project_id, username):
    with get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM project_member WHERE project_id = ? AND username = ?",
            (project_id, username)
        )
        conn.commit()
        return cur.rowcount > 0


def db_list_project_members(project_id):
    """某项目的成员用户名列表。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT username FROM project_member WHERE project_id = ? ORDER BY username",
            (project_id,)
        ).fetchall()


def db_is_project_member(project_id, username):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM project_member WHERE project_id = ? AND username = ?",
            (project_id, username)
        ).fetchone()
        return row is not None


def db_list_member_projects(username):
    """某成员参加的项目列表。"""
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT p.* FROM project p
            JOIN project_member m ON m.project_id = p.id
            WHERE m.username = ?
            ORDER BY p.id
            """,
            (username,)
        ).fetchall()


# ---------- project_finance：财务与项目的关联 ----------

def db_add_project_finance(project_id, username):
    """把财务分配到项目；已存在则忽略。"""
    with get_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO project_finance (project_id, username) VALUES (?, ?)",
            (project_id, username)
        )
        conn.commit()


def db_list_project_finances(project_id):
    """某项目分配的财务用户名列表。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT username FROM project_finance WHERE project_id = ? ORDER BY username",
            (project_id,)
        ).fetchall()


def db_list_finance_projects(username):
    """某财务被分配的项目列表。"""
    with get_conn() as conn:
        return conn.execute(
            """
            SELECT p.* FROM project p
            JOIN project_finance f ON f.project_id = p.id
            WHERE f.username = ?
            ORDER BY p.id
            """,
            (username,)
        ).fetchall()


# ---------- application ----------

def db_add_application(project_id, applicant, title, amount_cents, status="DRAFT"):
    """新建申请单，返回新申请的 id；默认是草稿。"""
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO application (project_id, applicant, title, amount_cents, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (project_id, applicant, title, amount_cents, status)
        )
        conn.commit()
        return cur.lastrowid


def db_get_application(app_id):
    """单条申请；不存在返回 None。"""
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM application WHERE id = ?", (app_id,)
        ).fetchone()


def db_list_applications(applicant=None, status=None, project_ids=None):
    """
    按条件查询申请单，三个条件都可省略：
    - applicant：只查某人提交的
    - status：只查某个状态，如 PENDING_L1
    - project_ids：只查这些项目里的（老师/财务按项目范围查看）
    """
    sql = "SELECT * FROM application WHERE 1 = 1"
    params = []

    if applicant is not None:
        sql += " AND applicant = ?"
        params.append(applicant)

    if status is not None:
        sql += " AND status = ?"
        params.append(status)

    if project_ids:
        # 按 id 列表过滤：IN (?, ?, ?)
        placeholders = ", ".join("?" * len(project_ids))
        sql += f" AND project_id IN ({placeholders})"
        params.extend(project_ids)

    sql += " ORDER BY id DESC"      # 最新提交的排最前

    with get_conn() as conn:
        return conn.execute(sql, params).fetchall()


def db_update_application(app_id, **fields):
    """
    修改申请单的部分字段，只接受 APP_UPDATE_FIELDS 里的白名单字段。
    返回是否真的改到了行（用于区分"成功"和"id 不存在"）。
    """
    updates = {k: v for k, v in fields.items() if k in APP_UPDATE_FIELDS}
    if not updates:
        return False

    # 只把白名单字段拼进 SQL，值仍用占位符传，避免注入
    sets = ", ".join(f"{k} = ?" for k in updates)
    params = list(updates.values()) + [app_id]

    with get_conn() as conn:
        cur = conn.execute(
            f"UPDATE application SET {sets} WHERE id = ?", params
        )
        conn.commit()
        return cur.rowcount > 0


def db_project_summary(project_id):
    """
    计算项目经费：总预算 / 冻结 / 已使用 / 可用。

    口径：
    - 待审批(PENDING_L1)：冻结"申请金额"（提交时就占住）
    - 已批准(APPROVED) ：冻结"批准金额"（减额后差额自动释放）
    - 已结算(SETTLED)  ：计入"已使用"的实际金额
    """
    with get_conn() as conn:
        project = conn.execute(
            "SELECT budget_cents FROM project WHERE id = ?", (project_id,)
        ).fetchone()

        if project is None:
            return None

        pending = conn.execute(
            "SELECT COALESCE(SUM(amount_cents), 0) FROM application "
            "WHERE project_id = ? AND status = 'PENDING_L1'", (project_id,)
        ).fetchone()[0]

        approved = conn.execute(
            "SELECT COALESCE(SUM(approved_cents), 0) FROM application "
            "WHERE project_id = ? AND status = 'APPROVED'", (project_id,)
        ).fetchone()[0]

        used = conn.execute(
            "SELECT COALESCE(SUM(actual_cents), 0) FROM application "
            "WHERE project_id = ? AND status = 'SETTLED'", (project_id,)
        ).fetchone()[0]

    frozen = pending + approved

    return {
        "project_id": project_id,
        "budget": project["budget_cents"],
        "frozen": frozen,
        "used": used,
        "available": project["budget_cents"] - frozen - used,
    }


def db_delete_application(app_id):
    """物理删除一条申请；返回是否删到了行。"""
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM application WHERE id = ?", (app_id,))
        conn.commit()
        return cur.rowcount > 0

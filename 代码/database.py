import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "data", "marketing.db")
PRODUCTS_PATH = os.path.join(os.path.dirname(__file__), "data", "products.json")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_name TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            total_duration REAL,
            total_tokens INTEGER DEFAULT 0,
            status TEXT DEFAULT 'running'
        );

        CREATE TABLE IF NOT EXISTS step_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER NOT NULL,
            step_name TEXT NOT NULL,
            input_summary TEXT,
            output_summary TEXT,
            duration REAL,
            token_usage INTEGER DEFAULT 0,
            status TEXT DEFAULT 'success',
            FOREIGN KEY (run_id) REFERENCES workflow_runs(id)
        );

        CREATE TABLE IF NOT EXISTS generated_content (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER NOT NULL,
            platform TEXT NOT NULL,
            title TEXT,
            body TEXT,
            tags TEXT,
            cta TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (run_id) REFERENCES workflow_runs(id)
        );
    """)
    conn.commit()
    conn.close()


def create_run(product_name: str) -> int:
    conn = get_conn()
    cursor = conn.execute(
        "INSERT INTO workflow_runs (product_name, status) VALUES (?, 'running')",
        (product_name,)
    )
    run_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return run_id


def update_run(run_id: int, duration: float, tokens: int, status: str):
    conn = get_conn()
    conn.execute(
        "UPDATE workflow_runs SET total_duration=?, total_tokens=?, status=? WHERE id=?",
        (duration, tokens, status, run_id)
    )
    conn.commit()
    conn.close()


def log_step(run_id: int, step_name: str, input_summary: str,
             output_summary: str, duration: float, tokens: int, status: str = "success"):
    conn = get_conn()
    conn.execute(
        "INSERT INTO step_logs (run_id, step_name, input_summary, output_summary, duration, token_usage, status) VALUES (?,?,?,?,?,?,?)",
        (run_id, step_name, input_summary, output_summary, duration, tokens, status)
    )
    conn.commit()
    conn.close()


def save_content(run_id: int, platform: str, title: str, body: str, tags: str, cta: str):
    conn = get_conn()
    conn.execute(
        "INSERT INTO generated_content (run_id, platform, title, body, tags, cta) VALUES (?,?,?,?,?,?)",
        (run_id, platform, title, body, tags, cta)
    )
    conn.commit()
    conn.close()


def get_run_history(limit: int = 10):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM workflow_runs ORDER BY id DESC LIMIT ?",
        (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_run_stats():
    conn = get_conn()
    row = conn.execute("""
        SELECT
            COUNT(*) as total_runs,
            SUM(CASE WHEN status='success' THEN 1 ELSE 0 END) as success_runs,
            AVG(total_duration) as avg_duration,
            AVG(total_tokens) as avg_tokens
        FROM workflow_runs
    """).fetchone()
    conn.close()
    return dict(row) if row else {"total_runs": 0, "success_runs": 0, "avg_duration": 0, "avg_tokens": 0}


def load_products():
    with open(PRODUCTS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    init_db()
    print("数据库初始化完成")

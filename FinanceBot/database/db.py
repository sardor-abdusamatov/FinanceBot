from datetime import datetime
import sqlite3
from typing import Any


class Database:
    def __init__(self, db_path: str = "spendify.db") -> None:
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    telegram_id INTEGER UNIQUE NOT NULL,
                    username TEXT
                );
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    amount INTEGER NOT NULL,
                    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
                );
                """
            )

    def ensure_user(self, telegram_id: int, username: str | None) -> int:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (telegram_id, username)
                VALUES (?, ?)
                ON CONFLICT(telegram_id) DO UPDATE SET username = excluded.username;
                """,
                (telegram_id, username),
            )
            row = conn.execute(
                "SELECT id FROM users WHERE telegram_id = ?;",
                (telegram_id,),
            ).fetchone()
            return int(row["id"])

    def add_transaction(
        self, telegram_id: int, username: str | None, amount: int, tx_type: str
    ) -> None:
        user_id = self.ensure_user(telegram_id, username)
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO transactions (user_id, amount, type, created_at)
                VALUES (?, ?, ?, ?);
                """,
                (user_id, amount, tx_type, created_at),
            )

    def get_summary(self, telegram_id: int, username: str | None) -> dict[str, int]:
        user_id = self.ensure_user(telegram_id, username)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT type, COALESCE(SUM(amount), 0) AS total
                FROM transactions
                WHERE user_id = ?
                GROUP BY type;
                """,
                (user_id,),
            ).fetchall()

        totals = {"income": 0, "expense": 0}
        for row in rows:
            totals[str(row["type"])] = int(row["total"])

        income = totals["income"]
        expense = totals["expense"]
        return {
            "income": income,
            "expense": expense,
            "balance": income - expense,
        }

    def get_history(
        self, telegram_id: int, username: str | None, limit: int = 10
    ) -> list[dict[str, Any]]:
        user_id = self.ensure_user(telegram_id, username)
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT amount, type, created_at
                FROM transactions
                WHERE user_id = ?
                ORDER BY id DESC
                LIMIT ?;
                """,
                (user_id, limit),
            ).fetchall()

        return [
            {
                "amount": int(row["amount"]),
                "type": str(row["type"]),
                "created_at": str(row["created_at"]),
            }
            for row in rows
        ]
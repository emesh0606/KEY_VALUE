import sqlite3
from typing import Union
from datetime import datetime, timezone
import time


class KVStore:
    """SQLite3にkey-value方式でデータを記録するラッパー"""
    GET = "SELECT value FROM kv WHERE key = ?"
    SET = "INSERT OR REPLACE INTO kv VALUES (?, ?)"

    def __init__(self, path: str):
        self.conn = sqlite3.connect(path)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS kv (
                key TEXT PRIMARY KEY,
                value BLOB
            ) WITHOUT ROWID
        """)

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def __setitem__(self, key: str, value: Union[bytes, str, int, float]):
        """db["key"] = value の形式で保存
        * obj[key] = valueと書くと__setitem__が呼ばれ、内部的にdb.__setitem__("key", value)と解釈してくれる。
        """
        self.set(key, value)

    def set(self, key: str, value: Union[bytes, str, int, float]):
        '''
        DBを挿入（値が更新された場合には更新）する
        '''
        self.conn.execute(self.SET, (key, value))
        self.conn.commit()

    def set_now(self, key: str):
        '''
        DBを挿入（値が更新された場合には更新）する。
        valueに今の時間（Unixタイムスタンプ・秒）を自動挿入する。
        '''
        now_ts = int(time.time())
        self.set(key, now_ts)
        return now_ts

    def get_all_query(self, is_dict=False) -> list | dict:
        '''
        すべての値を取得する

        Args:
            is_dict : Trueならkey-valueをlist[dict]で返す、
            Falseならkeyを配列形式で返す
        '''
        data = {}
        rows = self.conn.execute(
            "SELECT key, value FROM kv").fetchall()

        if is_dict:
            return [{"key": k, "value": v} for k, v in rows]

        for key, value in rows:
            data[str(key)] = value

        return data

    def get(self, key: str) -> str | None:
        '''
        keyから値を取得する
        '''
        row = self.conn.execute(self.GET, (key,)).fetchone()
        return row[0] if row else None

    def exists(self, key: str) -> bool:
        '''
        keyが完全一致で登録されているかを返す
        '''
        # 値がNoneのキーも「あり」とするため、値ではなく行の有無で判定する
        row = self.conn.execute(
            "SELECT 1 FROM kv WHERE key = ?", (key,)).fetchone()
        return row is not None

    def get_by_all_suffix(self, suffix: str):
        s = suffix.replace("\\", "\\\\").replace(
            "%", "\\%").replace("_", "\\_")
        pattern = f"%{s}"
        rows = self.conn.execute(
            "SELECT key, value FROM kv WHERE key LIKE ? ESCAPE '\\'",
            (pattern,)
        ).fetchone()

        return rows

    def get_by_suffix(self, suffix: str) -> str | None:
        '''
        keyが指定した文字列で終わるものを取得する。
        ランダムで選ばれた1つしか取得できないのは仕様である。
        '''
        s = suffix.replace("\\", "\\\\").replace(
            "%", "\\%").replace("_", "\\_")
        pattern = f"%{s}"
        rows = self.conn.execute(
            "SELECT key, value FROM kv WHERE key LIKE ? ESCAPE '\\'",
            (pattern,)
        ).fetchone()
        # 以下同様

        return rows[0] if rows else None

    def delete(self, key: str):
        '''
        keyから値を削除する
        '''
        self.conn.execute("DELETE FROM kv WHERE key = ?", (key,))
        self.conn.commit()

    def close(self):
        """DB接続を閉じる"""
        self.conn.close()


# 使用例
if __name__ == "__main__":
    path = "database.db"
    db = KVStore(path)
    array = {"age": 23, "gender": "woman"}

    db["momoko"] = 4522
    res = db.get("momoko")

    print(db.exists("momoko"))
    print(db.exists("taro"))

    print(res)

    res = db.get_all_query()
    print(res)

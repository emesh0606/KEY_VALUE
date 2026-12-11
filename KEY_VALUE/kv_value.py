import sqlite3
from datetime import datetime, timezone
from typing import Union
from pathlib import Path


class KVStore:
    """SQLite3にkey-value方式でデータを記録するラッパー"""
    GET = "SELECT value FROM kv WHERE key = ?"
    SET = "INSERT OR REPLACE INTO kv VALUES (?, ?)"

    def __init__(self, path: str, dackup_mode : bool = False):
        if not dackup_mode:
            pass 
        
        self.conn = self._make_table(path)

        #データベータに書き込まれたファイルのリストDB
        self.list_db_path = Path(__file__).resolve().parent / "database_write_list.db"
        self._set_database_write_list(self.list_db_path)

        
    def _make_table(self, path: str):
        conn = sqlite3.connect(path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS kv (
                key TEXT PRIMARY KEY,
                value BLOB
            ) WITHOUT ROWID
        """)

        return conn

    def set_database_write_list(self, list_db_path:str):
        '''データベースリストを追加'''
        utc = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        conn_db = self._make_table(list_db_path)
        conn_db.execute(self.SET, (path, utc))
        conn_db.commit()
        conn_db.close()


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

    def get_by_suffix(self, suffix: str) -> dict[str, bytes]:
        '''
        keyが指定した文字列で終わるものを取得する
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

    print(res)

    res = db.get_all_query()
    print(res)

import sqlite3
from typing import Union

class KVStore:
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

    def get_all_query(self, is_dict =False) -> list | dict:
        '''
        すべての値を取得する

        Args:
            is_dict : Trueならリスト（タプルの配列）で返す、Falseなら辞書で返す
        '''
        data = {}
        rows = self.conn.execute(
            "SELECT key, value FROM kv").fetchall()

        if is_dict:
            return rows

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
    path = "album_database.db"
    db = KVStore(path)
    array = {"age": 23, "gender": "woman"}
    #db.set('momoka', "2003/12/06 born from saitama")
    #res = db.get_by_suffix('僕が見たかった青空')

    db["momoka"] = 4522
    res = db.get("momoka")

    print(res)

    # res = db.get("momoka")
    # print(res)
    # db.set('momoka', "blood type A")
    # res = db.get("momoka")
    # print(res)

    res = db.get_all_query()
    print(res)

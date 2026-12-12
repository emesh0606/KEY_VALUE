"""KVStore（kv_value.py）のテスト。"""
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from KEY_VALUE import KVStore


@pytest.fixture
def db_path(tmp_path: Path) -> str:
    """テストごとに独立したDBファイルのパスを返す。"""
    return str(tmp_path / "test.db")


@pytest.fixture
def db(db_path: str) -> Iterator[KVStore]:
    """空のKVStoreを用意し、テスト後に閉じる。"""
    store = KVStore(db_path)
    yield store
    store.close()


class TestSetAndGet:
    """保存と取得のテスト。"""

    @pytest.mark.parametrize("value", [b"\x00\x01", "文字列", "", 0, 4522, 3.14])
    def test_value_keeps_type(self, db: KVStore, value: bytes | str | int | float) -> None:
        """BLOB列でも、保存した型のまま取り出せる。"""
        db.set("key", value)

        result = db.get("key")

        assert result == value
        assert type(result) is type(value)

    def test_setitem(self, db: KVStore) -> None:
        """db[key] = value でも保存できる。"""
        db["momoko"] = 4522

        assert db.get("momoko") == 4522

    def test_now_time(self, db: KVStore) -> None:
        """現時刻になってるか？"""

        now_ts = db.set_now('ayaka')
        assert db.get("ayaka") == now_ts

    def test_overwrite(self, db: KVStore) -> None:
        """同じキーへの保存は、追加ではなく上書きになる。"""
        db.set("key", "old")
        db.set("key", "new")

        assert db.get_all_query() == {"key": "new"}

    def test_missing_key(self, db: KVStore) -> None:
        """未登録のキーはNone。"""
        assert db.get("missing") is None


class TestGetAllQuery:
    """全件取得のテスト。"""

    def test_empty(self, db: KVStore) -> None:
        """空のDBでは、指定に応じて空のdictかlistになる。"""
        assert db.get_all_query() == {}
        assert db.get_all_query(is_dict=True) == []

    def test_as_dict(self, db: KVStore) -> None:
        """is_dict=Falseでは{key: value}になる。"""
        db.set("a", 1)
        db.set("b", 2)

        assert db.get_all_query() == {"a": 1, "b": 2}

    def test_as_list(self, db: KVStore) -> None:
        """is_dict=Trueではkeyとvalueを持つdictのlistになる。"""
        db.set("b", 2)
        db.set("a", 1)

        # SQLにORDER BYがないので、順序には依存しない
        result = sorted(db.get_all_query(is_dict=True),
                        key=lambda row: row["key"])

        assert result == [{"key": "a", "value": 1}, {"key": "b", "value": 2}]


class TestExists:
    """完全一致の存在確認のテスト。"""

    def test_registered_key(self, db: KVStore) -> None:
        """登録済みのキーはTrue。"""
        db.set("momoko", 1)

        assert db.exists("momoko") is True

    @pytest.mark.parametrize("key", ["momo", "oko", "MOMOKO", "momoko ", "%", "mo_oko", ""])
    def test_not_exact_match(self, db: KVStore, key: str) -> None:
        """部分一致、大文字小文字違い、ワイルドカード文字はFalse。"""
        db.set("momoko", 1)

        assert db.exists(key) is False

    def test_none_value(self, db: KVStore) -> None:
        """値がNoneでも、キーがあればTrue。"""
        db.set("key", None)

        assert db.exists("key") is True


class TestGetBySuffix:
    """後方一致検索のテスト。"""

    def test_returns_key(self, db: KVStore) -> None:
        """値ではなく、一致したキーを返す。"""
        db.set("report.txt", "body")

        assert db.get_by_suffix(".txt") == "report.txt"

    def test_returns_only_one(self, db: KVStore) -> None:
        """複数一致しても1件だけ返すのは仕様。"""
        db.set("a.txt", 1)
        db.set("b.txt", 2)

        # どの1件になるかは仕様ではないので、固定しない
        assert db.get_by_suffix(".txt") in {"a.txt", "b.txt"}

    def test_not_found(self, db: KVStore) -> None:
        """途中に含まれるだけのキーは一致しない。"""
        db.set("a.txt.bak", 1)

        assert db.get_by_suffix(".txt") is None

    @pytest.mark.parametrize(
        ("suffix", "matched", "unmatched"),
        [
            ("_x", "a_x", "abx"),
            ("%", "100%", "100"),
            ("\\n", "a\\n", "an"),
        ],
    )
    def test_special_characters(
        self, db: KVStore, suffix: str, matched: str, unmatched: str
    ) -> None:
        """LIKEの特殊文字は、ただの文字として扱う。"""
        # unmatchedだけの状態で確認し、エスケープ漏れが偶然通らないようにする
        db.set(unmatched, 1)
        assert db.get_by_suffix(suffix) is None

        db.set(matched, 2)
        assert db.get_by_suffix(suffix) == matched


class TestDelete:
    """削除のテスト。"""

    def test_delete_only_target(self, db: KVStore) -> None:
        """指定したキーだけが消える。"""
        db.set("a", 1)
        db.set("b", 2)

        db.delete("a")

        assert db.get_all_query() == {"b": 2}

    def test_delete_missing_key(self, db: KVStore) -> None:
        """未登録のキーを削除してもエラーにならない。"""
        db.delete("missing")


class TestConnection:
    """接続と永続化のテスト。"""

    def test_persisted(self, db: KVStore, db_path: str) -> None:
        """閉じて開き直しても、保存と削除の結果が残る。"""
        db.set("a", 1)
        db.set("b", 2)
        db.delete("b")
        db.close()

        reopened = KVStore(db_path)

        assert reopened.get_all_query() == {"a": 1}
        reopened.close()

    def test_wal_mode(self, db: KVStore) -> None:
        """WALモードで開かれる。"""
        assert db.conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"

    def test_closed(self, db: KVStore) -> None:
        """close後の操作はエラーになる。"""
        db.close()

        with pytest.raises(sqlite3.ProgrammingError):
            db.get("key")

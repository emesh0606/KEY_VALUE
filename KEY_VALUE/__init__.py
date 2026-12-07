# core.py の関数を、パッケージ直下からインポートできるようにする
from .kv_value import KVStore

# from my_package import * でインポートされる対象を指定する

__all__ = [KVStore]

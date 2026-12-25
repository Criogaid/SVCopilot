"""CREPE 网络输出的本地缓存，按 10 ms 一帧存放在仓库根目录的 .cache/ 里。

键是网络输入的哈希。同一段声音换了文件、区间或前后内容仍能复用，声音变了就重算。
只存网络输出，解码每次重做，所以结果与不用缓存时一致。删掉 .cache/ 只会让下次重算。
"""

import msvcrt
import os
import sqlite3
import time
from collections.abc import Iterator
from contextlib import closing, contextmanager
from hashlib import blake2b
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
import torchcrepe

CACHE = Path(__file__).resolve().parents[2] / ".cache" / "crepe.sqlite"
LIMIT = 500_000  # 帧数上限，约 1 GB、83 分钟声音。超出时先删最早存入的。
BATCH = 64  # 一次送进网络的帧数。更大不会更快，512 帧要多占 1.3 GB 内存
MODEL = f"full {version('torchcrepe')}".encode()


@contextmanager
def claim(key: bytes) -> Iterator[None]:
    """同时测同一段声音的进程在这里排队，后到的直接用先算好的结果。不同的声音锁不同的字节，互不等待。"""
    handle = os.open(CACHE.with_suffix(".lock"), os.O_RDWR | os.O_CREAT | os.O_BINARY)
    try:
        os.lseek(handle, int.from_bytes(key[:3]), os.SEEK_SET)
        while True:
            try:
                msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
                break
            except PermissionError:
                time.sleep(0.05)
        yield
    finally:
        os.close(handle)  # 关闭时系统释放锁，进程中途退出也一样


def lookup(db: sqlite3.Connection, keys: list[bytes]) -> dict[bytes, np.ndarray]:
    rows = db.execute(f"SELECT key, output FROM frames WHERE key IN ({','.join('?' * len(keys))})", keys)
    return {key: np.frombuffer(output, dtype=np.float32) for key, output in rows}


def infer(frames: torch.Tensor) -> torch.Tensor:
    """代替 torchcrepe.infer(frames, "full")，只计算没存过的帧。"""
    keys = [blake2b(frame.tobytes(), digest_size=16, key=MODEL).digest() for frame in frames.numpy()]
    where = {key: i for i, key in enumerate(keys)}
    CACHE.parent.mkdir(exist_ok=True)
    with closing(sqlite3.connect(CACHE, timeout=60)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS frames (key BLOB PRIMARY KEY, output BLOB NOT NULL)")
        known = lookup(db, list(where))
        missing = [key for key in where if key not in known]
        if missing:
            with claim(missing[0]):
                known |= lookup(db, missing)
                missing = [key for key in missing if key not in known]
                if missing:
                    with torch.no_grad():
                        fresh = np.concatenate([torchcrepe.infer(part, "full").numpy()
                                                for part in frames[[where[key] for key in missing]].split(BATCH)])
                    known |= zip(missing, fresh, strict=True)
                    with db:
                        db.executemany("INSERT OR IGNORE INTO frames VALUES (?, ?)",
                                       ((key, row.tobytes()) for key, row in zip(missing, fresh, strict=True)))
                        db.execute("DELETE FROM frames WHERE rowid <= (SELECT max(rowid) FROM frames) - ?", (LIMIT,))
    return torch.from_numpy(np.stack([known[key] for key in keys]))

"""游标编解码。

初始 workspace 的实现：把 cursor 存成偏移量（off:<n>）。这在没人新建数据时
完全正常，一旦翻页途中有人插入，后面的行整体后移，就会重复一条、漏一条
（见 trajectory.md 第 1 轮）。也不带筛选上下文，所以把 pending 下取得的
cursor 用到 approved 下不会被发现。
"""
from __future__ import annotations

from dataclasses import dataclass

PREFIX = "off:"


@dataclass(frozen=True)
class CursorError(Exception):
    code: str

    def __str__(self) -> str:  # pragma: no cover - 只用于日志
        return self.code


def encode_cursor(offset: int) -> str:
    return f"{PREFIX}{offset}"


def decode_cursor(cursor: str) -> int:
    """解析偏移量。格式不对时报 invalid_cursor。

    这里不校验筛选上下文：偏移量游标本身没有上下文可言。
    """
    if not cursor.startswith(PREFIX):
        raise CursorError("invalid_cursor")
    raw = cursor[len(PREFIX):]
    if not raw.isdigit():
        raise CursorError("invalid_cursor")
    return int(raw)

"""Tách văn bản dài thành đoạn ngắn để tổng hợp từng phần rồi ghép.

Vì sao cần: một request 100.000 ký tự tương đương khoảng 2 tiếng audio. Tổng
hợp một lần sẽ ngốn cỡ 1GB RAM chỉ riêng mảng sóng — quá sức máy 8GB. Tách
nhỏ cho phép ghi từng đoạn thẳng ra đĩa, RAM chỉ giữ một đoạn tại một thời
điểm.

Ngoài chuyện bộ nhớ, model TTS cũng đọc đoạn ngắn tự nhiên hơn đoạn dài.
"""

from __future__ import annotations

import re

# Ranh giới câu: dấu kết câu theo sau bởi khoảng trắng, hoặc xuống dòng.
_SENTENCE_BREAK = re.compile(r"(?<=[.!?…])\s+|\n+")

# Chỗ ngắt dự phòng khi một câu dài hơn cả đoạn cho phép.
_CLAUSE_BREAK = re.compile(r"(?<=[,;:])\s+")


def split_sentences(text: str) -> list[str]:
    """Cắt theo câu. Bỏ phần rỗng.

    Cách tách này đơn giản và sẽ cắt nhầm ở các viết tắt có dấu chấm
    ("T.P.", "TS."). Hệ quả chỉ là một quãng nghỉ hơi sớm, không sai nội
    dung, nên chưa đáng kéo thêm thư viện NLP vào.
    """
    return [s.strip() for s in _SENTENCE_BREAK.split(text) if s.strip()]


def _split_long(sentence: str, limit: int) -> list[str]:
    """Xẻ nhỏ một câu vượt quá `limit`: thử theo mệnh đề trước, rồi tới từ."""
    parts: list[str] = []
    for clause in _CLAUSE_BREAK.split(sentence):
        clause = clause.strip()
        if not clause:
            continue
        if len(clause) <= limit:
            parts.append(clause)
            continue
        # Mệnh đề vẫn quá dài: gom từng từ cho tới khi chạm ngưỡng.
        buf = ""
        for word in clause.split():
            if buf and len(buf) + 1 + len(word) > limit:
                parts.append(buf)
                buf = word
            else:
                buf = f"{buf} {word}" if buf else word
        if buf:
            parts.append(buf)
    return parts


def chunk_text(text: str, limit: int) -> list[str]:
    """Gom câu thành các đoạn không quá `limit` ký tự.

    Cố giữ trọn câu trong một đoạn — cắt giữa câu làm ngữ điệu gãy.
    """
    chunks: list[str] = []
    buf = ""

    for sentence in split_sentences(text):
        if len(sentence) > limit:
            if buf:
                chunks.append(buf)
                buf = ""
            chunks.extend(_split_long(sentence, limit))
            continue

        if buf and len(buf) + 1 + len(sentence) > limit:
            chunks.append(buf)
            buf = sentence
        else:
            buf = f"{buf} {sentence}" if buf else sentence

    if buf:
        chunks.append(buf)
    return chunks

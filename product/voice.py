"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
# Từ đệm hay gặp giữa các chữ số. "không" KHÔNG nằm ở đây: trong mã đơn, "không" là số 0.
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)
_SPOKEN_PREFIX = "đê hát"
_TOKEN = re.compile(r"[^\s,.!?…]+")
N_DIGITS = 3


def _spoken_at(transcript: str, low: str, pos: int) -> dict:
    """Đọc mã đọc bằng lời bắt đầu ở vị trí pos ("đê hát ..."). Thiếu chữ số -> order_id None."""
    digits: list[str] = []
    end = pos + len(_SPOKEN_PREFIX)
    for m in _TOKEN.finditer(low, end):
        tok = m.group(0)
        if tok in WORD2DIGIT:              # xét chữ số TRƯỚC từ đệm
            digits.append(WORD2DIGIT[tok])
            end = m.end()
            if len(digits) == N_DIGITS:
                break
        elif tok in FILLERS:
            continue
        else:
            break
    if len(digits) != N_DIGITS:            # đọc dở: không đoán, để lõi hỏi lại
        return {"start": pos, "order_id": None, "evidence": transcript[pos:end], "confidence": 0.0}
    return {"start": pos, "order_id": "DH-" + "".join(digits), "evidence": transcript[pos:end], "confidence": 0.8}


def _mentions(transcript: str) -> list[dict]:
    """Mọi lần khách nhắc tới một mã đơn (viết sẵn hoặc đọc bằng lời), theo thứ tự trong câu."""
    found = [{"start": m.start(), "order_id": f"DH-{m.group(2)}", "evidence": m.group(0), "confidence": 0.95}
             for m in _WRITTEN.finditer(transcript)]
    # hạ chữ từng ký tự, giữ nguyên độ dài để vị trí trong low khớp vị trí trong transcript (evidence)
    low = "".join(c.lower() if len(c.lower()) == 1 else c for c in transcript)
    pos = low.find(_SPOKEN_PREFIX)
    while pos >= 0:
        found.append(_spoken_at(transcript, low, pos))
        pos = low.find(_SPOKEN_PREFIX, pos + len(_SPOKEN_PREFIX))
    return sorted(found, key=lambda x: x["start"])


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md).

    Khách tự sửa mã trong cùng cuộc gọi ("đơn DH-123, à nhầm, đơn DH-321") -> mã nói SAU CÙNG là mã thật.
    Mã sau cùng đọc không trọn -> không đoán, hỏi lại.
    """
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    mentions = _mentions(transcript)
    if not mentions or mentions[-1]["order_id"] is None:
        return out
    last = mentions[-1]
    out.update(order_id=last["order_id"], confidence=last["confidence"], evidence=last["evidence"], ask_back=False)
    return out

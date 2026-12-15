"""Ảnh phiếu giao → lõi: đọc mã đơn và ngày giao kèm vùng ảnh (Ngày 25)."""
from __future__ import annotations

import re
from datetime import date

_ID = re.compile(r"Mã đơn:\s*(DH-\d{3})\b")
_DATE = re.compile(r"Ngày giao:\s*(\S+)")
# Các dạng ngày phiếu giao hay dùng. Thứ tự nhóm: (năm, tháng, ngày) sau khi đọc.
_DATE_FORMS = (
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})$"), (1, 2, 3)),          # yyyy-mm-dd
    (re.compile(r"^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})$"), (3, 2, 1)),  # dd/mm/yyyy, dd-mm-yyyy, dd.mm.yyyy
)


def to_iso(raw: str) -> str | None:
    """Chuẩn hoá ngày đọc từ ảnh về ISO YYYY-MM-DD. Không đọc chắc được -> None (để hỏi lại, không đoán).

    Hợp đồng anh_phieu: phần sau so ngày theo chuỗi ISO, nên KHÔNG được trả chuỗi gốc khác dạng.
    """
    s = raw.strip().rstrip(".,;")
    for pattern, (iy, im, iday) in _DATE_FORMS:
        m = pattern.match(s)
        if m:
            try:
                return date(int(m.group(iy)), int(m.group(im)), int(m.group(iday))).isoformat()
            except ValueError:            # ví dụ 31/02/2026: đúng dạng nhưng không phải ngày thật
                return None
    return None


def parse(blocks: list[dict]) -> dict:
    """Trả slot theo hợp đồng anh_phieu (docs/CONTRACTS.md). """
    out = {"order_id": None, "order_bbox": None, "delivered_date": None, "date_bbox": None,
           "raw_text": [b["text"] for b in blocks], "ask_back": False}
    for b in blocks:
        m = _ID.search(b["text"])
        if m and out["order_id"] is None:
            out["order_id"], out["order_bbox"] = m.group(1), list(b["bbox"])
        d = _DATE.search(b["text"])
        if d and out["delivered_date"] is None:
            value = to_iso(d.group(1))
            if value is None:             # nhoè / sai dạng: không tự điền, để lõi hỏi lại ngày giao
                continue
            out["delivered_date"], out["date_bbox"] = value, list(b["bbox"])
    out["ask_back"] = out["delivered_date"] is None
    return out

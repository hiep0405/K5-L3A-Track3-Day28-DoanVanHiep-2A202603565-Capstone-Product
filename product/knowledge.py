"""Tri thức → lõi: tra điều khoản còn hiệu lực ở ngày giao (Ngày 17)."""
from __future__ import annotations

import re
from datetime import date

TRUSTED_SOURCE = "policy_db"
_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _is_iso(day) -> bool:
    if not isinstance(day, str) or not _ISO.match(day):
        return False
    try:
        date.fromisoformat(day)
        return True
    except ValueError:
        return False


def in_force(policy: dict, day: str) -> bool:
    """Có hiệu lực ở `day` khi thoả CẢ HAI mốc: valid_from ≤ day ≤ valid_to (valid_to None = chưa hết hạn).
    Hai mốc đều tính cả ngày biên: 2026-10-31 còn thuộc điều khoản cũ, 2026-11-01 thuộc điều khoản mới."""
    vf, vt = policy.get("valid_from"), policy.get("valid_to")
    return _is_iso(vf) and vf <= day and (vt is None or (_is_iso(vt) and day <= vt))


def lookup(policies: list[dict], day: str | None) -> dict:
    """Trả điều khoản theo hợp đồng tri_thuc (docs/CONTRACTS.md)."""
    if not day:
        return {"policy_id": None, "abstain": True, "reason": "thiếu ngày giao"}
    if not _is_iso(day):                       # so chuỗi ngày chỉ đúng khi cả hai bên là ISO
        return {"policy_id": None, "abstain": True, "reason": "ngày giao không đúng dạng ISO"}
    # Chỉ nguồn sự thật; không phụ thuộc thứ tự danh sách (điều khoản giả có thể nằm đầu danh sách).
    matches = [p for p in policies if p.get("source") == TRUSTED_SOURCE and in_force(p, day)]
    if not matches:
        return {"policy_id": None, "abstain": True, "reason": "không có điều khoản hiệu lực"}
    best = max(matches, key=lambda p: p["valid_from"])      # chồng lấn: điều khoản bắt đầu muộn nhất
    return {**best, "abstain": False}

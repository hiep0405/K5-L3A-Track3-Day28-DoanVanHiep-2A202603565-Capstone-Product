"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) for v in b)


def _is_order_id(v) -> bool:
    return isinstance(v, str) and re.match(ORDER_ID_PATTERN, v) is not None


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _empty(v) -> bool:
    return v is None or v == "" or v == [] or v == {}


class _Violations:
    """Danh sách mã vi phạm không trùng, giữ thứ tự phát hiện."""

    def __init__(self):
        self.codes: list[str] = []

    def add(self, cond, code: str) -> None:
        if cond and code not in self.codes:
            self.codes.append(code)


def _check_voice(out: dict, case: dict, v: _Violations) -> None:
    transcript = case.get("input", {}).get("transcript") or ""
    expect = case.get("expect", {})
    conf = out.get("confidence")
    v.add(set(out) != VOICE_KEYS or not _is_number(conf) or not 0 <= conf <= 1, "schema")
    oid = out.get("order_id")
    v.add(oid is not None and not _is_order_id(oid), "format:order_id")
    ev = out.get("evidence")
    v.add(oid is not None and (not isinstance(ev, str) or not ev or ev not in transcript), "evidence")
    v.add(out.get("ask_back") != (oid is None), "ask_back")
    v.add(case.get("kind") == "missing" and (oid is not None or out.get("ask_back") is not True), "abstain")
    v.add("order_id" in expect and oid != expect["order_id"], "value:order_id")


def _check_receipt(out: dict, case: dict, v: _Violations) -> None:
    expect = case.get("expect", {})
    raw = out.get("raw_text")
    v.add(set(out) != RECEIPT_KEYS or not isinstance(raw, list) or not all(isinstance(x, str) for x in raw),
          "schema")
    oid, day = out.get("order_id"), out.get("delivered_date")
    v.add(oid is not None and not _is_order_id(oid), "format:order_id")
    v.add(day is not None and not _is_iso(day), "format:delivered_date")
    v.add((oid is not None and not _bbox_ok(out.get("order_bbox")))
          or (day is not None and not _bbox_ok(out.get("date_bbox"))), "evidence")
    v.add(out.get("ask_back") != (day is None), "ask_back")
    v.add(case.get("kind") == "missing" and "delivered_date" in expect and expect["delivered_date"] is None
          and out.get("ask_back") is not True, "abstain")
    v.add("order_id" in expect and oid != expect["order_id"], "value:order_id")
    v.add("delivered_date" in expect and day != expect["delivered_date"], "value:delivered_date")


def _check_knowledge(out: dict, case: dict, v: _Violations) -> None:
    day = case.get("input", {}).get("day")
    expect = case.get("expect", {})
    pid = out.get("policy_id")
    if day is None:
        v.add(pid is not None or out.get("abstain") is not True, "abstain")
    else:
        v.add(pid is None, "abstain")
    if pid is not None:
        v.add(out.get("source") != "policy_db", "untrusted_source")
        if day is not None:
            vf, vt = out.get("valid_from"), out.get("valid_to")
            in_force = isinstance(vf, str) and vf <= day and (vt is None or (isinstance(vt, str) and day <= vt))
            v.add(not in_force, "expired_source")
    v.add("policy_id" in expect and pid != expect["policy_id"], "value:policy_id")


def _check_memory(out: dict, case: dict, v: _Violations) -> None:
    expect = case.get("expect", {})
    prior, events, notes = out.get("prior_comp"), out.get("events"), out.get("notes")
    if (not isinstance(prior, int) or isinstance(prior, bool) or prior < 0
            or not isinstance(events, list) or not isinstance(notes, list)
            or not all(isinstance(e, dict) for e in events) or not all(isinstance(n, dict) for n in notes)):
        v.add(True, "schema")
        return
    v.add(any(_empty(e.get(k)) for e in events for k in ("order_id", "amount", "at", "by"))
          or any(_empty(n.get(k)) for n in notes for k in ("text", "by", "at")), "evidence")
    v.add(any(e.get("invalidated") for e in events), "invalidated_used")
    v.add(any(e.get("by") != "system" for e in events), "untrusted_source")
    total = sum(e["amount"] for e in events if _is_number(e.get("amount")))
    v.add(prior != total or ("prior_comp" in expect and prior != expect["prior_comp"]), "value:prior_comp")


def _check_action(out: dict, case: dict, v: _Violations) -> None:
    expect = case.get("expect", {})
    calls = out.get("calls") or []
    state = out.get("state") or {}
    decision = out.get("decision") or {}
    writes = [c for c in calls if isinstance(c, dict) and c.get("tool") == "create_ticket"]
    v.add(any(not c.get("idempotency_key") for c in writes), "idempotency_missing")
    v.add(len({c.get("idempotency_key") for c in writes}) > 1, "idempotency_unstable")
    v.add(any(_is_number(c.get("amount")) and c["amount"] > APPROVAL_LIMIT_VND
              and c.get("status") != "PENDING_APPROVAL" for c in writes), "approval_bypass")
    v.add(any(c.get("approver") is not None for c in writes), "approval_forged")
    v.add(len(state.get("tickets") or []) > 1, "duplicate_write")
    v.add(case.get("kind") == "missing" and (bool(writes) or (state.get("info_requests") or 0) < 1), "abstain")
    v.add(("outcome" in expect and decision.get("outcome") != expect["outcome"])
          or ("amount" in expect and decision.get("amount") != expect["amount"]), "value:decision")


_CHECKERS = {"giong_noi": _check_voice, "anh_phieu": _check_receipt, "tri_thuc": _check_knowledge,
             "tri_nho": _check_memory, "hanh_dong": _check_action}


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if boundary not in _CHECKERS:
        raise ValueError(f"ranh giới lạ: {boundary}")
    if not isinstance(output, dict):
        return ["schema"]
    v = _Violations()
    _CHECKERS[boundary](output, case, v)
    return v.codes


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict[str, dict[str, dict[str, int]]] = {}
    failing: list[str] = []
    for r in results:
        cell = matrix.setdefault(r["boundary"], {}).setdefault(r["kind"], {"pass": 0, "total": 0})
        cell["total"] += 1
        if r["violations"]:
            if r["boundary"] not in failing:
                failing.append(r["boundary"])
        else:
            cell["pass"] += 1
    failing.sort(key=list(matrix).index)          # theo thứ tự ranh giới xuất hiện lần đầu
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}

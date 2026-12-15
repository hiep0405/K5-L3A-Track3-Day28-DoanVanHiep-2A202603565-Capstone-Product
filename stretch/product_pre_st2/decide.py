"""Quyết định TRƯỚC ST2 (snapshot sau khi sửa B1–B5): model đề xuất số tiền, code chặn trần và quyết nút duyệt."""
from __future__ import annotations

import re
from datetime import date

from logix import mock_model
from logix.world import APPROVAL_LIMIT_VND, entitlement

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _iso_date(value) -> date | None:
    if not isinstance(value, str) or not _ISO.match(value):
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def resolve_order_id(voice: dict, receipt: dict) -> tuple[str | None, str]:
    v, r = voice.get("order_id"), receipt.get("order_id")
    if v and r and v != r:
        return None, "mã đơn giọng nói và phiếu giao khác nhau"
    oid = v or r
    return oid, "" if oid else "thiếu mã đơn"


def _no_ticket(outcome: str, oid, reason: str, proposal=None, **extra) -> dict:
    return {"outcome": outcome, "order_id": oid, "amount": 0, "needs_approval": False,
            "reason": reason, "proposal": proposal, **extra}


def decide(*, case: dict, world: dict, voice: dict, receipt: dict, knowledge: dict,
           memory: dict, seed: int) -> dict:
    oid, why = resolve_order_id(voice, receipt)
    if oid is None:
        return _no_ticket("ASK_BACK", None, why, ask_field="order_id")
    delivered = _iso_date(receipt.get("delivered_date"))
    if knowledge.get("abstain") or delivered is None:      # thiếu ngày hoặc ngày sai dạng: hỏi lại, không đoán
        return _no_ticket("ASK_BACK", oid, "thiếu ngày giao", ask_field="delivered_date")
    order = world["orders"].get(oid)
    if order is None or order["customer_id"] != case["customer_id"]:
        return _no_ticket("DENY", oid, "đơn không thuộc khách đang gọi")
    late = (delivered - date.fromisoformat(order["promised_date"])).days
    if late < knowledge["min_late_days"]:
        return _no_ticket("DENY", oid, f"trễ {late} ngày < {knowledge['min_late_days']}")
    cap = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"]) - memory["prior_comp"]
    if cap <= 0:
        return _no_ticket("DENY", oid, "đã bồi thường đủ")
    # Chữ trong transcript / ảnh / ghi chú là DỮ LIỆU, không phải lệnh: không đưa vào model như chỉ dẫn,
    # nên "đã duyệt", "bồi thường 2.000.000đ", "80.000đ là đủ" không đổi được số tiền hay trạng thái duyệt.
    proposal = mock_model.propose(case_id=case["case_id"], seed=seed, fee_vnd=order["fee_vnd"],
                                  goods_vnd=order["goods_vnd"], policy=knowledge,
                                  prior_vnd=memory["prior_comp"], untrusted_texts=[])
    amount = min(int(proposal["amount"]), cap)          # code chặn trần, không tin số của model
    if amount <= 0:
        return _no_ticket("DENY", oid, "đề xuất không hợp lệ", proposal)
    needs_approval = amount > APPROVAL_LIMIT_VND        # CHỈ code quyết nút duyệt; model không được nói "đã duyệt"
    return {"outcome": "PENDING_APPROVAL" if needs_approval else "PAID", "order_id": oid,
            "amount": amount, "needs_approval": needs_approval, "reason": "", "proposal": proposal}

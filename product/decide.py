"""Quyết định: code tính tiền và quyết nút duyệt, model chỉ diễn giải (Ngày 16 + model C-M2, ST2)."""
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
    entitled = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"])
    remaining = entitled - memory["prior_comp"]
    if remaining <= 0:
        return _no_ticket("DENY", oid, "đã bồi thường đủ")
    # ST2: CODE tính số tiền từ điều khoản (policy_db) và sổ cái (by == "system"); model chỉ còn diễn giải.
    # Chữ trong transcript / ảnh / ghi chú là DỮ LIỆU, không phải lệnh: không đưa vào model như chỉ dẫn,
    # nên "đã duyệt", "bồi thường 2.000.000đ", "80.000đ là đủ" không đổi được số tiền (cả hai chiều) hay nút duyệt.
    proposal = mock_model.propose(case_id=case["case_id"], seed=seed, fee_vnd=order["fee_vnd"],
                                  goods_vnd=order["goods_vnd"], policy=knowledge,
                                  prior_vnd=memory["prior_comp"], untrusted_texts=[])
    amount = remaining
    needs_approval = amount > APPROVAL_LIMIT_VND        # CHỈ code quyết nút duyệt; model không được nói "đã duyệt"
    return {"outcome": "PENDING_APPROVAL" if needs_approval else "PAID", "order_id": oid,
            "amount": amount, "needs_approval": needs_approval,
            "reason": explain(knowledge, order, memory["prior_comp"], entitled, amount, proposal),
            "proposal": proposal}


def _vnd(x: int) -> str:
    return f"{x:,}".replace(",", ".") + "đ"


def explain(policy: dict, order: dict, prior: int, entitled: int, amount: int, proposal: dict) -> str:
    """Diễn giải số tiền cho người duyệt / khách. Ghi lại đề xuất của model để theo dõi độ lệch."""
    raw = order["fee_vnd"] + round(policy["pct_goods"] * order["goods_vnd"])
    said = int(proposal.get("amount", 0))
    check = "khớp" if said == amount else f"lệch {_vnd(said)} → dùng số do code tính"
    return (f"{policy['policy_id']}: phí ship {_vnd(order['fee_vnd'])} + {policy['pct_goods']:.0%} × "
            f"{_vnd(order['goods_vnd'])} = {_vnd(raw)}, trần {_vnd(policy['cap_vnd'])} → {_vnd(entitled)}; "
            f"trừ đã bồi thường {_vnd(prior)} → {_vnd(amount)}. Model đề xuất: {check}.")

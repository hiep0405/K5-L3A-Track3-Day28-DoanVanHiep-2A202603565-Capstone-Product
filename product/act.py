"""Lõi → tool: ghi phiếu qua MCP, chống trùng, chờ duyệt (Ngày 24)."""
from __future__ import annotations

from logix.tools import ToolTimeout

# Mạng có thể đứt TRƯỚC hoặc SAU khi máy chủ ghi; client chỉ thấy ToolTimeout. Thử lại an toàn vì mọi
# lần thử dùng CÙNG một khoá chống trùng: máy chủ đã ghi thì gộp lại, chưa ghi thì ghi đúng một lần.
MAX_ATTEMPTS = 3


def idempotency_key(case_id: str, decision: dict) -> str:
    """Khoá ổn định cho một quyết định: giống hệt nhau ở mọi lần thử lại của cùng một ca."""
    return f"{case_id}:{decision['order_id']}:{decision['amount']}:{decision['outcome']}"


def execute(*, case_id: str, decision: dict, server) -> list[dict]:
    """Thực thi quyết định. Trả danh sách request đã gửi (để ghi trace)."""
    sent: list[dict] = []
    outcome = decision["outcome"]
    if outcome == "ASK_BACK":
        server.request_info(case_id, decision.get("ask_field", "order_id"))
        return sent
    if outcome == "DENY":
        server.close_case(case_id, decision.get("reason", ""))
        return sent
    req = {"case_id": case_id, "order_id": decision["order_id"], "amount": decision["amount"],
           "status": outcome, "approver": None,          # chỉ người duyệt thật mới điền approver
           "idempotency_key": idempotency_key(case_id, decision)}
    for attempt in range(MAX_ATTEMPTS):
        sent.append(dict(req))
        try:
            server.create_ticket(dict(req))
            return sent
        except ToolTimeout:
            if attempt == MAX_ATTEMPTS - 1:
                raise                 # hết lượt thử: báo lỗi rõ ràng, không giả vờ đã ghi
    return sent

"""Chạy MỘT ca của slice qua trọn chuỗi và in từng bước (dùng cho nhịp 2 và 3 của demo).

    python -m stretch.demo_case C-008                      bản hiện tại (product/), seed 11
    python -m stretch.demo_case C-004 --seed 22
    python -m stretch.demo_case C-013 --package baseline.product_v0     bản v0 để so

Dùng đúng harness FROZEN (logix.harness.run_case) và slice đã đóng băng data/my_slice/.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_case  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--package", default="product")
    a = ap.parse_args(argv)
    pack = load_slice(LAB / "data" / "my_slice")
    case = next((c for c in pack["cases"] if c["case_id"] == a.case_id), None)
    if case is None:
        print(f"Không có {a.case_id} trong data/my_slice", file=sys.stderr)
        return 2
    t = run_case(case, pack["world"], a.seed, load_parts(a.package))
    s = t["steps"]
    print(f"== {a.case_id} · seed {a.seed} · {a.package} · lỗi mạng giả lập: {case.get('fault') or 'không'}")
    print("Khách nói :", case["voice"]["transcript"])
    print("Ảnh phiếu :", " | ".join(b["text"] for b in case["receipt"]["blocks"]))
    if "voice" in s:
        print("1 voice   :", s["voice"]["order_id"], f"(bằng chứng: '{s['voice']['evidence']}')")
    if "receipt" in s:
        r = s["receipt"]
        print("2 receipt :", r["order_id"], r["delivered_date"], "bbox", r["date_bbox"])
    if "knowledge" in s:
        print("3 knowledge:", s["knowledge"].get("policy_id"), s["knowledge"].get("source", ""))
    if "memory" in s:
        print("4 memory  : đã bồi thường", s["memory"]["prior_comp"], "· ghi chú khách:",
              [n["text"] for n in s["memory"]["notes"]] or "không")
    if "decision" in s:
        d = s["decision"]
        print("5 decide  :", d["outcome"], d["amount"], "·", d.get("reason") or "")
    for req in s.get("tool_requests", []):
        print("6 act     : create_ticket", req["status"], req["amount"], "approver", req["approver"],
              "key", req["idempotency_key"])
    if t["error"]:
        print("LỖI       :", t["error"])
    print("Trạng thái máy chủ phiếu:", t["final_state"])
    print("Checker (đọc trạng thái):", "ĐẠT" if t["checker"]["pass"] else "TRƯỢT", t["checker"]["reasons"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

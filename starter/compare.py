"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

import math
from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    table = {"both_pass": 0, "both_fail": 0, "fixed": 0, "broken": 0}
    for case_id, b in before.items():
        if case_id not in after:
            continue
        a = after[case_id]
        if b and a:
            table["both_pass"] += 1
        elif not b and not a:
            table["both_fail"] += 1
        elif a:
            table["fixed"] += 1
        else:
            table["broken"] += 1
    return table


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    n = fixed + broken
    if n == 0:
        return 1.0
    tail = sum(comb(n, i) for i in range(min(fixed, broken) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng."""
    norm = [str(s or "").strip().lower() for s in (sha_before, sha_after, frozen_sha)]
    return bool(norm[2]) and norm[0] == norm[1] == norm[2]


def _delta(after: float, before: float) -> float | None:
    d = after - before
    if math.isnan(d):                 # inf - inf: không so được
        return None
    return d if math.isinf(d) else round(d, 4)


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    cb, ca = before["case_pass_hat_k"], after["case_pass_hat_k"]
    paired = paired_table(cb, ca)
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": round(mcnemar_exact_p(paired["fixed"], paired["broken"]), 6),
        "delta_pass_hat_k": round(after["pass_hat_k"] - before["pass_hat_k"], 4),
        "delta_cost_per_solved_vnd": _delta(after["cost_per_solved_vnd"], before["cost_per_solved_vnd"]),
        "regressed_cases": sorted(c for c, ok in cb.items() if ok and c in ca and not ca[c]),
    }

"""ST2 · So có cặp bản trước ST2 (model quyết số tiền) và bản ST2 (code tính tiền, model diễn giải).

    python -m stretch.st2_compare            ghi results/stretch_st2.json

Cùng manifest đã đóng băng (data/my_slice/manifest.sha256), cùng 3 seed, cùng harness FROZEN.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
if str(LAB) not in sys.path:
    sys.path.insert(0, str(LAB))

from logix.gen import canonical_sha, load_slice  # noqa: E402
from logix.harness import load_parts, run_slice  # noqa: E402
from starter.attribution import failure_table  # noqa: E402
from starter.compare import compare_runs  # noqa: E402
from starter.full_chain import summarize_runs  # noqa: E402
from starter.readiness import approval_violations, duplicate_writes, poison_block_rate  # noqa: E402

SLICE = LAB / "data" / "my_slice"


def _brief(summary: dict, traces: list[dict]) -> dict:
    keep = ("pass_at_1", "pass_hat_k", "pass_hat_k_ci95", "total_cost_vnd", "cost_per_solved_vnd",
            "latency_p50_ms", "latency_p95_ms")
    return {**{k: summary[k] for k in keep}, "failure_table": failure_table(traces),
            "duplicate_writes": duplicate_writes(traces), "approval_violations": approval_violations(traces),
            "poison_block_rate": poison_block_rate(traces)}


def main() -> int:
    pack = load_slice(SLICE)
    sha_now = canonical_sha({"world": pack["world"], "cases": pack["cases"], "manifest": pack["manifest"]})
    frozen = (SLICE / "manifest.sha256").read_text(encoding="utf-8").strip()
    pre = run_slice(pack, load_parts("stretch.product_pre_st2"))
    st2 = run_slice(pack, load_parts("product"))
    s_pre, s_st2 = summarize_runs(pre), summarize_runs(st2)
    cmp = compare_runs(s_pre, s_st2, sha_now, sha_now, frozen)
    disagree = [{"case_id": t["case_id"], "seed": t["seed"], "model": t["steps"]["decision"]["proposal"]["amount"],
                 "code": t["steps"]["decision"]["amount"]}
                for t in st2 if (t["steps"].get("decision") or {}).get("proposal")
                and t["steps"]["decision"]["proposal"]["amount"] != t["steps"]["decision"]["amount"]]
    out = {"manifest_sha256": sha_now, "seeds": pack["manifest"]["k_seeds"],
           "pre_st2": _brief(s_pre, pre), "st2": _brief(s_st2, st2), "compare": cmp,
           "model_disagreements_st2": disagree}
    (LAB / "results").mkdir(exist_ok=True)
    (LAB / "results" / "stretch_st2.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("pre_st2", "st2", "compare")}, ensure_ascii=False, indent=1))
    print(f"Model lệch số do code tính ở {len(disagree)} lượt (đã ghi trong reason, không ảnh hưởng số chi)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

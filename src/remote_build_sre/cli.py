from __future__ import annotations

import argparse
import json
from pathlib import Path

from .emitters import emit_ci_workflow, emit_kubernetes, emit_prometheus_rules, emit_runbook, emit_terraform
from .models import load_spec
from .planner import build_plan
from .policy import review_plan


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Remote Build SRE reliability artifacts.")
    parser.add_argument("spec", help="Path to service JSON spec")
    parser.add_argument("--out", default="generated", help="Output directory")
    args = parser.parse_args()

    spec = load_spec(args.spec)
    plan = build_plan(spec)
    report = review_plan(plan)
    output = Path(args.out)
    output.mkdir(parents=True, exist_ok=True)

    (output / "terraform.tf").write_text(emit_terraform(plan), encoding="utf-8")
    (output / "kubernetes.yaml").write_text(emit_kubernetes(plan), encoding="utf-8")
    (output / "prometheus-rules.yaml").write_text(emit_prometheus_rules(plan), encoding="utf-8")
    (output / "incident-runbook.md").write_text(emit_runbook(plan), encoding="utf-8")
    (output / "ci.yml").write_text(emit_ci_workflow(plan), encoding="utf-8")
    (output / "policy-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"policy score: {report['score']}/100")


if __name__ == "__main__":
    main()

# Remote Build SRE Reliability Kit

Offline reliability planning kit for a Remote Build-style platform where AI agents and customer integrations route through employment infrastructure, compliance, payroll, and finance workflows.

The project creates reviewable artifacts without cloud credentials:

- AWS/Terraform-style infrastructure plan for EKS, IAM, KMS, logging, database backups, and private networking.
- Kubernetes runtime controls: service accounts, probes, resource requests, HPA, PDB, NetworkPolicy, and rollout-safe deployment shape.
- Prometheus alert rules for availability, p95 latency, queue freshness, and error-budget burn.
- Incident runbook for API, MCP gateway, and worker reliability incidents.
- CI and AI-assisted-change guardrails that require tests, policy score evidence, secret scanning, and rollback notes.

## Why this exists

Remote Build's SRE role asks for production SRE/DevOps experience, Kubernetes, AWS, Terraform, CI/CD, monitoring, incident response, security/compliance thinking, cost optimization, and practical AI-assisted engineering. This repository demonstrates those habits in a small, inspectable project.

## Run

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"
.venv/Scripts/python -m pytest
.venv/Scripts/python -m remote_build_sre.cli examples/remote_build_service.json --out generated
```

On Linux/macOS, replace `.venv/Scripts/python` with `.venv/bin/python`.

## Generated files

The CLI writes:

- `terraform.tf` - AWS/Terraform-style platform skeleton.
- `kubernetes.yaml` - Kubernetes deployment/runtime controls.
- `prometheus-rules.yaml` - alert and SLO rules.
- `incident-runbook.md` - operational runbook.
- `ci.yml` - CI gate example.
- `policy-report.json` - deterministic reliability review score.

The included example is expected to score 100/100.

from __future__ import annotations

def emit_terraform(plan: dict) -> str:
    service = plan["service_name"]
    retention = plan["terraform_controls"].get("central_log_retention_days", 90)
    return f'''terraform {{
  backend "s3" {{
    bucket         = "{service}-tfstate"
    key            = "{plan['environment']}/terraform.tfstate"
    region         = "{plan['region']}"
    encrypt        = true
    dynamodb_table = "{service}-tf-locks"
  }}
}}

module "eks" {{
  source                  = "terraform-aws-modules/eks/aws"
  cluster_name            = "{service}"
  cluster_version         = "1.30"
  subnet_ids              = module.vpc.private_subnets
  enable_irsa             = true
  cluster_endpoint_public_access = false
}}

resource "aws_kms_key" "platform" {{
  description             = "Encrypt Remote Build employment rail data"
  deletion_window_in_days = 30
  enable_key_rotation     = true
}}

resource "aws_cloudwatch_log_group" "platform" {{
  name              = "/remote-build/{service}"
  retention_in_days = {retention}
  kms_key_id        = aws_kms_key.platform.arn
}}

resource "aws_db_instance" "metadata" {{
  identifier              = "{service}-metadata"
  engine                  = "postgres"
  storage_encrypted       = true
  backup_retention_period = 14
  multi_az                = true
  publicly_accessible     = false
}}
'''


def emit_kubernetes(plan: dict) -> str:
    docs = []
    for workload in plan["workloads"]:
        name = workload["name"]
        docs.append(f'''apiVersion: apps/v1
kind: Deployment
metadata:
  name: {name}
  labels:
    app.kubernetes.io/name: {name}
    app.kubernetes.io/part-of: {plan['service_name']}
spec:
  replicas: {workload['replicas']}
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: {name}
  template:
    metadata:
      labels:
        app.kubernetes.io/name: {name}
    spec:
      serviceAccountName: {name}
      securityContext:
        runAsNonRoot: true
      containers:
        - name: {name}
          image: ghcr.io/userbox020/{plan['service_name']}/{name}:main
          ports:
            - containerPort: 8080
          resources:
            requests:
              cpu: {workload['resources']['requests']['cpu']}
              memory: {workload['resources']['requests']['memory']}
          readinessProbe:
            httpGet:
              path: /readyz
              port: 8080
          livenessProbe:
            httpGet:
              path: /healthz
              port: 8080
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {name}
spec:
  minReplicas: {workload['hpa']['min_replicas']}
  maxReplicas: {workload['hpa']['max_replicas']}
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {name}
  metrics:
    - type: Resource
      resource:
        name: cpu
        target:
          type: Utilization
          averageUtilization: {workload['hpa']['cpu_target_percent']}
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: {name}
spec:
  minAvailable: 1
  selector:
    matchLabels:
      app.kubernetes.io/name: {name}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: {name}-default-deny
spec:
  podSelector:
    matchLabels:
      app.kubernetes.io/name: {name}
  policyTypes: [Ingress, Egress]
''')
    return "\n---\n".join(docs)


def emit_prometheus_rules(plan: dict) -> str:
    service = plan["service_name"]
    latency = plan["slo"]["p95_latency_ms"] / 1000
    freshness = plan["slo"]["queue_freshness_minutes"] * 60
    return f'''apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: {service}-sre-alerts
spec:
  groups:
    - name: {service}.slo
      rules:
        - alert: RemoteBuildAvailabilityBudgetBurn
          expr: sum(rate(http_requests_total{{service="{service}",status=~"5.."}}[5m])) / sum(rate(http_requests_total{{service="{service}"}}[5m])) > 0.01
          for: 10m
          labels:
            severity: page
          annotations:
            summary: "Availability error budget is burning too quickly"
        - alert: RemoteBuildP95LatencyHigh
          expr: histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket{{service="{service}"}}[5m])) by (le)) > {latency}
          for: 15m
          labels:
            severity: ticket
          annotations:
            summary: "p95 latency above SLO"
        - alert: RemoteBuildQueueFreshnessStale
          expr: remote_build_oldest_pending_job_age_seconds > {freshness}
          for: 10m
          labels:
            severity: page
          annotations:
            summary: "Compliance worker queue freshness breached"
'''


def emit_runbook(plan: dict) -> str:
    service = plan["service_name"]
    return f'''# Incident Runbook - {service}

## Scope

Use this runbook for API, MCP gateway, and compliance-worker incidents affecting Remote Build-style employment infrastructure.

## First 10 Minutes

1. Confirm whether the issue is availability, latency, queue freshness, customer connector errors, or data-integrity risk.
2. Check the Prometheus alerts, Grafana service dashboard, CloudWatch logs, and recent deployment events.
3. If customer traffic is degraded, freeze non-emergency deploys and announce incident ownership in the on-call channel.
4. Roll back the last deployment if symptoms started after a release and no data migration blocks rollback.

## Diagnosis

- Compare `connector-api`, `mcp-gateway`, and `compliance-worker` error rates.
- Inspect queue age and dead-letter queue growth before scaling workers.
- Check AWS limits, database connection saturation, DNS errors, and upstream customer API failures.
- Verify no AI-assisted change bypassed tests, secret scanning, or rollback evidence.

## Recovery

- Scale replicas within HPA max only after confirming database headroom.
- Disable a failing connector behind a feature flag rather than degrading all tenants.
- Prefer replayable queues and idempotent repair jobs for compliance-worker recovery.
- Preserve logs and request IDs for the postmortem.

## Postmortem

- Required when customer impact exceeds 15 minutes or any employment/finance data integrity risk appears.
- Include timeline, contributing factors, SLO impact, rollback decision, follow-up owners, and guardrail changes.
'''


def emit_ci_workflow(plan: dict) -> str:
    return '''name: reliability-checks

on:
  pull_request:
  push:
    branches: [main]

jobs:
  test-and-policy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: python -m pip install -e ".[dev]"
      - run: python -m pytest
      - run: python -m remote_build_sre.cli examples/remote_build_service.json --out generated
      - run: test "$(python -c "import json;print(json.load(open('generated/policy-report.json'))['score'])")" = "100"
'''

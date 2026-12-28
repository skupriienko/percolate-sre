# Competitive Research: percolate-sre

**Document Type:** SRE Resilience Modeling, SLO Automation & Chaos Ecosystem Analysis  
**Target System:** `percolate-sre` — zero-dependency Python (`>=3.10`) + Pure Safe Rust engine combining SplitMix64 percolation cascade simulation, Reverse SIR Patient-Zero & Occam fault ranking, Weber-Fechner/Pulsar alert adaptation, and Le Chatelier load-shedding quotas.

---

## 1. Executive Summary

Modern cloud-native resilience tooling—**Sloth**, **Pyrra**, **OpenSLO**, and **Chaos Mesh**—excels at Prometheus multi-window SLO burn-rate alerting, vendor-agnostic SLO specifications, and live Kubernetes fault injection. However, none of them perform **offline statistical-physics modeling** of cascading failure thresholds (`p_c`), **Reverse SIR / minimum-hitting-set** root-cause isolation over service DAGs, **Weber-Fechner** alert chatter adaptation, or **Le Chatelier** load-shedding equilibrium math inside a zero-dependency CLI and Stdio MCP server (`MAX_MCP_CHARS = 8000`).

`percolate-sre` complements Prometheus/SLO and chaos stacks as a **lightweight, deterministic pre-incident and post-incident analytical engine** running offline with zero cloud lock-in.

---

## 2. Key Research Findings

1. **Google SRE's cascading-failure guidance identifies positive feedback loops and retry storms as primary outage amplifiers.** Static thresholds fire too late once retries saturate overloaded dependencies—motivating `equilibrium.py`'s Le Chatelier shedding and Leidenfrost boundary checks.
   - Source: https://sre.google/sre-book/addressing-cascading-failures/
2. **Sloth (~2.6k GitHub stars) automates Prometheus multi-window, multi-burn-rate SLO rules.** It translates concise YAML specs into production-ready recording and alerting rules, reducing alert fatigue compared to static thresholds.
   - Source: https://github.com/slok/sloth
3. **Pyrra (~1.6k GitHub stars) adds an accessible Web UI and Kubernetes operator for SLOs.** Teams visualize error budgets and burn rates directly inside Prometheus-backed clusters.
   - Source: https://github.com/pyrra-dev/pyrra
4. **OpenSLO standardizes vendor-agnostic SLO/SLI schemas.** It provides portable YAML definitions across Prometheus, Datadog, and Dynatrace without prescribing graph percolation or root-cause solvers.
   - Source: https://openslo.com/
5. **Chaos Mesh (~8k+ GitHub stars, CNCF) validates resilience via live Kubernetes fault injection.** Injecting network delays, pod kills, and CPU stress complements offline Monte-Carlo percolation modeling.
   - Source: https://github.com/chaos-mesh/chaos-mesh
6. **SplitMix64 provides fast, deterministic, statistically sound PRNG sequences across Python and Rust.** Implementing the same SplitMix64 state transition in both planes guarantees bit-identical Monte-Carlo percolation outcomes.
   - Source: https://en.wikipedia.org/wiki/SplitMix

---

## 3. Competitor Profiles

### 3.1 Sloth (`slok/sloth`)

- **Architecture:** Go CLI and Kubernetes operator compiling YAML SLO specs into Prometheus recording and multi-burn-rate alerting rules.
- **Strengths:** Battle-tested Prometheus integration, clean multi-window burn-rate alerts, and strong adoption (~2.6k stars).
- **Gaps vs `percolate-sre`:** Requires Prometheus/K8s; no percolation `p_c` modeling, Patient-Zero ranking, or Le Chatelier shedding math.
- **Source:** https://github.com/slok/sloth

### 3.2 Pyrra (`pyrra-dev/pyrra`)

- **Architecture:** Kubernetes operator + Web UI for managing and visualizing Prometheus-backed SLOs and error budgets.
- **Strengths:** Accessible error-budget dashboard and simple CRD workflow (~1.6k stars).
- **Gaps vs `percolate-sre`:** Observability-stack coupled; no offline graph percolation or minimum-hitting-set diagnosis.
- **Source:** https://github.com/pyrra-dev/pyrra

### 3.3 OpenSLO (`openslo.com`)

- **Architecture:** Open specification standardizing SLO/SLI definitions across monitoring vendors.
- **Strengths:** Eliminates vendor lock-in for SLO metadata.
- **Gaps vs `percolate-sre`:** Declarative schema standard rather than a simulation, diagnosis, or load-shedding engine.
- **Source:** https://openslo.com/

### 3.4 Chaos Mesh (`chaos-mesh/chaos-mesh`)

- **Architecture:** CNCF-incubated cloud-native chaos engineering platform injecting live faults into Kubernetes clusters.
- **Strengths:** Realistic production-like fault testing across network, pod, I/O, and kernel layers (~8k+ stars).
- **Gaps vs `percolate-sre`:** Requires a live cluster and mutates runtime traffic; not an offline zero-dep analytical simulator.
- **Source:** https://github.com/chaos-mesh/chaos-mesh

---

## 4. Multi-Dimensional Comparison Matrix

| Dimension | `percolate-sre` | `Sloth` | `Pyrra` | `OpenSLO` | `Chaos Mesh` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Bond/site percolation (`p_c`)** | Built-in | No | No | No | No |
| **Patient-Zero & Occam MHS** | Built-in | No | No | No | No |
| **Weber-Fechner + Pulsar alerts** | Built-in | Burn-rate | Burn-rate | Schema | No |
| **Le Chatelier load-shedding** | Built-in | No | No | No | No |
| **Live K8s fault injection** | No | No | No | No | Built-in |
| **Prometheus SLO rule gen** | No | Built-in | Built-in | Schema | No |
| **Stdio MCP server (`8KB`)** | 6 tools | No | No | No | No |
| **Runtime dependencies** | `0` (stdlib) | Go / Prom | Go / Prom | YAML/Go | K8s cluster |
| **Offline deterministic runs** | Yes | Build-time | Cluster | Schema | Cluster |

---

## 5. When Competitors Are Strictly Superior

- Choose **Sloth** when generating production Prometheus multi-window, multi-burn-rate SLO alerting rules from YAML.
- Choose **Pyrra** when you want an out-of-the-box Kubernetes operator and Web UI for visualizing error budgets.
- Choose **OpenSLO** when standardizing SLO definitions across multiple monitoring vendors (Datadog, Prometheus, Dynatrace).
- Choose **Chaos Mesh** when executing live fault-injection experiments inside Kubernetes clusters.

---

## 6. Hybrid SRE Workflow

1. Model service DAG fragility offline with **`percolate-sre`** (`percolate`, `diagnose`, `adapt`, `shed`) before outages occur.
2. Codify resulting SLO targets and multi-window burn-rate alerts using **OpenSLO**, **Sloth**, or **Pyrra**.
3. Validate cascading-failure defenses in staging using **Chaos Mesh** and feed exported metric slices back into `percolate-sre`.

---

## 7. Verification & Benchmark Posture

`percolate-sre` publishes no fabricated competitor latency figures. Local checks verify SplitMix64 bit-identical parity between Python and Rust, Occam MHS minimality, Weber-Fechner suppression, and Le Chatelier shedding quotas.

---

## 8. Verified Primary Sources

- https://sre.google/sre-book/addressing-cascading-failures/
- https://github.com/slok/sloth
- https://github.com/pyrra-dev/pyrra
- https://openslo.com/
- https://github.com/chaos-mesh/chaos-mesh
- https://en.wikipedia.org/wiki/SplitMix

---

## 9. Maintenance & Re-Evaluation Triggers

- Re-evaluate graph export adapters as OpenTelemetry Service Graph schemas stabilize.
- Keep honest boundary notes that live fault injection (`kintsugi-chaos` / **Chaos Mesh**) and inline OTLP proxying (`otel-breaker`) are outside scope.

---

## 10. Quick Subcommand Reference

| Subcommand | Module | Key Output |
| :--- | :--- | :--- |
| `percolate-sre percolate` | `percolator.py` | `p_c`, giant-component survival, blast prob |
| `percolate-sre diagnose` | `diagnosis.py` | Patient-Zero rank & Occam fault set |
| `percolate-sre adapt` | `adapter.py` | Suppressed chatter & Pulsar spikes |
| `percolate-sre shed` | `equilibrium.py` | Le Chatelier traffic-tier quotas |
- Re-verify SplitMix64 parity across Python and Rust on every release.
- Confirm `percolate-sre-mcp` stays within the `MAX_MCP_CHARS = 8000` ceiling.

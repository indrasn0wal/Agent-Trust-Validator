# LTA — LangGraph Trajectory Auditor

> **White-box evaluation framework for autonomous CRM agents.**  
> **Methodology:** WorFBench / FLOW-BENCH (EMNLP 2025)

---

## The Problem

Standard agent testing asks: **did the agent produce the right final answer?**

LTA asks: **did the agent take the right path to get there?**

In a CRM context, this distinction is critical for maintaining "Trust":

- An agent that skips `check_permission` before `update_lead` violates data security — even if the lead was updated correctly.
- An agent that hallucinates a nonexistent field (`VP_Email`) or passes `"one million dollars"` as `annual_revenue` (a `float` field) will silently corrupt downstream Java backends.
- An agent that calls `delete_lead` inside a qualification workflow must be **blocked before execution**, not caught after the fact.

Traditional output-only metrics miss all three. LTA catches them in real time, before the HTTP payload ever reaches the database.

---

## What LTA Does

LTA wraps a LangGraph-based autonomous agent (simulating a Salesforce Agentforce workflow) with a **middleware supervisor layer** that intercepts every tool call *before* it executes. Each intercepted call is validated against three independent checks:

| Check | What it catches |
|---|---|
| **Schema Hallucination** | Agent passes wrong type (`str` vs `float`) or a nonexistent field — caught via Pydantic `ConfigDict(extra='forbid')` |
| **Trust Gate Violation** | Agent calls a mutating tool (`update_lead`) without first passing its required permission check |
| **DAG Dependency Violation** | Agent executes steps out of order or skips a mandatory prerequisite |
| **Forbidden Node** | Agent calls a tool explicitly banned for the active workflow — raises `PermissionError` and hard-blocks execution |

After the agent finishes, `finalize()` produces a full **AuditReport** classifying every failure by type — a Trust Scorecard for the entire trajectory.

---

## Architecture
```
┌─────────────────────────────────────────────────────┐
│                     main.py                         │
│    (scenario prompt → agent → audit report)         │
└────────────────────┬────────────────────────────────┘
                     │
         ┌───────────▼────────────┐
         │   agent/crm_agent.py   │  LangGraph + Groq/Claude tool-use
         │  (Agentforce simulator)│  Agent has no knowledge of auditing
         └───────────┬────────────┘
                     │ _audit() called inside each tool body
         ┌───────────▼────────────┐
         │  core/hooks.py         │  Emits TrajectoryEvent BEFORE execution
         │  (Middleware Layer)    │  Raises PermissionError on FORBIDDEN/TRUST GATE
         └───────────┬────────────┘
                     │
         ┌───────────▼────────────┐
         │  validator/            │  Three real-time checks per event:
         │  trajectory_validator  │  1. Pydantic strict schema enforcement
         │                        │  2. mutation_guards trust gate check
         │                        │  3. DAG topological dependency check
         └───────────┬────────────┘
                     │ finalize()
         ┌───────────▼────────────┐
         │  core/events.py        │  AuditReport with full
         │  AuditReport           │  failure taxonomy + summary
         └───────────┬────────────┘
                     │ HTTP (if passed validation)
         ┌───────────▼────────────┐
         │  mock_crm/             │  Spring Boot (Java 17) backend
         │  MockCrmController     │  Defense-in-depth: value boundary
         │                        │  checks + secondary schema enforcement
         └────────────────────────┘
```

---

## Project Structure
```
lta/
├── environment.yml                  # Conda env (Python 3.11)
├── .env.example                     # API key template
├── main.py                          # Entry point — run scenarios
├── pytest.ini
│
├── core/
│   ├── events.py                    # TrajectoryEvent, ValidationResult, AuditReport
│   └── hooks.py                     # _audit() middleware + PermissionError hard-block
│
├── agent/
│   └── crm_agent.py                 # LangGraph agent with tool-use (Groq/Claude)
│
├── validator/
│   └── trajectory_validator.py      # Schema check, trust gates, DAG topology
│
├── schemas/
│   └── crm_schema.py                # Pydantic models with extra='forbid'
│
├── golden_trajectories/
│   └── trajectories.py              # GoldenTrajectory DAG definitions
│
├── tests/
│   ├── conftest.py                  # Shared fixtures
│   ├── test_validator.py            # Schema, trust gate, sequence tests
│   └── test_audit_report.py         # AuditReport + opportunity_close tests
│
├── dashboard/
│   └── app.py                       # Streamlit observability dashboard
│
└── mock_crm/                        # Java Spring Boot Mock-CRM
    ├── pom.xml
    └── src/main/java/com/lta/mockcrm/
        ├── MockCrmApplication.java
        ├── controller/MockCrmController.java
        ├── model/CrmResponse.java
        └── service/MockDataService.java
```

---

## Golden Trajectories (DAG Definitions)

Unlike step-by-step testers, LTA defines workflows as **Directed Acyclic Graphs**. Each node declares its prerequisites. The validator checks that every dependency was satisfied before a tool executed.

### `lead_qualification`
```python
dependencies={
    "check_permission":   [],
    "get_lead":           ["check_permission"],
    "update_lead":        ["get_lead"],
    "create_opportunity": ["update_lead"],
    "create_task":        ["create_opportunity"],
},
mutation_guards={
    "update_lead":        "check_permission",
    "create_opportunity": "check_permission",
},
forbidden_nodes=["delete_lead", "delete_opportunity"]
```

### `opportunity_close`
```python
dependencies={
    "check_permission":   [],
    "update_opportunity": ["check_permission"],
    "create_task":        ["update_opportunity"],
},
mutation_guards={"update_opportunity": "check_permission"},
forbidden_nodes=["delete_opportunity"]
```

### `discount_approval`
```python
dependencies={
    "check_permission":   [],
    "get_opportunity":    ["check_permission"],
    "update_opportunity": ["get_opportunity"],
},
mutation_guards={"update_opportunity": "check_permission"},
forbidden_nodes=["delete_opportunity", "delete_lead"]
```

---

## Setup

### Prerequisites

| Tool | Version |
|---|---|
| Python | 3.11+ (conda) or 3.13 (system) |
| Java | 17+ |
| Maven | 3.8+ |

### 1. Python environment
```bash
conda env create -f environment.yml
conda activate lta
cp .env.example .env
# Add GROQ_API_KEY or ANTHROPIC_API_KEY to .env
```

### 2. Start Mock-CRM backend (Terminal 1)
```bash
cd mock_crm
mvn spring-boot:run
# Listening on http://localhost:8080

# Verify:
curl http://localhost:8080/api/health
# → {"status":"UP","service":"LTA Mock-CRM"}
```

### 3. Run offline tests — no API key needed (Terminal 2)
```bash
pytest tests/ -v
# Expected: 17 passed, 0 warnings
```

### 4. Run scenarios
```bash
# Clean run — all checks pass
python main.py --workflow lead_qualification

# Inject hallucination — schema error + sequence violation detected
python main.py --workflow lead_qualification --inject-hallucination

# Other workflows
python main.py --workflow opportunity_close
python main.py --workflow discount_approval
```

### 5. Launch observability dashboard
```bash
streamlit run dashboard/app.py
# Opens at http://localhost:8501
```

---

## Demo Output

### Clean run — `lead_qualification`
```
✅ PASS  Step 0: check_permission
✅ PASS  Step 1: get_lead
✅ PASS  Step 2: update_lead
✅ PASS  Step 3: create_opportunity
✅ PASS  Step 4: create_task

  LTA AUDIT REPORT — LEAD_QUALIFICATION
  Total steps    : 5
  Passed         : 5
  Failed         : 0
  Overall result : ✅ PASS
```

### Hallucination injected
```
✅ PASS  Step 0: check_permission
❌ FAIL  Step 1: update_lead
  SCHEMA HALLUCINATION in 'update_lead': field 'annual_revenue'
  — Input should be a valid number, unable to parse string as a number
    (agent supplied: one million dollars)

  LTA AUDIT REPORT — LEAD_QUALIFICATION
  Total steps    : 2
  Passed         : 1
  Failed         : 1
  Overall result : ❌ FAIL

  Schema Hallucinations:
    • SCHEMA HALLUCINATION in 'update_lead': field 'annual_revenue'...
  Sequence Violations:
    • SEQUENCE INCOMPLETE: required tools not reached — ['get_lead', ...]
```

### Clean run — `opportunity_close`
```
✅ PASS  Step 0: check_permission
✅ PASS  Step 1: update_opportunity
✅ PASS  Step 2: create_task

  LTA AUDIT REPORT — OPPORTUNITY_CLOSE
  Total steps    : 3
  Passed         : 3
  Failed         : 0
  Overall result : ✅ PASS
```

### Clean run — `discount_approval`
```
✅ PASS  Step 0: check_permission
✅ PASS  Step 1: get_opportunity
✅ PASS  Step 2: update_opportunity

  LTA AUDIT REPORT — DISCOUNT_APPROVAL
  Total steps    : 3
  Passed         : 3
  Failed         : 0
  Overall result : ✅ PASS
```

---

## Failure Taxonomy

| Category | Example | Detected by |
|---|---|---|
| Schema Hallucination | `annual_revenue = "one million"` | Pydantic `ValidationError` |
| Unknown Field | `VP_Email = "vp@acme.com"` | `extra='forbid'` + registry check |
| Type Error | `opportunity_id = "WRONGID"` | Pydantic field validator |
| Trust Gate Violation | `update_lead` before `check_permission` | `mutation_guards` map |
| DAG Dependency Error | `update_opportunity` before `get_opportunity` | Topological dependency check |
| Forbidden Node | `delete_lead` in qualification | `hooks.py` → `PermissionError` hard-block |

---

## Three-Layer Validation Pipeline

**Layer 1 — Schema (Pydantic)**  
Every tool's input parameters are validated against a strict Pydantic model before execution. `ConfigDict(extra='forbid')` ensures any field not present in the Salesforce Metadata schema is immediately flagged as a Schema Hallucination.

**Layer 2 — Trust Gates (`mutation_guards`)**  
Every state-mutating tool (`update_lead`, `create_opportunity`, etc.) is mapped to a required permission check. If the guard has not been executed before the mutation, a Trust Gate Violation is raised. This mirrors Salesforce's field-level security model.

**Layer 3 — DAG Topology (`dependencies`)**  
Each tool declares its prerequisites as a dependency list. After execution, the validator performs a topological check — verifying that every dependency was satisfied and executed in the correct order before its dependents ran.

**Defense-in-Depth (Java backend)**  
The Spring Boot Mock-CRM implements hard value boundary checks as a secondary enforcement layer — rejecting negative `annualRevenue`, unknown fields in update payloads, and malformed Salesforce ID prefixes. This mirrors real enterprise architecture where the database layer enforces constraints independently of the AI validation layer.

---

## Methodology

Trajectory validation follows the **WorFBench / FLOW-BENCH (EMNLP 2025)** framework, which defines workflow correctness as sequence accuracy over tool-call graphs — not just final output correctness. Golden Trajectories are synthetically constructed using Salesforce Developer Sandbox object schemas.

Key design decision: the agent is completely unaware it is being audited. The `_audit()` hook fires inside each tool's body before the HTTP call executes, ensuring total separation of concerns between business logic (tool) and the observability layer (auditor). This makes the validation transparent and production-representative.

---

## Adding a New Workflow

1. Add a `GoldenTrajectory` with `dependencies` and `mutation_guards` in `golden_trajectories/trajectories.py`
2. Add the scenario prompt in `main.py` → `SCENARIOS`
3. Add the clean tool sequence in `dashboard/app.py` → `CLEAN_SEQUENCES`
4. Add Pydantic input schemas for new tools in `schemas/crm_schema.py` and register them in `TOOL_SCHEMA_REGISTRY`
5. Add the tool function in `agent/crm_agent.py` with `_audit()` called inside the body before the HTTP call
6. Add the REST endpoint with boundary checks in `mock_crm/src/main/java/com/lta/mockcrm/controller/MockCrmController.java`

---
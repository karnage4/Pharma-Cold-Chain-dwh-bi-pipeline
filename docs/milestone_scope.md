# Milestone Scope and Naming

Confirmed 21 November 2026 against `m1-instructions.txt` and `Pharma_Cold_Chain_DWH_BI_Project_Plan.docx`.

## Current submission

The short milestone instructions say to implement the SDI DWH. They require a report of at most five pages covering Airflow design, implementation problems and solutions, data engineering dashboards, DWH problem solving, and oversampling; an Excel file; a demo of at most five minutes; all code; and oversampled data with its dictionary. They do not require the SDI business BI dashboard for this submission and give no date.

The project plan explicitly separates Phase 1 into:

- Milestone 1: 11 November 2026, "implement upto Query layer".
- Milestone 2: 25 November 2026, "complete pipeline with BI and refreshing".

These are dates printed in the plan, not a claim about a revised deadline. Business BI implementation belongs to Phase 1 Milestone 2. Data engineering dashboards remain in current Milestone 1 scope, as explicitly required in its report and in the plan's ingestion, storage, and query monitoring layers. The general plan also describes streaming metrics; retain that requirement and label any micro-batch simulation accurately. Source-row ingestion in bulk alone does not establish a streaming demonstration.

## Current Milestone 1 completion boundary

Historical and generated source files -> API registration -> raw/ODS storage -> validation and typed staging -> SDI dimensions and two facts -> analytical SQL and query optimization/monitoring. Airflow should orchestrate this work. Verify append/retry behavior and warehouse history. Business dashboard refresh is deferred to Phase 1 Milestone 2; two coherent generated batches now provide warehouse evidence and prepare for that later demo.

## Existing branch and folder names

Early repository setup used the project phases as branch numbers. Preserve the shared names and use explicit phase/checkpoint labels:

| Existing or planned branch | Meaning | Tracking files |
|---|---|---|
| `milestone/1-sdi` | Current Phase 1 Milestone 1 SDI DWH | `milestones/m1/handout.md`, `milestones/m1/log.md` |
| `milestone/1-sdi-bi` (planned) | Phase 1 Milestone 2 SDI business BI and refresh | `milestones/phase1-m2-bi/handout.md`, `milestones/phase1-m2-bi/log.md` |
| `milestone/2-inventory` | Phase 2 inventory, expiry, replenishment | `milestones/m2/handout.md`, `milestones/m2/log.md` |
| `milestone/3-traceability` | Phase 3 traceability and cold chain | `milestones/m3/handout.md`, `milestones/m3/log.md` |

The existing inventory branch is not Phase 1's second checkpoint. Create the BI branch from the reviewed integrated SDI DWH when that work begins. Do not rename teammates' branches or merge unfinished work into main just to resolve naming.

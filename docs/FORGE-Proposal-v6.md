# FORGE
### Framework for Optimized Reasoning, Generation and Evaluation

**An Intelligent, Contract-Driven and Evidence-Backed AI Coding Task Factory**

*Generate. Challenge. Validate. Evolve.*

**Innodata Frontier AI Hackathon 2026 — Challenge 01**

---

## 1. Project Overview

FORGE is an intelligent, reusable framework that transforms existing software repositories into realistic, diverse, executable and automatically validated feature-development challenges for evaluating AI coding systems.

The platform combines Agentic AI, Machine Learning, Deep Learning, graph-based repository intelligence, evolutionary algorithms and deterministic software verification within a unified architecture.

Unlike conventional coding task generators, FORGE understands a repository's existing functionality, architecture and dependencies before generating new feature requirements. It independently produces reference implementations and test cases, evaluates their reliability through adversarial testing, and verifies that newly introduced features do not break existing functionality.

Every accepted challenge receives a **Task Quality Passport** containing reproducible evidence of its solvability, test reliability, regression protection, originality and validation history.

FORGE's long-term objective is to enable organizations to evaluate AI coding agents on their own software repositories rather than relying exclusively on generic public benchmarks.

---

### Current Status (4 December 2026)

FORGE is implemented end-to-end: repository ingestion, contract-driven generation, spec-only testing, all 13 acceptance gates, mutation testing, blind solving, embedding-based fingerprinting, Task Quality Passports, task-package export and a live dashboard with offline replay. The backend has 52 automated tests.

On its first successful run with free-tier models, a real Gemini-written task — *Apply Discount Code to Cart* — passed all 13 gates and was independently verified by a third model family. Measured results and their limits are reported in Section 13.

## 2. Problem Statement

Current AI coding evaluation methods face several significant limitations:

- Public benchmarks may become exposed to AI model training data.
- Generic coding challenges do not accurately represent real-world software development.
- Manually creating reliable evaluation tasks is expensive and time-consuming.
- AI-generated challenges may contain ambiguous requirements and incorrect reference implementations.
- Weak test cases may allow incomplete or incorrect solutions to pass.
- New features may unintentionally break existing software functionality.
- Organizations lack reliable methods for comparing AI coding agents on private codebases.

FORGE addresses these challenges through an automated, repository-aware generation and verification strategy that produces executable coding tasks supported by measurable validation evidence.

---

## 3. Project Objectives

- Automatically understand existing software repositories.
- Discover realistic feature-development opportunities.
- Generate clear, achievable and meaningfully diverse coding challenges.
- Produce compatible reference implementations.
- Independently generate feature and regression tests.
- Detect incorrect implementations through adversarial mutation testing.
- Use Deep Learning to identify semantically similar challenges.
- Introduce evolutionary algorithms for meaningful task variation.
- Develop ML-based difficulty prediction as sufficient evaluation data becomes available.
- Generate reproducible quality evidence for every accepted task.
- Maintain compatibility with the supplied repository and official task interface.

---

## 4. System Architecture

FORGE consists of six interconnected engines that collectively form one reusable task-generation strategy.

| Engine | Primary Function |
|---|---|
| **FORGE DNA** | Repository intelligence and code understanding |
| **FORGE GENESIS** | Intelligent feature discovery and contract-driven task generation |
| **FORGE EVOLVE** | Evolutionary task generation and behavioural diversity |
| **FORGE VERIFY** | Independent testing and adversarial validation |
| **FORGE TRUST** | Quality assessment and reproducible evidence |
| **FORGE ARENA** | AI coding agent evaluation and performance analytics |

### System Flow

Repository Input → Repository Intelligence → Feature Discovery → Task Genome Generation → Public Interface Contract → Reference Implementation and Independent Tests → Adversarial Validation → Quality Passport → Verified Task Package → Optional AI Agent Evaluation.

Invalid tasks are rejected or returned for controlled repair before acceptance.

---

## 5. Core Features and Innovations

### 5.1 FORGE DNA — Repository Intelligence

FORGE automatically analyses the supplied repository to identify its:

- Programming languages and frameworks.
- Functions, classes and modules.
- Dependencies and architectural relationships.
- Existing functionality and test coverage.
- Git history and repository versions.
- Potential feature-development opportunities.

Abstract Syntax Trees, dependency graphs and graph-aware semantic retrieval enable the system to understand the relationships between different software components.

Pretrained transformer-based embedding models provide additional semantic understanding of source code and requirements.

**Technologies:** Tree-sitter, AST, NetworkX, GraphRAG-style retrieval and Qwen3 Embeddings.

### 5.2 FORGE GENESIS — Intelligent Feature Discovery

FORGE generates realistic feature-development challenges through two approaches:

**Historical Feature Mining:** Extracts meaningful development patterns from historical commits and pull requests.

**Synthetic Feature Generation:** Discovers missing functionality and realistic extension opportunities within the existing repository.

Historical and synthetic challenges are labelled separately to maintain transparency regarding potential benchmark contamination.

### 5.3 Public Interface Contract

Every generated challenge contains a structured contract defining the public behaviour that implementations must expose.

Depending on the task, the contract specifies:

- Function and method signatures.
- API endpoints.
- Input and output types.
- Expected behaviour.
- Error conditions.
- State changes.
- Compatibility requirements.
- Acceptance criteria.

The contract ensures that independently developed implementations can be evaluated consistently without restricting their internal implementation unnecessarily.

The MVP uses contract-visible evaluation to prioritize reproducibility. Contract-minimal evaluation remains a future research extension for measuring broader software design capabilities.

### 5.4 FORGE EVOLVE — Task Genome and Evolutionary AI

Every generated challenge is represented as a structured Task Genome containing:

- Target software module.
- Feature category.
- Functional requirements.
- Public interface contract.
- Behavioural constraints.
- Dependencies.
- Edge cases.
- Complexity characteristics.
- Required coding capabilities.

Evolutionary operations modify these characteristics to create genuinely different challenges rather than simply changing their wording.

MAP-Elites and quality-diversity optimization are proposed to preserve strong challenges across different difficulty levels, feature categories and architectural complexity.

Every evolved challenge must independently pass the validation pipeline.

### 5.5 Autonomous Multi-Agent Architecture

FORGE uses specialized AI agents with clearly separated responsibilities.

| Agent | Responsibility |
|---|---|
| Architect | Understands repository architecture and dependencies |
| Creator | Discovers features and generates requirements |
| Developer | Produces reference implementations |
| Tester | Independently generates feature tests |
| Adversary | Produces incorrect implementations to challenge tests |
| Blind Solver | Attempts independent task resolution |
| Optimizer | Improves task diversity and generation strategies |
| Auditor | Reviews disagreements and validation evidence |

The Tester cannot access the reference implementation during initial test generation.

The Blind Solver cannot access hidden tests, reference implementations or privileged generation information.

Agent permissions, artifact access and acceptance decisions are controlled by the orchestration system.

### 5.6 FORGE VERIFY — Deterministic Validation

FORGE executes generated implementations inside isolated environments and evaluates them using multiple verification mechanisms:

- Baseline repository testing.
- Reference implementation testing.
- Independent feature testing.
- Regression testing.
- Adversarial mutation testing.
- Stub and hardcoded implementation detection.
- Repeated execution for observed test stability.
- Independent blind solving where available.

Property-based testing, metamorphic testing and formal constraint verification can further strengthen the validation pipeline in subsequent development stages.

Acceptance decisions depend on executable evidence rather than subjective AI-generated quality scores.

### 5.7 Adversarial Mutation Testing

FORGE deliberately introduces incorrect behaviour into reference implementations to determine whether generated tests are sufficiently reliable.

Examples include:

- Incorrect logical conditions.
- Missing validation rules.
- Boundary-condition errors.
- Incorrect return values.
- Incomplete feature implementations.
- Hardcoded outputs.

The proposed standard acceptance policy requires at least ten eligible mutants and a mutation detection score of at least 80%.

Invalid and suspected equivalent mutants are separately documented.

This ensures that the tests do more than simply approve the reference implementation.

**Implemented.** Mutants are generated with custom AST operators (comparison flip, boundary shift, boolean negation, arithmetic swap, constant return, raise removal, branch removal) applied only to functions touched by the reference patch.

**Behaviour-level strengthening round.** When G09 fails, the Tester receives one bounded round of hints describing *which requirement and which kind of fault* went undetected (for example, "an off-by-one change at a boundary in R2 was not detected"). It never sees mutant code, diffs, file locations or the reference implementation; an isolation test enforces this. All verification gates are then re-run. If the score remains below threshold, the task is rejected.

### 5.8 Independent Verification

An independent coding agent attempts to implement a challenge without seeing the original reference solution or hidden tests.

Where possible, the independent solver uses a different model family from the reference Developer.

FORGE provides two verification levels:

**FORGE Validated:** The task passes all mandatory acceptance gates.

**FORGE Independently Verified:** The task additionally receives sufficiently independent blind-solving or expert verification.

An unsuccessful blind-solving attempt does not automatically establish that a challenge is invalid.

**Implemented.** The current configuration uses three model families: Gemini (creator and developer), GPT-OSS-120B on Groq (tester) and Qwen 3.8 27B on Groq (blind solver). The solver's prompt builder accepts only the public specification, visible tests and original target files; this boundary is covered by a unit test. Solver outcomes, model identities and family independence are recorded in the passport. A failed solver attempt never rejects a task — it remains FORGE Validated.

### 5.9 Deep Learning-Based Task Fingerprinting

FORGE detects repetitive challenges before acceptance (gate G12).

**Implemented:** semantic fingerprinting with transformer embeddings (`gemini-embedding-001`) over each task's summary, requirements and interface signatures, compared by cosine similarity against every previously accepted task for the same repository (threshold 0.85). Embeddings are cached on disk. When no embedding provider is available, FORGE falls back to TF-IDF similarity, and the passport records which method was used.

**Planned:** structural (AST and dependency-graph) and behavioural (test-signature) fingerprints, combined with the semantic score.

This promotes meaningful benchmark diversity and reduces repetitive task generation.

### 5.10 Machine Learning-Based Difficulty Prediction

FORGE currently assigns a transparent, normalised (0–1) heuristic difficulty score. Every passport records the raw inputs, caps and weights, including requirement count, interface symbols, affected modules, reference patch size, edge-case count, cyclomatic complexity of changed functions and eligible mutants.

A calibration command (`forge calibrate`) fits a logistic-regression model of blind-solver success against these features using leave-one-repository-out cross-validation, and reports AUC. It runs only once at least 20 real solver outcomes exist; below that, it reports insufficient data. Calibration outputs never influence acceptance.

Tree-based models (XGBoost, Random Forest) and SHAP explanations remain future work once enough labelled outcomes have been collected.

### 5.11 Task Quality Passport

Every accepted challenge receives a machine-readable and human-readable Task Quality Passport containing:

- Unique task identifier.
- Starting repository version and Git commit.
- Feature requirements and interface contract version.
- Reference implementation results.
- Feature and regression test results.
- Mutation testing score.
- Independent verification status.
- Observed test stability.
- Difficulty estimate.
- Capability classifications.
- Semantic similarity assessment.
- Generation and repair history.
- Execution environment information.
- Cryptographic artifact hashes.

The passport enables developers, researchers and organizations to inspect and reproduce the evidence supporting a task's acceptance.

### 5.12 FORGE ARENA — AI Capability Evaluation

FORGE ARENA is an optional evaluation platform that compares AI coding systems on verified repository-specific challenges.

It measures:

- Feature implementation success.
- Logical reasoning.
- Multi-file development.
- Edge-case handling.
- Architectural understanding.
- Regression avoidance.
- Execution time.
- Token consumption.
- Cost per successful task.

Capability-specific assessments are derived from Task Genome classifications and reported only when sufficient evaluation data exists.

The platform maintains a fixed evaluation suite separately from adaptive task generation to support consistent comparisons.

---

## 6. Mandatory Task Acceptance Criteria

Every task must satisfy the following conditions before receiving the FORGE Validated designation.

| Gate | Acceptance Requirement |
|---|---|
| G01 | Valid specification schema |
| G02 | Public interface contract present |
| G03 | No unresolved identified ambiguity flags |
| G04 | Starting repository version recorded |
| G05 | Reference implementation executes successfully |
| G06 | Feature tests pass against reference implementation |
| G07 | Missing functionality is detected on the original repository |
| G08 | Protected regression tests pass |
| G09 | Mutation testing threshold is satisfied |
| G10 | Selected stub and hardcoded implementations fail |
| G11 | Consistent outcomes across required repeated runs |
| G12 | No unresolved near-duplicate classification |
| G13 | Compliance with the supplied task interface |

Quality scores cannot override mandatory validation failures.

Disagreements between implementations and tests are documented and rejected or quarantined during the MVP. Advanced automated arbitration can be introduced later.

---

## 7. Algorithms and Intelligence Techniques

| Algorithm or Technique | Application | Status |
|---|---|---|
| AST traversal + dependency graph (NetworkX, PageRank) | Repository analysis, prompt context selection | Implemented |
| Contract-driven structured generation (JSON schema) | Specs, references, tests | Implemented |
| Spec-only test generation (isolated prompt builders) | Independent tests | Implemented |
| Custom AST mutation operators | Test-suite reliability (G09) | Implemented |
| Behaviour-level test strengthening | Recovering weak test suites without leaking code | Implemented |
| Stub / hard-coded solution attacks | G10 | Implemented |
| Transformer embeddings + cosine similarity | Duplicate detection (G12) | Implemented (TF-IDF fallback) |
| Heuristic difficulty scoring | Difficulty estimate | Implemented |
| Logistic regression, leave-one-repo-out CV | Difficulty calibration | Implemented, awaiting ≥20 real outcomes |
| Blind solving by a third model family | Independent verification | Implemented |
| Structured Task Genome | Behavioural feature representation | Partial (spec + capability tags) |
| MAP-Elites / genetic algorithms | Quality-diversity task evolution | Future |
| Property-based testing | Behavioural verification | Future |
| XGBoost, Random Forest, SHAP | Learned difficulty + explanations | Future (data-dependent) |
| Thompson Sampling, Item Response Theory | Adaptive generation, ability calibration | Research |
| SMT solving | Formal requirement validation | Research |
| Graph Neural Networks, Reinforcement Learning | Learned representations, adaptive optimisation | Future |

## 8. Proposed Technology Stack

Implemented stack:

| Category | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Pydantic v2, Typer CLI, uv |
| Model integration | LiteLLM with per-provider rate limiting, retries, fallback chains, disk cache, `forge doctor` health checks |
| Models (free tier) | Gemini 3.5 Flash / Flash-Lite (creator, developer), GPT-OSS-120B via Groq (tester), Qwen 3.8 27B via Groq (solver), gemini-embedding-001 (fingerprints) |
| Repository analysis | Python AST, NetworkX |
| Verification | pytest + JUnit XML, custom AST mutation engine |
| Storage | SQLite, file-based run artifacts |
| Machine learning | scikit-learn (difficulty calibration) |
| Execution | Docker runner with local-subprocess fallback (recorded in the passport) |
| Frontend | React, TypeScript, Vite, Tailwind CSS, TanStack Query, React Flow, Recharts |
| Real-time | Server-Sent Events |
| Integrity | Git, SHA-256 artifact hashes |

Future additions (only when justified by workload): Tree-sitter for multi-language support, PostgreSQL, Qdrant, gVisor or microVM isolation, Hypothesis, pyribs (MAP-Elites), XGBoost and SHAP, Z3.

## 9. Complete System Workflow

1. Import the supplied working software repository.
2. Identify its language, dependencies and starting Git commit.
3. Configure the execution environment and perform baseline testing.
4. Analyse source code and construct a repository dependency graph.
5. Discover realistic feature-development opportunities.
6. Generate structured Task Genomes.
7. Compile feature requirements and public interface contracts.
8. Independently generate reference implementations and tests.
9. Execute implementations inside isolated environments.
10. Perform feature, regression and adversarial mutation testing.
11. Reject or quarantine challenges that fail mandatory validation.
12. Assess task difficulty, originality and behavioural diversity.
13. Generate a Task Quality Passport.
14. Export the verified task using the official task interface.
15. Optionally evaluate AI coding agents and collect performance outcomes.
16. Use accumulated outcomes to improve future generation strategies.

---

## 10. Expected Output

Every accepted challenge produces an executable task package containing:

**Public artifacts**

- Feature specification.
- Public interface contract.
- Starting repository information.
- Visible example tests.

**Sealed evaluation artifacts**

- Reference implementation.
- Hidden feature tests.
- Protected regression tests.
- Validation reports.
- Task Quality Passport.

**Execution artifacts**

- Dependency configuration.
- Execution environment specification.
- Artifact integrity manifest.
- Reproduction instructions.

Reference implementations and hidden grading artifacts remain inaccessible to evaluated agents.

The final export format follows the organizer's supplied task interface.

---

## 11. Security and Privacy

FORGE treats generated code and repository content as potentially untrusted.

Its proposed security architecture includes:

- Isolated execution environments.
- Non-root execution.
- Restricted network access.
- CPU, memory and execution-time limits.
- Protected hidden tests.
- Restricted filesystem permissions.
- Secret and credential detection.
- Repository prompt-injection mitigation.
- Dependency vulnerability scanning.
- Explicit agent permissions.
- Auditable execution records.

Future enterprise deployments can support private infrastructure, on-premises execution, self-hosted models and customer-controlled data retention.

Private-code guarantees will only be made when the complete deployment architecture satisfies the required data boundaries.

---

## 12. Competitive Differentiation

| Existing System | Primary Focus |
|---|---|
| SWE-bench | Real-world software issue resolution |
| SWE-smith | Scalable software engineering task synthesis |
| R2E-Gym | Procedural software engineering environments |
| SWE-rebench | Automated fresh benchmark collection |
| FEA-Bench | Repository-level feature implementation |
| FeatureBench | Automated feature-oriented benchmark construction |
| FeatBench | Natural-language feature implementation evaluation |
| SEBGen | Self-evolving software engineering benchmarks |
| BenchEvolver | Evolutionary coding challenge generation |
| FORGE | Contract-driven synthetic feature generation with adversarial verification and reproducible quality evidence |

FeatureBench represents the closest related research direction.

FORGE's proposed differentiation lies in combining synthetic feature discovery, explicit interface contracts, structured Task Genomes, independent testing, mutation-based acceptance and per-task Quality Passports.

FORGE does not claim to be the first automated or evolutionary benchmark generator. Its contribution is the proposed integration and practical validation of these mechanisms within one reusable framework.

### Selected Research References

- SWE-bench — arXiv:2310.06770
- SWE-smith — arXiv:2504.21798
- R2E-Gym — arXiv:2504.07164
- FeatureBench — arXiv:2602.10975
- FeatBench — arXiv:2509.22237
- BenchEvolver — arXiv:2606.01286
- SEBGen — September 2026 preprint
- SWE-rebench — NeurIPS 2025
- FEA-Bench — ACL 2025

---

## 13. Research and Evaluation

FORGE is evaluated against a Basic LLM baseline using the same underlying model, repository and comparable inference budget. The baseline generates requirements, reference implementations and tests through a single request without FORGE's graph retrieval, independent agent separation or verification feedback. Both systems are evaluated using the same external acceptance procedure. *The baseline comparison has not yet been run.*

### 13.1 Offline Pipeline Demonstration

With scripted model responses (but real Git, pytest, mutation testing and packaging), a three-candidate run on the demo repository produces one task in each outcome:

| Candidate | Outcome | Evidence |
|---|---|---|
| Bulk pricing | Independently verified | Blind solver passed 7/7 hidden tests |
| Inventory holds | Validated | All 13 gates passed; blind solver passed 5/6 |
| Sales tax | Rejected at G07 | Feature tests already pass on the original repository |

### 13.2 First Live Results (free-tier models, 4 December 2026)

| Metric | Measured value |
|---|---|
| Live runs attempted | 5 (2 candidates each) |
| Tasks passing all 13 gates | 1 |
| Independently verified | 1 (solver passed 7/7 hidden tests; re-graded from its saved response) |
| Accepted task — feature tests | 9 (spec-only, different model family from the developer) |
| Accepted task — mutation score | 18/22 eligible mutants killed (81.8 %) |
| Accepted task — regression suite | 25/25 original tests preserved |
| Accepted task — nearest-duplicate similarity | 0.744 (Gemini embeddings; threshold 0.85) |
| Accepted task — generation and validation time | ≈126 s |
| LLM cost | $0 (free tier) |

These are existence proofs, not benchmark statistics. The sample is far too small to support claims about acceptance rates or superiority over the baseline.

### 13.3 What the Live Runs Revealed

Each failure was handled by FORGE's own safeguards and converted into an engineering fix:

| Run | Observation | Response |
|---|---|---|
| 1 | Provider returned 404 — model closed to new API keys | `forge doctor` health check exposes real provider errors |
| 2 | Timeout and 503 overload | Candidates quarantined (not falsely rejected); retries, longer timeouts, automatic model fallback |
| 3 | Good proposals in the wrong JSON envelope | Tolerant envelope parsing with schema-guided repair |
| 4 | **G09 rejected a task at 65 % mutation score** — only 3 tests | Minimum test counts and a behaviour-level strengthening round |
| 4–5 | Developer and solver attempted to edit protected test files | Protected edits are dropped and recorded in the passport |
| 5 | First task passes 13/13; daily quota exhausted mid-run | Fallback model completed the run; solver re-grading command added |

Run 4 is a direct example of the problem FORGE exists to solve: an automatically generated task whose tests would have let incorrect solutions pass was detected and rejected by executable evidence.

### 13.4 Targets

| Metric | MVP Target |
|---|---|
| Accepted task rate | At least 30% |
| Reference feature-test pass rate on accepted tasks | 100% |
| Regression pass rate on accepted tasks | 100% |
| Eligible mutants per accepted task | At least 10 |
| Mutation detection score | At least 80% |
| Observed inconsistent runs | Zero across five runs |
| Candidate near-duplicate rate | Below 10% |
| Ambiguity and disagreement rate | Measure and reduce |
| Cost per accepted task | Measure against manual generation |

All targets remain hypotheses until verified on a larger sample.

## 14. Hackathon Implementation Scope

### Phase 1 — Mandatory MVP ✅ Complete

Repository ingestion and baseline execution · AST-based repository analysis · intelligent feature generation · public interface contracts · structured task specifications · independent reference and test generation · sandboxed execution · mutation and regression testing · all 13 acceptance gates · Task Quality Passport · task package export (FORGE Task Package v1 + SWE-bench-style JSONL).

### Phase 2 — Technical Differentiation (partially complete)

- ✅ Transformer-based task fingerprinting (with TF-IDF fallback)
- ✅ Graph-aware context selection for generation prompts
- ✅ Independent blind solving by a third model family
- ✅ Behaviour-level test strengthening
- ✅ Interactive dashboard: assembly-line run view, gate matrix, passport certificate, metrics, dark and light modes
- ✅ Offline replay of recorded runs
- ✅ Difficulty calibration pipeline (awaiting data)
- ⏳ Task Genome variations and lightweight MAP-Elites
- ⏳ Property-based testing
- ⏳ Automated disagreement arbitration (MVP quarantines disagreements)

### Phase 3 — Advanced Research and Product Development

Supervised ML difficulty calibration with real outcomes · explainable AI · adaptive task-generation strategies · full evolutionary optimisation · AI Capability Genome · continuous agent benchmarking · enterprise repository integration · multi-language support · Graph Neural Networks · reinforcement learning.

### Phase 1 — Mandatory MVP

- Repository ingestion and baseline execution.
- AST-based repository analysis.
- Intelligent feature generation.
- Public interface contracts.
- Structured Task Genomes.
- Independent reference and test generation.
- Sandboxed execution.
- Mutation and regression testing.
- Mandatory acceptance gates.
- Task Quality Passport.
- Official task package export.

### Phase 2 — Technical Differentiation

- Transformer-based task fingerprinting.
- Graph-aware semantic retrieval.
- Meaningful Task Genome variations.
- Lightweight MAP-Elites optimization.
- Independent blind-solving demonstration.
- Property-based testing.
- Automated disagreement arbitration.
- Interactive analytics dashboard.

### Phase 3 — Advanced Research and Product Development

- Supervised ML difficulty calibration.
- Explainable AI.
- Adaptive task-generation strategies.
- Full evolutionary optimization.
- AI Capability Genome.
- Continuous agent benchmarking.
- Enterprise repository integration.
- Multi-language support.
- Graph Neural Networks.
- Reinforcement Learning.

The mandatory MVP must be completed before optional features are introduced.

---

## 15. Hackathon Demonstration

The demonstration shows the complete repository-to-task lifecycle on the demo repository:

1. Import the repository and show its baseline (25/25 tests) and dependency graph.
2. Generate tasks and watch candidates move along the assembly line as gates pass.
3. Open a rejected candidate and show the gate and plain-language reason.
4. Open the accepted task's Task Quality Passport: 13/13 gates, mutation report, requirement coverage, stub attacks, models and hashes.
5. Download and validate the task package.

A recorded bundle of the first live run (one independently verified task and one rejected task) is kept as a fallback and is always labelled as recorded in the interface. Recorded results are never presented as live execution.

## 16. Commercial Product Strategy

FORGE has the potential to evolve into an enterprise AI evaluation infrastructure platform.

### Target Customers

- Engineering organizations adopting AI coding agents.
- AI laboratories and coding-agent developers.
- Software engineering research institutions.
- AI training-data providers.
- Technical assessment platforms.

### Business Model

| Product | Offering | Revenue Model |
|---|---|---|
| FORGE Open | Open-source local task factory | Free |
| FORGE Team | Private benchmarks and agent scorecards | Subscription |
| FORGE Enterprise | Private deployment and enterprise integration | Annual licence |
| FORGE Data | Authorized verified datasets and RL environments | Per accepted task |

### Go-to-Market Strategy

- Release FORGE-Bench as a public, reproducible benchmark.
- Publish AI agent evaluation results and Quality Passports.
- Recruit three engineering organizations as initial design partners.
- Conduct controlled pilot evaluations on authorized repositories.
- Measure operating costs, customer usefulness and willingness to pay.
- Convert successful pilots into recurring subscriptions.

### Unit Economics

Cost per accepted task:

**C = (L + S) / A + H**

Where:

- C = Cost per accepted task.
- L = Average model inference cost per attempt.
- S = Average sandbox execution cost per attempt.
- A = Task acceptance rate as a fraction.
- H = Average audit cost per accepted task.

The commercial objective is to reduce the cost and effort of producing reliable evaluation tasks while maintaining measurable quality standards.

Pricing, profitability and customer demand require validation through real-world pilots.

---

## 17. Unique Selling Proposition

FORGE is designed around six fundamental capabilities:

**Self-generating:** Discovers realistic features and automatically creates coding challenges.

**Self-validating:** Evaluates tasks using independent tests and executable verification.

**Designed to evolve:** Task Genome variations and quality-diversity search are on the roadmap (Phase 2).

**Designed to adapt:** Calibration from accumulated solver outcomes is implemented and activates once enough real data exists.

**Explainable:** Provides transparent evidence supporting task quality and difficulty assessments.

**Reproducible:** Preserves repository versions, execution configurations and validation history.

The central innovation is not simply the generation of coding challenges, but the generation of verifiable evidence supporting their reliability.

---

## 18. Expected Impact

FORGE aims to:

- Reduce manual benchmark development effort.
- Improve the reliability of AI coding evaluations.
- Generate realistic and diverse feature-development challenges.
- Reduce dependence on static public benchmarks.
- Improve transparency through reproducible validation evidence.
- Enable organizations to evaluate AI coding systems on their own software.
- Support research into adaptive AI benchmarking and automated software engineering.
- Establish a foundation for scalable commercial AI evaluation infrastructure.

---

## 19. Conclusion

FORGE is an intelligent, evidence-driven AI coding task factory that combines Agentic AI, Deep Learning, graph-based repository understanding, evolutionary computing, Machine Learning and deterministic software verification.

Its core contribution is a unified and reusable lifecycle in which coding challenges are discovered, generated, independently tested, adversarially validated and exported with reproducible quality evidence.

The immediate objective is to deliver a functional coding task factory that satisfies Innodata's challenge requirements.

The long-term vision is to establish FORGE as a trusted infrastructure platform for evaluating the software engineering capabilities of next-generation AI systems.

**FORGE — We don't just generate benchmarks. We engineer trust in AI evaluation.**
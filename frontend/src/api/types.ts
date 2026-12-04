export type RepoStatus = 'ingesting' | 'ready' | 'baseline_failed' | 'error';

export type RepoBaseline = {
  tests_total: number;
  tests_passed: number;
  tests_failed: number;
  duration_s: number;
};

export type RepoStats = {
  files: number;
  functions: number;
  classes: number;
};

export type Repo = {
  id: string;
  name: string;
  source: string;
  base_commit: string | null;
  language: string;
  status: RepoStatus;
  baseline: RepoBaseline | null;
  stats: RepoStats | null;
  created_at: string;
  illustrative?: boolean;
};

export type CreateRepoBody = {
  source: string;
  name?: string;
};

export type GraphNodeKind = 'module' | 'class' | 'function';
export type GraphEdgeKind = 'imports' | 'calls' | 'contains';

export type RepoGraphNode = {
  id: string;
  label: string;
  kind: GraphNodeKind;
  file: string;
  centrality: number;
};

export type RepoGraphEdge = {
  source: string;
  target: string;
  kind: GraphEdgeKind;
};

export type RepoGraph = {
  nodes: RepoGraphNode[];
  edges: RepoGraphEdge[];
  illustrative?: boolean;
};

export type RunStatus = 'queued' | 'running' | 'done' | 'error';
export type RunOrigin = 'synthetic' | 'historical' | 'mixed';

export type RunCounts = {
  validated: number;
  independently_verified: number;
  rejected: number;
  quarantined: number;
  in_progress: number;
};

export type Run = {
  id: string;
  repo_id: string;
  status: RunStatus;
  n_candidates: number;
  counts: RunCounts;
  started_at: string;
  finished_at: string | null;
  illustrative?: boolean;
};

export type CreateRunBody = {
  repo_id: string;
  n_candidates: number;
  origin: RunOrigin;
};

export type Stage =
  | 'ingest'
  | 'baseline'
  | 'analyze'
  | 'propose'
  | 'spec'
  | 'implement'
  | 'tests'
  | 'verify'
  | 'mutate'
  | 'stability'
  | 'dedupe'
  | 'passport'
  | 'export'
  | 'solve';

export type EventKind = 'started' | 'progress' | 'passed' | 'failed' | 'info';

export type GateId =
  | 'G01'
  | 'G02'
  | 'G03'
  | 'G04'
  | 'G05'
  | 'G06'
  | 'G07'
  | 'G08'
  | 'G09'
  | 'G10'
  | 'G11'
  | 'G12'
  | 'G13';

export type ForgeEvent = {
  seq: number;
  ts: string;
  run_id: string;
  task_id: string | null;
  stage: Stage;
  kind: EventKind;
  gate: GateId | null;
  message: string;
  data?: Record<string, unknown>;
};

export type RunMetrics = {
  candidates: number;
  accepted: number;
  accepted_rate: number | null;
  mean_mutation_score: number | null;
  total_llm_cost_usd: number;
  cost_per_accepted_usd: number | null;
  mean_task_runtime_s: number | null;
  ambiguity_or_disagreement: number;
  near_duplicates: number;
  illustrative?: boolean;
};

export type TaskStatus =
  | 'pending'
  | 'running'
  | 'validated'
  | 'independently_verified'
  | 'rejected'
  | 'quarantined';

export type GateStatus = 'pending' | 'pass' | 'fail' | 'skip';

export type GateResult = {
  id: GateId;
  status: GateStatus;
  detail: string;
};

export type TaskSummary = {
  id: string;
  run_id: string;
  title: string;
  origin: 'synthetic' | 'historical';
  category: string;
  status: TaskStatus;
  difficulty: number | null;
  mutation_score: number | null;
  gates: GateResult[];
  illustrative?: boolean;
};

export type TaskInterfaceSymbol = {
  kind: 'function' | 'method' | 'class' | 'route';
  module: string;
  name: string;
  signature: string;
  raises?: string[];
  doc?: string;
};

export type TaskRequirement = {
  id: string;
  behavior: string;
  acceptance: string;
};

export type TaskConstraints = {
  allowed_paths?: string[];
  protected_paths?: string[];
  no_new_dependencies?: boolean;
};

export type AmbiguityFlag = {
  id: string;
  question: string;
  resolved: boolean;
  resolution?: string;
};

export type TaskSpec = {
  task_id: string;
  title: string;
  origin: 'synthetic' | 'historical';
  category: string;
  base_commit: string;
  summary: string;
  target_modules?: string[];
  interface: {
    symbols: TaskInterfaceSymbol[];
  };
  requirements: TaskRequirement[];
  constraints: TaskConstraints;
  ambiguity_flags: AmbiguityFlag[];
  required_capabilities?: string[];
  edge_cases?: string[];
};

export type MutantStatus = 'killed' | 'survived' | 'invalid' | 'equivalent_suspected';

export type MutantResult = {
  id: string;
  operator: string;
  location: string;
  status: MutantStatus;
};

export type TaskDetail = TaskSummary & {
  spec: TaskSpec;
  visible_tests: string;
  reference_patch: string | null;
  mutants: MutantResult[];
  reject_reasons: string[];
};

export type VerificationLevel =
  | 'none'
  | 'validated'
  | 'independently_verified'
  | 'limited_independence';

export type BaselineFailureKind = 'assertion' | 'import_or_attribute' | 'infra_error' | null;

export type StubAttack = {
  kind: string;
  rejected: boolean;
};

export type IndependentVerificationStatus =
  | 'not_run'
  | 'passed'
  | 'failed'
  | 'limited_independence';

export type Passport = {
  schema_version: '1.0';
  task_id: string;
  illustrative: boolean;
  status: 'validated' | 'independently_verified' | 'rejected' | 'quarantined';
  verification_level: VerificationLevel;
  origin: 'synthetic' | 'historical';
  repository: {
    name: string;
    base_commit: string | null;
    source?: string;
  };
  specification: {
    version: number;
    requirement_count: number;
    interface_symbols: number;
    unresolved_ambiguity_flags: number;
  };
  gates: GateResult[];
  validation: {
    baseline_feature_tests_failed: boolean | null;
    baseline_failure_kind?: BaselineFailureKind;
    reference_feature_pass: boolean | null;
    reference_regression_pass: boolean | null;
    regression_tests_total?: number | null;
    feature_tests_total: number | null;
    requirement_coverage: Record<string, number>;
    stub_attacks?: StubAttack[];
    repeat_runs: number;
    inconsistent_runs: number | null;
  };
  mutation: {
    eligible: number;
    killed: number;
    survived: number;
    invalid: number;
    equivalent_suspected?: number;
    score: number | null;
    threshold?: number;
    min_eligible?: number;
  };
  independent_verification: {
    status: IndependentVerificationStatus;
    solver_model?: string | null;
    different_model_family?: boolean | null;
    hidden_tests_passed?: number | null;
    hidden_tests_total?: number | null;
  };
  models: {
    creator?: string | null;
    developer?: string | null;
    tester?: string | null;
    solver?: string | null;
  };
  quality: {
    difficulty_method?: 'heuristic';
    difficulty_score?: number | null;
    difficulty_features?: Record<string, number>;
    max_similarity?: number | null;
    nearest_task_id?: string | null;
    capability_tags?: string[];
  };
  history: {
    repair_attempts?: number;
    disagreements?: string[];
    reject_reasons?: string[];
    llm_cost_usd?: number;
    runtime_s?: number;
  };
  integrity: {
    spec_sha256?: string | null;
    reference_sha256?: string | null;
    hidden_tests_sha256?: string | null;
    visible_tests_sha256?: string | null;
  };
  environment: {
    isolation?: 'docker' | 'none';
    python?: string;
    image?: string | null;
  };
  created_at: string;
};

export type ApiErrorPayload = {
  error: {
    code: string;
    message: string;
  };
};

export interface ForgeApi {
  getRepos(): Promise<Repo[]>;
  getRepo(repoId: string): Promise<Repo>;
  createRepo(body: CreateRepoBody): Promise<Repo>;
  getRepoGraph(repoId: string): Promise<RepoGraph>;
  getRuns(repoId?: string): Promise<Run[]>;
  getRun(runId: string): Promise<Run>;
  createRun(body: CreateRunBody): Promise<Run>;
  getRunMetrics(runId: string): Promise<RunMetrics>;
  getTasks(runId: string): Promise<TaskSummary[]>;
  getTask(taskId: string, reveal?: boolean): Promise<TaskDetail>;
  getTaskPassport(taskId: string): Promise<Passport>;
  downloadTaskExport(taskId: string): Promise<Blob>;
}

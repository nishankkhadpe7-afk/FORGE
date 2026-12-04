import graphExample from '@contracts/examples/graph.example.json';
import metricsExample from '@contracts/examples/metrics.example.json';
import passportExample from '@contracts/examples/passport.example.json';
import repoExample from '@contracts/examples/repo.example.json';
import runExample from '@contracts/examples/run.example.json';
import taskDetailExample from '@contracts/examples/task_detail.example.json';
import { ALL_GATES } from './gates';
import type {
  CreateRepoBody,
  CreateRunBody,
  ForgeApi,
  GateResult,
  Passport,
  Repo,
  RepoGraph,
  Run,
  RunMetrics,
  TaskDetail,
  TaskSummary,
} from './types';

const delay = (ms = 120) => new Promise((resolve) => setTimeout(resolve, ms));

const mockRepos: Repo[] = [repoExample as Repo];
const mockRuns: Run[] = [runExample as Run];

function pendingGates(): GateResult[] {
  return ALL_GATES.map((g) => ({
    id: g.id,
    status: 'pending',
    detail: 'Pending execution',
  }));
}

function createInitialTasksForRun(run: Run): TaskSummary[] {
  const detail = taskDetailExample as TaskDetail;
  const tasks: TaskSummary[] = [
    {
      id: 'task_001',
      run_id: run.id,
      title: detail.title,
      origin: detail.origin,
      category: detail.category,
      status: 'running',
      difficulty: detail.difficulty,
      mutation_score: detail.mutation_score,
      gates: pendingGates(),
      illustrative: true,
    },
    {
      id: 'task_002',
      run_id: run.id,
      title: '',
      origin: 'synthetic',
      category: 'candidate',
      status: 'running',
      difficulty: null,
      mutation_score: null,
      gates: pendingGates(),
      illustrative: true,
    },
  ];

  for (let i = 3; i <= Math.min(run.n_candidates, 5); i += 1) {
    tasks.push({
      id: `task_00${i}`,
      run_id: run.id,
      title: '',
      origin: 'synthetic',
      category: 'candidate',
      status: 'pending',
      difficulty: null,
      mutation_score: null,
      gates: pendingGates(),
      illustrative: true,
    });
  }

  return tasks;
}

export const mockApiClient: ForgeApi = {
  getRepos: async () => {
    await delay();
    return [...mockRepos];
  },

  getRepo: async (repoId) => {
    await delay();
    const found = mockRepos.find((r) => r.id === repoId);
    return found ?? (repoExample as Repo);
  },

  createRepo: async (body: CreateRepoBody) => {
    await delay(220);
    const derivedName =
      body.name?.trim() ||
      body.source
        .replace(/[/\\]+$/, '')
        .split(/[/\\]/)
        .pop() ||
      'custom-repo';
    const newRepo: Repo = {
      id: `repo_${String(mockRepos.length + 1).padStart(3, '0')}`,
      name: derivedName,
      source: body.source,
      base_commit: 'd4e5f6a',
      language: 'python',
      status: 'ready',
      baseline: {
        tests_total: 24,
        tests_passed: 24,
        tests_failed: 0,
        duration_s: 1.6,
      },
      stats: {
        files: 7,
        functions: 31,
        classes: 4,
      },
      created_at: new Date().toISOString(),
      illustrative: true,
    };
    mockRepos.push(newRepo);
    return newRepo;
  },

  getRepoGraph: async () => {
    await delay();
    return graphExample as RepoGraph;
  },

  getRuns: async (repoId) => {
    await delay();
    if (!repoId) return [...mockRuns];
    return mockRuns.filter((r) => r.repo_id === repoId);
  },

  getRun: async (runId) => {
    await delay();
    const found = mockRuns.find((r) => r.id === runId);
    return found ?? (runExample as Run);
  },

  createRun: async (body: CreateRunBody) => {
    await delay(200);
    const newRun: Run = {
      id: `run_${String(mockRuns.length + 1).padStart(3, '0')}`,
      repo_id: body.repo_id,
      status: 'running',
      n_candidates: body.n_candidates,
      counts: {
        validated: 0,
        independently_verified: 0,
        rejected: 0,
        quarantined: 0,
        in_progress: body.n_candidates,
      },
      started_at: new Date().toISOString(),
      finished_at: null,
      illustrative: true,
    };
    mockRuns.unshift(newRun);
    return newRun;
  },

  getRunMetrics: async () => {
    await delay();
    return metricsExample as RunMetrics;
  },

  getTasks: async (runId) => {
    await delay();
    const run = mockRuns.find((r) => r.id === runId) ?? (runExample as Run);
    return createInitialTasksForRun(run);
  },

  getTask: async (taskId) => {
    await delay();
    if (taskId === 'task_001') {
      return taskDetailExample as TaskDetail;
    }
    const base = taskDetailExample as TaskDetail;
    return {
      ...base,
      id: taskId,
      status: taskId === 'task_002' ? 'rejected' : 'pending',
      title: '',
      mutation_score: null,
      mutants: [],
      reject_reasons:
        taskId === 'task_002'
          ? ['Feature tests already pass on original repo — feature exists; rejected']
          : [],
      illustrative: true,
    };
  },

  getTaskPassport: async (taskId) => {
    await delay();
    const passport = passportExample as Passport;
    if (taskId === 'task_001') {
      return passport;
    }
    return {
      ...passport,
      task_id: taskId,
      status: taskId === 'task_002' ? 'rejected' : 'quarantined',
      verification_level: 'none',
      illustrative: true,
    };
  },

  downloadTaskExport: async (taskId) => {
    await delay(150);
    const payload = JSON.stringify(
      {
        illustrative: true,
        task_id: taskId,
        note: 'Mock task export bundle (contains spec, visible tests, and passport in live mode).',
        passport: passportExample,
      },
      null,
      2
    );
    return new Blob([payload], { type: 'application/json' });
  },
};

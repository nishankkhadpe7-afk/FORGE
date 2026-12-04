import type {
  ApiErrorPayload,
  CreateRepoBody,
  CreateRunBody,
  ForgeApi,
  Passport,
  Repo,
  RepoGraph,
  Run,
  RunMetrics,
  TaskDetail,
  TaskSummary,
} from './types';

export const API_ORIGIN = (import.meta.env.VITE_API as string | undefined) || 'http://localhost:8000';
export const API_BASE = `${API_ORIGIN.replace(/\/$/, '')}/api`;

export class ForgeApiError extends Error {
  code: string;
  status: number;

  constructor(code: string, message: string, status: number) {
    super(message);
    this.name = 'ForgeApiError';
    this.code = code;
    this.status = status;
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!response.ok) {
    let code = `HTTP_${response.status}`;
    let message = response.statusText || 'Request failed';
    try {
      const payload = (await response.json()) as Partial<ApiErrorPayload>;
      if (payload.error) {
        code = payload.error.code || code;
        message = payload.error.message || message;
      }
    } catch {
      // Ignore parse error on non-JSON error bodies
    }
    throw new ForgeApiError(code, message, response.status);
  }

  return (await response.json()) as T;
}

export const liveApiClient: ForgeApi = {
  getRepos: () => requestJson<Repo[]>('/repos'),
  getRepo: (repoId) => requestJson<Repo>(`/repos/${encodeURIComponent(repoId)}`),
  createRepo: (body: CreateRepoBody) =>
    requestJson<Repo>('/repos', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getRepoGraph: (repoId) => requestJson<RepoGraph>(`/repos/${encodeURIComponent(repoId)}/graph`),
  getRuns: (repoId) => {
    const query = repoId ? `?repo_id=${encodeURIComponent(repoId)}` : '';
    return requestJson<Run[]>(`/runs${query}`);
  },
  getRun: (runId) => requestJson<Run>(`/runs/${encodeURIComponent(runId)}`),
  createRun: (body: CreateRunBody) =>
    requestJson<Run>('/runs', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  getRunMetrics: (runId) => requestJson<RunMetrics>(`/runs/${encodeURIComponent(runId)}/metrics`),
  getTasks: (runId) => requestJson<TaskSummary[]>(`/tasks?run_id=${encodeURIComponent(runId)}`),
  getTask: (taskId, reveal) => {
    const suffix = reveal ? '?reveal=1' : '';
    return requestJson<TaskDetail>(`/tasks/${encodeURIComponent(taskId)}${suffix}`);
  },
  getTaskPassport: (taskId) =>
    requestJson<Passport>(`/tasks/${encodeURIComponent(taskId)}/passport`),
  downloadTaskExport: async (taskId) => {
    const response = await fetch(`${API_BASE}/tasks/${encodeURIComponent(taskId)}/export`);
    if (!response.ok) {
      throw new ForgeApiError(`HTTP_${response.status}`, 'Failed to download export package', response.status);
    }
    return response.blob();
  },
};

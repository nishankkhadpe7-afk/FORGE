import { useQuery } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, CheckCircle2, GitCommit, XCircle } from 'lucide-react';
import { api } from '@/api';
import { GenerateTasksDialog } from '@/components/GenerateTasksDialog';
import { IllustrativeBadge } from '@/components/IllustrativeBadge';
import { RepoDependencyGraph } from '@/components/RepoDependencyGraph';
import { RepoStatusBadge, RunStatusBadge } from '@/components/StatusBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatDuration, shortId } from '@/lib/utils';

export function RepoDetailPage() {
  const { id } = useParams<{ id: string }>();

  const repoQuery = useQuery({
    queryKey: ['repo', id],
    queryFn: () => api.getRepo(id!),
    enabled: Boolean(id),
  });

  const graphQuery = useQuery({
    queryKey: ['repo-graph', id],
    queryFn: () => api.getRepoGraph(id!),
    enabled: Boolean(id),
  });

  const runsQuery = useQuery({
    queryKey: ['runs', id],
    queryFn: () => api.getRuns(id!),
    enabled: Boolean(id),
  });

  const repo = repoQuery.data;

  if (repoQuery.isLoading) {
    return (
      <div className="mx-auto max-w-6xl space-y-4">
        <div className="h-24 animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
        <div className="h-[480px] animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
      </div>
    );
  }

  if (repoQuery.isError || !repo) {
    return (
      <div className="mx-auto max-w-6xl space-y-4">
        <Link to="/repos" className="inline-flex items-center gap-1.5 text-xs text-[rgb(var(--muted))] hover:text-[rgb(var(--text))]">
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to repositories
        </Link>
        <div className="rounded-lg border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 p-4 text-sm text-[rgb(var(--fail))]">
          {(repoQuery.error as Error | undefined)?.message || 'Repository not found'}
        </div>
      </div>
    );
  }

  const baselinePassing =
    repo.baseline !== null &&
    repo.baseline.tests_failed === 0 &&
    repo.baseline.tests_passed === repo.baseline.tests_total;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div>
        <Link
          to="/repos"
          className="inline-flex items-center gap-1.5 text-xs text-[rgb(var(--muted))] hover:text-[rgb(var(--text))]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Repositories
        </Link>

        <div className="mt-2 flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="font-mono text-xl font-semibold text-[rgb(var(--text))]">{repo.name}</h1>
              <span className="rounded bg-[rgb(var(--surface))] border border-[rgb(var(--border))] px-2 py-0.5 font-mono text-xs text-[rgb(var(--muted))]">
                {repo.language}
              </span>
              <RepoStatusBadge status={repo.status} />
              <IllustrativeBadge illustrative={repo.illustrative || graphQuery.data?.illustrative} />
            </div>
            <div className="mt-1.5 flex flex-wrap items-center gap-4 text-xs text-[rgb(var(--muted))]">
              <span className="font-mono">{repo.source}</span>
              <span className="inline-flex items-center gap-1 font-mono">
                <GitCommit className="h-3.5 w-3.5 text-[rgb(var(--dim))]" />
                {repo.base_commit ?? '—'}
              </span>
            </div>
          </div>

          <GenerateTasksDialog
            repoId={repo.id}
            repoName={repo.name}
            disabled={repo.status !== 'ready'}
          />
        </div>
      </div>

      {/* Baseline & Repo Stats */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Baseline Tests</CardTitle>
          </CardHeader>
          <CardContent>
            {repo.baseline ? (
              <div className="flex items-center gap-2 font-mono text-lg font-semibold">
                {baselinePassing ? (
                  <CheckCircle2 className="h-4 w-4 text-[rgb(var(--pass))]" />
                ) : (
                  <XCircle className="h-4 w-4 text-[rgb(var(--fail))]" />
                )}
                <span>
                  {repo.baseline.tests_passed}/{repo.baseline.tests_total}
                </span>
                <span className="text-xs font-normal text-[rgb(var(--muted))]">
                  ({formatDuration(repo.baseline.duration_s)})
                </span>
              </div>
            ) : (
              <span className="font-mono text-lg text-[rgb(var(--dim))]">—</span>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Source Files</CardTitle>
          </CardHeader>
          <CardContent className="font-mono text-lg font-semibold">
            {repo.stats ? repo.stats.files : '—'}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Classes</CardTitle>
          </CardHeader>
          <CardContent className="font-mono text-lg font-semibold">
            {repo.stats ? repo.stats.classes : '—'}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Functions</CardTitle>
          </CardHeader>
          <CardContent className="font-mono text-lg font-semibold">
            {repo.stats ? repo.stats.functions : '—'}
          </CardContent>
        </Card>
      </div>

      {/* Dependency Graph */}
      <section className="space-y-2.5">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-[rgb(var(--text))]">Symbol Dependency Graph</h2>
            <p className="text-xs text-[rgb(var(--muted))]">
              Click any node to inspect file location, kind, centrality, and edge dependencies.
            </p>
          </div>
          {graphQuery.data && (
            <span className="font-mono text-xs text-[rgb(var(--dim))]">
              {graphQuery.data.nodes.length} nodes · {graphQuery.data.edges.length} edges
            </span>
          )}
        </div>

        {graphQuery.isLoading && (
          <div className="h-[480px] animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
        )}
        {graphQuery.isError && (
          <div className="rounded-lg border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 p-4 text-xs text-[rgb(var(--fail))]">
            Failed to load dependency graph: {(graphQuery.error as Error).message}
          </div>
        )}
        {graphQuery.data && <RepoDependencyGraph graph={graphQuery.data} />}
      </section>

      {/* Recent Runs for this repo */}
      <section className="space-y-2.5">
        <h2 className="text-sm font-semibold text-[rgb(var(--text))]">Runs for {repo.name}</h2>
        {runsQuery.data && runsQuery.data.length > 0 ? (
          <div className="overflow-hidden rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[rgb(var(--border))] bg-[rgb(var(--g-850))] text-[rgb(var(--muted))]">
                <tr>
                  <th className="px-4 py-2.5 font-medium">Run ID</th>
                  <th className="px-4 py-2.5 font-medium">Status</th>
                  <th className="px-4 py-2.5 font-medium">Candidates</th>
                  <th className="px-4 py-2.5 font-medium">Validated</th>
                  <th className="px-4 py-2.5 font-medium">Rejected</th>
                  <th className="px-4 py-2.5 font-medium">Started</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[rgb(var(--border))]">
                {runsQuery.data.map((run) => (
                  <tr key={run.id} className="hover:bg-[rgb(var(--elevated))]/60">
                    <td className="px-4 py-2.5 font-mono">
                      <Link to={`/runs/${run.id}`} className="text-[rgb(var(--ember))] hover:underline" title={run.id}>
                        {shortId(run.id)}
                      </Link>
                    </td>
                    <td className="px-4 py-2.5">
                      <RunStatusBadge status={run.status} />
                    </td>
                    <td className="px-4 py-2.5 font-mono">{run.n_candidates}</td>
                    <td className="px-4 py-2.5 font-mono text-[rgb(var(--pass))]">
                      {run.counts.validated + run.counts.independently_verified}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[rgb(var(--fail))]">
                      {run.counts.rejected}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-[rgb(var(--muted))]">
                      {new Date(run.started_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))] px-4 py-6 text-center text-xs text-[rgb(var(--muted))]">
            No runs recorded for this repository yet. Click &ldquo;Generate tasks&rdquo; above to start one.
          </div>
        )}
      </section>
    </div>
  );
}

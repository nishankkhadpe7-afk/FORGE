import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { api } from '@/api';
import { IllustrativeBadge } from '@/components/IllustrativeBadge';
import { RunStatusBadge } from '@/components/StatusBadge';
import { shortId } from '@/lib/utils';
import { Card, CardContent } from '@/components/ui/card';

export function RunsPage() {
  const { data: runs, isLoading, isError, error } = useQuery({
    queryKey: ['runs'],
    queryFn: () => api.getRuns(),
  });

  const hasIllustrative = Boolean(runs?.some((r) => r.illustrative));

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold tracking-tight text-[rgb(var(--text))]">Runs</h1>
            <IllustrativeBadge illustrative={hasIllustrative} />
          </div>
          <p className="mt-1 text-sm text-[rgb(var(--muted))]">
            Task generation and 13-gate verification runs across ingested repositories.
          </p>
        </div>
      </div>

      {isLoading && (
        <div className="h-40 animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
      )}

      {isError && (
        <div className="rounded-lg border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 p-4 text-sm text-[rgb(var(--fail))]">
          Failed to load runs: {(error as Error).message}
        </div>
      )}

      {runs && runs.length === 0 && (
        <Card>
          <CardContent className="py-12 text-center text-sm text-[rgb(var(--muted))]">
            No runs yet. Open a repository and click &ldquo;Generate tasks&rdquo; to start one.
          </CardContent>
        </Card>
      )}

      {runs && runs.length > 0 && (
        <div className="overflow-hidden rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[rgb(var(--border))] bg-[rgb(var(--g-850))] text-[rgb(var(--muted))]">
              <tr>
                <th className="px-4 py-3 font-medium">Run</th>
                <th className="px-4 py-3 font-medium">Repository</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Candidates</th>
                <th className="px-4 py-3 font-medium">Validated</th>
                <th className="px-4 py-3 font-medium">Indep. Verified</th>
                <th className="px-4 py-3 font-medium">Rejected</th>
                <th className="px-4 py-3 font-medium">Quarantined</th>
                <th className="px-4 py-3 font-medium">In Progress</th>
                <th className="px-4 py-3 font-medium text-right">View</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[rgb(var(--border))]">
              {runs.map((run) => (
                <tr key={run.id} className="hover:bg-[rgb(var(--elevated))]/60">
                  <td className="px-4 py-3 font-mono font-medium text-[rgb(var(--text))]">
                    <div className="flex items-center gap-2">
                      <Link to={`/runs/${run.id}`} className="text-[rgb(var(--ember))] hover:underline" title={run.id}>
                        {shortId(run.id)}
                      </Link>
                      <IllustrativeBadge illustrative={run.illustrative} />
                    </div>
                  </td>
                  <td className="px-4 py-3 font-mono text-[rgb(var(--muted))]">
                    <Link to={`/repos/${run.repo_id}`} className="hover:text-[rgb(var(--text))]">
                      {run.repo_id}
                    </Link>
                  </td>
                  <td className="px-4 py-3">
                    <RunStatusBadge status={run.status} />
                  </td>
                  <td className="px-4 py-3 font-mono">{run.n_candidates}</td>
                  <td className="px-4 py-3 font-mono text-[rgb(var(--pass))]">{run.counts.validated}</td>
                  <td className="px-4 py-3 font-mono text-[rgb(var(--pass))]">
                    {run.counts.independently_verified}
                  </td>
                  <td className="px-4 py-3 font-mono text-[rgb(var(--fail))]">{run.counts.rejected}</td>
                  <td className="px-4 py-3 font-mono text-amber-300">{run.counts.quarantined}</td>
                  <td className="px-4 py-3 font-mono text-[rgb(var(--muted))]">{run.counts.in_progress}</td>
                  <td className="px-4 py-3 text-right">
                    <Link
                      to={`/runs/${run.id}`}
                      className="inline-flex items-center gap-1 text-[rgb(var(--ember))] hover:underline"
                    >
                      Gate Board
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

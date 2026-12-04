import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { CheckCircle2, GitCommit, ArrowRight, XCircle } from 'lucide-react';
import { api } from '@/api';
import { AddRepoDialog } from '@/components/AddRepoDialog';
import { IllustrativeBadge } from '@/components/IllustrativeBadge';
import { RepoStatusBadge } from '@/components/StatusBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatDuration } from '@/lib/utils';

export function ReposPage() {
  const { data: repos, isLoading, isError, error } = useQuery({
    queryKey: ['repos'],
    queryFn: () => api.getRepos(),
  });

  const hasIllustrative = Boolean(repos?.some((r) => r.illustrative));

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold tracking-tight text-[rgb(var(--text))]">Repositories</h1>
            <IllustrativeBadge illustrative={hasIllustrative} />
          </div>
          <p className="mt-1 text-sm text-[rgb(var(--muted))]">
            Ingested codebases with verified baseline tests (G04) and symbol dependency graphs.
          </p>
        </div>
        <AddRepoDialog />
      </div>

      {isLoading && (
        <div className="grid gap-4 md:grid-cols-2">
          {[1, 2].map((i) => (
            <div
              key={i}
              className="h-44 animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]"
            />
          ))}
        </div>
      )}

      {isError && (
        <div className="rounded-lg border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 p-4 text-sm text-[rgb(var(--fail))]">
          Failed to load repositories: {(error as Error).message}
        </div>
      )}

      {repos && repos.length === 0 && (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <video
              src="/forge-logo.webm"
              poster="/forge-logo-still.png"
              autoPlay
              muted
              playsInline
              className="h-16 w-auto rounded"
            />
            <p className="mt-3 text-sm font-medium text-[rgb(var(--text))]">No repositories ingested yet</p>
            <p className="mt-1 text-xs text-[rgb(var(--muted))]">
              Add a local repository path or git URL to record its baseline and generate tasks.
            </p>
          </CardContent>
        </Card>
      )}

      {repos && repos.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          {repos.map((repo) => {
            const baselinePassing =
              repo.baseline !== null &&
              repo.baseline.tests_failed === 0 &&
              repo.baseline.tests_passed === repo.baseline.tests_total;

            return (
              <Link
                key={repo.id}
                to={`/repos/${repo.id}`}
                className="group block rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[rgb(var(--ember))]"
              >
                <Card className="h-full transition-colors group-hover:border-[rgb(var(--border-strong))] group-hover:bg-[rgb(var(--surface-2))]">
                  <CardHeader className="flex flex-row items-start justify-between gap-3 pb-3">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <CardTitle className="truncate font-mono text-base text-[rgb(var(--text))]">
                          {repo.name}
                        </CardTitle>
                        <span className="rounded bg-[rgb(var(--bg))] px-1.5 py-0.5 font-mono text-[11px] text-[rgb(var(--muted))]">
                          {repo.language}
                        </span>
                      </div>
                      <p className="mt-1 truncate font-mono text-xs text-[rgb(var(--dim))]">{repo.source}</p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <IllustrativeBadge illustrative={repo.illustrative} />
                      <RepoStatusBadge status={repo.status} />
                    </div>
                  </CardHeader>

                  <CardContent className="space-y-3">
                    <div className="flex flex-wrap items-center gap-4 text-xs">
                      <span className="inline-flex items-center gap-1.5 font-mono text-[rgb(var(--muted))]">
                        <GitCommit className="h-3.5 w-3.5 text-[rgb(var(--dim))]" />
                        {repo.base_commit ?? 'pending'}
                      </span>

                      {repo.baseline ? (
                        <span
                          className={`inline-flex items-center gap-1.5 font-mono ${
                            baselinePassing ? 'text-[rgb(var(--pass))]' : 'text-[rgb(var(--fail))]'
                          }`}
                        >
                          {baselinePassing ? (
                            <CheckCircle2 className="h-3.5 w-3.5" />
                          ) : (
                            <XCircle className="h-3.5 w-3.5" />
                          )}
                          {repo.baseline.tests_passed}/{repo.baseline.tests_total} passing (
                          {formatDuration(repo.baseline.duration_s)})
                        </span>
                      ) : (
                        <span className="font-mono text-[rgb(var(--dim))]">No baseline yet</span>
                      )}
                    </div>

                    <div className="flex items-center justify-between border-t border-[rgb(var(--border))] pt-3 text-xs text-[rgb(var(--muted))]">
                      {repo.stats ? (
                        <div className="flex items-center gap-4 font-mono">
                          <span>{repo.stats.files} files</span>
                          <span>{repo.stats.classes} classes</span>
                          <span>{repo.stats.functions} functions</span>
                        </div>
                      ) : (
                        <span className="font-mono text-[rgb(var(--dim))]">Stats pending</span>
                      )}
                      <span className="inline-flex items-center gap-1 text-[rgb(var(--ember))] opacity-80 transition-opacity group-hover:opacity-100">
                        Inspect
                        <ArrowRight className="h-3.5 w-3.5" />
                      </span>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}

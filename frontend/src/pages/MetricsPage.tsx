import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ALL_GATES, api } from '@/api';
import { IllustrativeBadge } from '@/components/IllustrativeBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { formatDuration, formatPercent, formatUsd, shortId } from '@/lib/utils';

export function MetricsPage() {
  const runsQuery = useQuery({
    queryKey: ['runs'],
    queryFn: () => api.getRuns(),
  });

  const [selectedRunId, setSelectedRunId] = useState<string | undefined>(undefined);
  const activeRunId = selectedRunId ?? runsQuery.data?.[0]?.id;

  const metricsQuery = useQuery({
    queryKey: ['run-metrics', activeRunId],
    queryFn: () => api.getRunMetrics(activeRunId!),
    enabled: Boolean(activeRunId),
  });

  const metrics = metricsQuery.data;

  const tasksQuery = useQuery({
    queryKey: ['tasks', activeRunId],
    queryFn: () => api.getTasks(activeRunId!),
    enabled: Boolean(activeRunId),
  });

  // Rejections by FIRST failing gate — derived only from returned task gate results.
  const failed = (tasksQuery.data ?? []).filter((t) => t.status === 'rejected' || t.status === 'quarantined');
  const chartData = ALL_GATES.map((g) => ({
    label: g.id,
    value: failed.filter((t) => ALL_GATES.find((d) => t.gates.find((x) => x.id === d.id)?.status === 'fail')?.id === g.id).length,
  }));
  const freeTier = metrics != null && metrics.total_llm_cost_usd === 0;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-xl font-semibold tracking-tight text-[rgb(var(--text))]">Run Metrics</h1>
            <IllustrativeBadge illustrative={metrics?.illustrative} />
          </div>
          <p className="mt-1 text-sm text-[rgb(var(--muted))]">
            Yield, mutation quality, cost efficiency, and failure breakdown computed from real run counts.
          </p>
        </div>

        {runsQuery.data && runsQuery.data.length > 0 && (
          <div className="w-56">
            <Select value={activeRunId} onValueChange={setSelectedRunId}>
              <SelectTrigger aria-label="Select run">
                <SelectValue placeholder="Select run" />
              </SelectTrigger>
              <SelectContent>
                {runsQuery.data.map((r) => (
                  <SelectItem key={r.id} value={r.id}>
                    <span className="font-mono text-xs">{shortId(r.id)}</span>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}
      </div>

      {metricsQuery.isLoading && (
        <div className="h-48 animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
      )}

      {!activeRunId && !runsQuery.isLoading && (
        <Card>
          <CardContent className="py-12 text-center text-sm text-[rgb(var(--muted))]">
            No runs available yet. Start a run to inspect metrics.
          </CardContent>
        </Card>
      )}

      {metrics && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Acceptance Rate</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="font-mono text-2xl font-semibold text-[rgb(var(--pass))]">
                  {formatPercent(metrics.accepted_rate)}
                </div>
                <p className="mt-1 font-mono text-xs text-[rgb(var(--dim))]">
                  {metrics.accepted} / {metrics.candidates} candidates
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Mean Mutation Score</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="font-mono text-2xl font-semibold text-[rgb(var(--text))]">
                  {formatPercent(metrics.mean_mutation_score)}
                </div>
                <p className="mt-1 text-xs text-[rgb(var(--dim))]">Gate G09 threshold: 80.0%</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Cost / Accepted Task</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="font-mono text-2xl font-semibold text-[rgb(var(--ember))]">
                  {freeTier ? 'Free tier' : formatUsd(metrics.cost_per_accepted_usd)}
                </div>
                <p className="mt-1 font-mono text-xs text-[rgb(var(--dim))]">
                  {freeTier ? 'No billed LLM usage recorded' : `Total LLM cost: ${formatUsd(metrics.total_llm_cost_usd)}`}
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">Mean Task Runtime</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="font-mono text-2xl font-semibold text-[rgb(var(--text))]">
                  {formatDuration(metrics.mean_task_runtime_s)}
                </div>
                <p className="mt-1 font-mono text-xs text-[rgb(var(--dim))]">
                  Disagreements: {metrics.ambiguity_or_disagreement} · Dupes: {metrics.near_duplicates}
                </p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Rejections by first failing gate</CardTitle>
              <p className="text-xs text-[rgb(var(--muted))]">Where candidates turned to slag. {failed.length === 0 ? 'No rejected or quarantined tasks in this run yet.' : `${failed.length} rejected or quarantined.`}</p>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                  <CartesianGrid stroke="rgb(var(--border))" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="label" stroke="rgb(var(--muted))" fontSize={11} fontFamily="JetBrains Mono, monospace" />
                  <YAxis stroke="rgb(var(--muted))" fontSize={12} allowDecimals={false} />
                  <RechartsTooltip
                    contentStyle={{
                      backgroundColor: 'rgb(var(--surface))',
                      borderColor: 'rgb(var(--border-strong))',
                      color: 'rgb(var(--text))',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="value" fill="rgb(var(--fail))" radius={[4, 4, 0, 0]} barSize={28} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}

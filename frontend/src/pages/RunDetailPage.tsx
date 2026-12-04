import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { ArrowLeft, LayoutGrid, Radio, RotateCcw, Workflow } from 'lucide-react';
import { IS_MOCK, api } from '@/api';
import { useRunEvents } from '@/api/sse';
import { AssemblyLineBoard } from '@/components/AssemblyLineBoard';
import { EventLogPanel } from '@/components/EventLogPanel';
import { GateBoard } from '@/components/GateBoard';
import { IllustrativeBadge } from '@/components/IllustrativeBadge';
import { StageTimeline } from '@/components/StageTimeline';
import { RunStatusBadge } from '@/components/StatusBadge';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { FurnaceGauge } from '@/components/FurnaceGauge';
import { deriveRunStateFromEvents } from '@/lib/runState';
import { cn, shortId } from '@/lib/utils';

type RunViewMode = 'assembly' | 'matrix';

export function RunDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [searchParams, setSearchParams] = useSearchParams();
  const initialMode: RunViewMode =
    searchParams.get('view') === 'matrix' ? 'matrix' : 'assembly';
  const [viewMode, setViewMode] = useState<RunViewMode>(initialMode);

  const setMode = (mode: RunViewMode) => {
    setViewMode(mode);
    setSearchParams(mode === 'matrix' ? { view: 'matrix' } : {}, { replace: true });
  };

  const runQuery = useQuery({
    queryKey: ['run', id],
    queryFn: () => api.getRun(id!),
    enabled: Boolean(id),
    refetchInterval: IS_MOCK ? false : 3000,
  });

  const tasksQuery = useQuery({
    queryKey: ['tasks', id],
    queryFn: () => api.getTasks(id!),
    enabled: Boolean(id),
    refetchInterval: IS_MOCK ? false : 3000,
  });

  const { events, isConnected, isComplete, error: sseError, replay } = useRunEvents(id);

  const { derivedTasks, activeStage, seenStages, counts } = useMemo(
    () =>
      deriveRunStateFromEvents(id ?? '', tasksQuery.data ?? [], events, runQuery.data?.counts, {
        isIllustrative: IS_MOCK,
        forceDerivedCounts: IS_MOCK,
        // Once the backend says the run is terminal, its task statuses are authoritative.
        finalOutcomes:
          !IS_MOCK && (runQuery.data?.status === 'done' || runQuery.data?.status === 'error')
            ? Object.fromEntries((tasksQuery.data ?? []).map((t) => [t.id, { status: t.status }]))
            : undefined,
      }),
    [id, tasksQuery.data, events, runQuery.data?.counts, runQuery.data?.status]
  );

  const run = runQuery.data;

  if (runQuery.isLoading) {
    return (
      <div className="space-y-6">
        <div className="h-24 animate-pulse rounded-forge-lg bg-graphite-800" />
        <div className="grid grid-cols-5 gap-4">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="h-20 animate-pulse rounded-forge-lg bg-graphite-800" />
          ))}
        </div>
        <div className="h-72 animate-pulse rounded-forge-lg bg-graphite-800" />
      </div>
    );
  }

  if (runQuery.isError || !run) {
    return (
      <div className="space-y-4">
        <Link
          to="/runs"
          className="inline-flex items-center gap-1.5 text-xs text-graphite-300 hover:text-graphite-100"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to runs
        </Link>
        <div className="rounded-forge-lg border border-ash-fail-border bg-ash-fail-soft p-4 text-sm text-ash-fail">
          {(runQuery.error as Error | undefined)?.message || 'Run not found'}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs text-graphite-400">
            <Link to="/runs" className="inline-flex items-center gap-1 hover:text-graphite-100">
              <ArrowLeft className="h-3.5 w-3.5" />
              Runs
            </Link>
            <span>/</span>
            <Link to={`/repos/${run.repo_id}`} className="font-mono hover:text-graphite-100" title={run.repo_id}>
              {shortId(run.repo_id)}
            </Link>
          </div>

          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="font-serif text-3xl font-bold tracking-tight text-graphite-100">
              Run <span className="font-mono text-2xl text-ember" title={run.id}>{shortId(run.id)}</span>
            </h1>
            <RunStatusBadge status={run.status} />
            <IllustrativeBadge illustrative={run.illustrative} />
            <Badge variant="muted" className="font-mono text-[11px]">
              <Radio
                className={cn(
                  'h-3 w-3',
                  isConnected ? 'animate-pulse text-ember' : 'text-graphite-400'
                )}
              />
              {isConnected ? 'SSE streaming' : isComplete ? 'Stream complete' : 'Disconnected'}
            </Badge>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {/* Assembly Line vs Matrix Toggle */}
          <div
            role="group"
            aria-label="Run view mode"
            className="inline-flex rounded-forge bg-graphite-950 p-1"
          >
            <button
              type="button"
              onClick={() => setMode('assembly')}
              className={cn(
                'inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-colors duration-forge focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember',
                viewMode === 'assembly'
                  ? 'bg-graphite-750 text-graphite-100 shadow-sm'
                  : 'text-graphite-300 hover:text-graphite-100'
              )}
            >
              <Workflow className="h-3.5 w-3.5 text-ember" />
              Assembly Line
            </button>
            <button
              type="button"
              onClick={() => setMode('matrix')}
              className={cn(
                'inline-flex items-center gap-1.5 rounded px-3 py-1.5 text-xs font-medium transition-colors duration-forge focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember',
                viewMode === 'matrix'
                  ? 'bg-graphite-750 text-graphite-100 shadow-sm'
                  : 'text-graphite-300 hover:text-graphite-100'
              )}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
              Matrix
            </button>
          </div>

          {IS_MOCK && (
            <Button variant="default" size="sm" onClick={replay}>
              <RotateCcw className="h-3.5 w-3.5" />
              Replay stream
            </Button>
          )}
        </div>
      </div>

      {sseError && (
        <div className="rounded-forge-lg border border-quarantine-border bg-quarantine-soft px-4 py-2.5 text-xs text-quarantine-text">
          {sseError}
        </div>
      )}

      <FurnaceGauge counts={counts} total={run.n_candidates} />

      {/* Stage Timeline (shown in Matrix detail mode) */}
      {viewMode === 'matrix' && (
        <StageTimeline activeStage={activeStage} seenStages={seenStages} isComplete={isComplete} />
      )}

      {/* Hero Board: Assembly Line or Matrix */}
      <section className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="font-serif text-2xl font-bold text-graphite-100">
              {viewMode === 'assembly'
                ? 'The forge floor'
                : 'Gate matrix'}
            </h2>
            <p className="text-xs text-graphite-300">
              {viewMode === 'assembly'
                ? 'Each candidate travels the line; the 13 rivets fill as gates pass. Hover a rivet for what it checks, click a lane for the passport.'
                : 'Hover any gate header or cell for its plain-English check and failure detail. Click a task row to inspect its Task Quality Passport.'}
            </p>
          </div>

        </div>

        {viewMode === 'assembly' ? (
          <AssemblyLineBoard tasks={derivedTasks} />
        ) : (
          <GateBoard tasks={derivedTasks} />
        )}
      </section>

      {/* Event Stream */}
      <EventLogPanel events={events} />
    </div>
  );
}

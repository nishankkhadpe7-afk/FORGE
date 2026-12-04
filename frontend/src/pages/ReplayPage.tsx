import { useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileArchive,
  FolderOpen,
  Globe,
  LayoutGrid,
  Pause,
  Play,
  RotateCcw,
  SkipForward,
  Workflow,
} from 'lucide-react';
import type { TaskSummary } from '@/api';
import { AssemblyLineBoard } from '@/components/AssemblyLineBoard';
import { EventLogPanel } from '@/components/EventLogPanel';
import { GateBoard } from '@/components/GateBoard';
import { IllustrativeBadge } from '@/components/IllustrativeBadge';
import { RecordedRunBanner } from '@/components/RecordedRunBanner';
import { StageTimeline } from '@/components/StageTimeline';
import { RunStatusBadge } from '@/components/StatusBadge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { deriveRunStateFromEvents, normalizeGates } from '@/lib/runState';
import { useReplay } from '@/replay/ReplayContext';
import type { ReplaySpeed } from '@/replay/types';
import { FurnaceGauge } from '@/components/FurnaceGauge';
import { cn, shortId } from '@/lib/utils';

const SPEEDS: ReplaySpeed[] = [1, 2, 4];

export function ReplayPage() {
  const navigate = useNavigate();
  const [viewMode, setViewMode] = useState<'assembly' | 'matrix'>('assembly');
  const {
    bundle,
    isLoading,
    error,
    visibleCount,
    isPlaying,
    speed,
    setSpeed,
    play,
    pause,
    restart,
    jumpToEnd,
    loadFiles,
    loadUrl,
    clearBundle,
  } = useReplay();

  const [urlInput, setUrlInput] = useState(
    (import.meta.env.VITE_REPLAY_URL as string | undefined) ?? ''
  );
  const zipInputRef = useRef<HTMLInputElement | null>(null);
  const folderInputRef = useRef<HTMLInputElement | null>(null);

  const visibleEvents = useMemo(() => {
    if (!bundle) return [];
    return bundle.events.slice(0, visibleCount);
  }, [bundle, visibleCount]);

  const baseTasks = useMemo<TaskSummary[]>(() => {
    if (!bundle) return [];
    return Object.values(bundle.tasks).map((t) => ({
      id: t.id,
      run_id: t.run_id || bundle.run.id,
      title: t.title,
      origin: t.origin,
      category: t.category,
      status: 'pending',
      difficulty: t.difficulty,
      mutation_score: t.mutation_score,
      gates: normalizeGates([]),
      ...(t.illustrative ? { illustrative: true } : {}),
    }));
  }, [bundle]);

  const { derivedTasks, activeStage, seenStages, counts } = useMemo(() => {
    if (!bundle) {
      return {
        derivedTasks: [],
        activeStage: null,
        seenStages: new Set<never>(),
        counts: {
          validated: 0,
          independently_verified: 0,
          rejected: 0,
          quarantined: 0,
          in_progress: 0,
        },
      };
    }

    const isAtEnd = visibleCount >= bundle.events.length;
    return deriveRunStateFromEvents(
      bundle.run.id,
      baseTasks,
      visibleEvents,
      isAtEnd ? bundle.run.counts : undefined,
      {
        isIllustrative: Boolean(bundle.run.illustrative),
        forceDerivedCounts: true,
        finalOutcomes: isAtEnd
          ? Object.fromEntries(
              Object.values(bundle.tasks).map((t) => [t.id, { status: t.status, reason: t.reject_reasons?.[0] ?? null }])
            )
          : undefined,
      }
    );
  }, [bundle, baseTasks, visibleEvents, visibleCount]);

  const handleUrlSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!urlInput.trim()) return;
    void loadUrl(urlInput);
  };

  if (!bundle) {
    return (
      <div className="mx-auto max-w-4xl space-y-6">
        <RecordedRunBanner recordedAt={null} />

        <div>
          <h1 className="font-serif text-3xl font-bold tracking-tight text-graphite-100">
            Replay Recorded Run
          </h1>
          <p className="mt-1 text-sm text-graphite-300">
            Load an offline run bundle to step through recorded events, gate transitions, and Task
            Quality Passports without touching live or mock backend APIs.
          </p>
        </div>

        {error && (
          <div className="rounded-forge-lg border border-ash-fail-border bg-ash-fail-soft p-4 text-xs text-ash-fail">
            {error}
          </div>
        )}

        <div className="grid gap-4 md:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileArchive className="h-4 w-4 text-ember" />
                Load Recorded Bundle (.zip)
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-xs text-graphite-300">
              <p>Select a zipped run bundle archive containing recorded JSON and JSONL artifacts.</p>
              <input
                ref={zipInputRef}
                type="file"
                accept=".zip,application/zip"
                className="hidden"
                onChange={(e) => {
                  if (e.target.files?.length) {
                    void loadFiles(e.target.files);
                    e.target.value = '';
                  }
                }}
              />
              <Button
                type="button"
                size="sm"
                disabled={isLoading}
                onClick={() => zipInputRef.current?.click()}
              >
                <FileArchive className="h-3.5 w-3.5" />
                {isLoading ? 'Loading…' : 'Choose .zip bundle'}
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FolderOpen className="h-4 w-4 text-ember" />
                Load Recorded Folder
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-xs text-graphite-300">
              <p>Select an extracted run directory from disk containing the recorded files.</p>
              <input
                ref={folderInputRef}
                type="file"
                multiple
                {...({ webkitdirectory: '' } as React.InputHTMLAttributes<HTMLInputElement>)}
                className="hidden"
                onChange={(e) => {
                  if (e.target.files?.length) {
                    void loadFiles(e.target.files);
                    e.target.value = '';
                  }
                }}
              />
              <Button
                type="button"
                variant="secondary"
                size="sm"
                disabled={isLoading}
                onClick={() => folderInputRef.current?.click()}
              >
                <FolderOpen className="h-3.5 w-3.5" />
                {isLoading ? 'Loading…' : 'Choose folder'}
              </Button>
            </CardContent>
          </Card>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Globe className="h-4 w-4 text-ember" />
              Load from URL (or <span className="font-mono">VITE_REPLAY_URL</span>)
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleUrlSubmit} className="flex flex-wrap gap-2">
              <Input
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://.../recorded_run.zip or /recorded-run/"
                className="min-w-[260px] flex-1 font-mono text-xs"
              />
              <Button type="submit" size="sm" variant="secondary" disabled={isLoading || !urlInput.trim()}>
                {isLoading ? 'Fetching…' : 'Load URL'}
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-xs font-medium text-graphite-300">
              Expected Bundle Layout
            </CardTitle>
          </CardHeader>
          <CardContent>
            <pre className="rounded-forge bg-graphite-900 p-3 font-mono text-xs text-graphite-100">
{`recorded-run/
  run.json           # Run object (contracts/api.md)
  events.jsonl       # Newline-delimited Event records
  tasks/*.json       # TaskDetail JSON per task (e.g. task_001.json)
  passports/*.json   # Passport JSON per task (e.g. task_001.json)`}
            </pre>
          </CardContent>
        </Card>
      </div>
    );
  }

  const isComplete = visibleCount >= bundle.events.length;

  return (
    <div className="space-y-6">
      <RecordedRunBanner
        recordedAt={bundle.recordedAt}
        sourceLabel={bundle.sourceLabel}
        onReset={clearBundle}
      />

      {/* Run Header + Playback Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="font-serif text-3xl font-bold tracking-tight text-graphite-100">
              Replay <span className="font-mono text-2xl text-ember" title={bundle.run.id}>{shortId(bundle.run.id)}</span>
            </h1>
            <RunStatusBadge status={bundle.run.status} />
            <IllustrativeBadge illustrative={bundle.run.illustrative} />
            <span className="font-mono text-xs text-graphite-300">
              repo: {shortId(bundle.run.repo_id)} · candidates: {bundle.run.n_candidates}
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            role="group"
            aria-label="Replay view mode"
            className="inline-flex rounded-forge bg-graphite-950 p-1"
          >
            <button
              type="button"
              onClick={() => setViewMode('assembly')}
              className={cn(
                'inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition-colors duration-forge',
                viewMode === 'assembly'
                  ? 'bg-graphite-750 text-graphite-100'
                  : 'text-graphite-300 hover:text-graphite-100'
              )}
            >
              <Workflow className="h-3.5 w-3.5 text-ember" />
              Assembly Line
            </button>
            <button
              type="button"
              onClick={() => setViewMode('matrix')}
              className={cn(
                'inline-flex items-center gap-1.5 rounded px-2.5 py-1 text-xs font-medium transition-colors duration-forge',
                viewMode === 'matrix'
                  ? 'bg-graphite-750 text-graphite-100'
                  : 'text-graphite-300 hover:text-graphite-100'
              )}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
              Matrix
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2 rounded-forge bg-graphite-800 p-1.5">
            {isPlaying ? (
              <Button type="button" size="sm" variant="secondary" onClick={pause}>
                <Pause className="h-3.5 w-3.5" />
                Pause
              </Button>
            ) : (
              <Button type="button" size="sm" onClick={play} disabled={bundle.events.length === 0}>
                <Play className="h-3.5 w-3.5" />
                {isComplete ? 'Replay' : 'Play'}
              </Button>
            )}

            <Button type="button" size="sm" variant="ghost" onClick={restart} aria-label="Restart replay">
              <RotateCcw className="h-3.5 w-3.5" />
              Restart
            </Button>

            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={jumpToEnd}
              disabled={isComplete}
              aria-label="Jump to end"
            >
              <SkipForward className="h-3.5 w-3.5" />
              End
            </Button>

            <div className="mx-1 h-5 w-px bg-graphite-700" />

            <div className="flex items-center gap-1" role="group" aria-label="Replay speed">
              {SPEEDS.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setSpeed(s)}
                  className={cn(
                    'rounded px-2 py-1 font-mono text-xs font-medium transition-colors',
                    speed === s
                      ? 'bg-ember text-ember-ink'
                      : 'text-graphite-300 hover:bg-graphite-750 hover:text-graphite-100'
                  )}
                >
                  {s}×
                </button>
              ))}
            </div>

            <div className="mx-1 h-5 w-px bg-graphite-700" />

            <span className="px-2 font-mono text-xs text-graphite-300">
              {visibleCount} / {bundle.events.length} events
            </span>
          </div>
        </div>
      </div>

      <FurnaceGauge counts={counts} total={bundle.run.n_candidates} />

      <StageTimeline activeStage={activeStage} seenStages={seenStages} isComplete={isComplete} />

      <section className="space-y-2.5">
        <div>
          <h2 className="text-sm font-semibold text-graphite-100">
            {viewMode === 'assembly'
              ? 'Forge Floor — Recorded Assembly Line'
              : 'Acceptance Gate Matrix (G01–G13)'}
          </h2>
          <p className="text-xs text-graphite-300">
            Replayed strictly from the loaded bundle. Click a task to inspect its recorded spec,
            tests, mutants, and passport.
          </p>
        </div>

        {viewMode === 'assembly' ? (
          <AssemblyLineBoard
            tasks={derivedTasks}
            onSelectTask={(taskId) => navigate(`/replay/tasks/${encodeURIComponent(taskId)}`)}
          />
        ) : (
          <GateBoard
            tasks={derivedTasks}
            onSelectTask={(taskId) => navigate(`/replay/tasks/${encodeURIComponent(taskId)}`)}
          />
        )}
      </section>

      <EventLogPanel events={visibleEvents} />
    </div>
  );
}

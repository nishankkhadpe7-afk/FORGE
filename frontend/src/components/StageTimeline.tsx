import { Check } from 'lucide-react';
import type { Stage } from '@/api';
import { cn } from '@/lib/utils';

const PIPELINE_STAGES: { id: Stage; label: string }[] = [
  { id: 'propose', label: 'Propose' },
  { id: 'spec', label: 'Spec' },
  { id: 'implement', label: 'Implement' },
  { id: 'tests', label: 'Tests' },
  { id: 'verify', label: 'Verify' },
  { id: 'mutate', label: 'Mutate' },
  { id: 'stability', label: 'Stability' },
  { id: 'dedupe', label: 'Dedupe' },
  { id: 'export', label: 'Export' },
];

export function StageTimeline({
  activeStage,
  seenStages,
  isComplete,
}: {
  activeStage: Stage | null;
  seenStages: Set<Stage>;
  isComplete: boolean;
}) {
  return (
    <div className="rounded-forge-lg bg-graphite-800 px-4 py-3 shadow-forge-card">
      <div className="mb-2 flex items-center justify-between text-[11px] uppercase tracking-wider text-graphite-300">
        <span>Pipeline Stages</span>
        <span className="font-mono text-graphite-400">
          {activeStage ? `latest: ${activeStage}` : 'awaiting events'}
        </span>
      </div>
      <div className="flex items-center gap-1.5 overflow-x-auto pb-1">
        {PIPELINE_STAGES.map((stage, idx) => {
          const isActive = !isComplete && activeStage === stage.id;
          const isDone =
            (seenStages.has(stage.id) && !isActive) || (isComplete && seenStages.has(stage.id));

          return (
            <div key={stage.id} className="flex items-center gap-1.5">
              <div
                className={cn(
                  'flex items-center gap-1.5 rounded-forge border px-2.5 py-1 font-mono text-xs transition-colors duration-forge',
                  isActive
                    ? 'border-ember-border bg-ember-soft text-ember shadow-ember-glow'
                    : isDone
                      ? 'border-steel-pass-border bg-steel-pass-soft text-steel-pass'
                      : 'border-graphite-700 bg-graphite-900 text-graphite-400'
                )}
              >
                {isActive && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-ember" />}
                {isDone && <Check className="h-3 w-3" />}
                <span>{stage.label}</span>
              </div>
              {idx < PIPELINE_STAGES.length - 1 && (
                <div
                  className={cn(
                    'h-px w-3 shrink-0',
                    isDone ? 'bg-steel-pass-border' : 'bg-graphite-700'
                  )}
                />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

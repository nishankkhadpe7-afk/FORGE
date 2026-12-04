import { useNavigate } from 'react-router-dom';
import { Check, Minus, X } from 'lucide-react';
import { ALL_GATES, GATE_MAP, type GateResult } from '@/api';
import { TaskStatusBadge } from '@/components/StatusBadge';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import type { DerivedTaskRow } from '@/lib/runState';
import { cn, formatPercent, shortId } from '@/lib/utils';

type GateCellProps = {
  taskId: string;
  gate: GateResult;
  isPulsing: boolean;
  onActivate: () => void;
};

function GateCell({ taskId, gate, isPulsing, onActivate }: GateCellProps) {
  const gateDef = GATE_MAP[gate.id];

  const statusStyles = {
    pass: 'border-steel-pass-border bg-steel-pass-soft text-steel-pass',
    fail: 'border-ash-fail-border bg-ash-fail-soft text-ash-fail',
    skip: 'border-graphite-600 bg-graphite-850 text-graphite-400',
    pending: isPulsing
      ? 'border-ember-border bg-ember-soft text-ember animate-pulse'
      : 'border-graphite-700 bg-graphite-900/70 text-graphite-500',
  }[gate.status];

  const cellContent = (
    <button
      type="button"
      onClick={onActivate}
      aria-label={`${taskId} ${gateDef.plainEnglish} ${gate.status}: ${gate.detail}`}
      className={cn(
        'flex h-8 w-8 items-center justify-center rounded-forge border font-mono text-[11px] transition-all duration-forge focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember',
        statusStyles
      )}
    >
      {gate.status === 'pass' && <Check className="h-3.5 w-3.5 stroke-[2.5]" />}
      {gate.status === 'fail' && <X className="h-3.5 w-3.5 stroke-[2.5]" />}
      {gate.status === 'skip' && <Minus className="h-3.5 w-3.5" />}
      {gate.status === 'pending' && (
        <span
          className={cn(
            'h-1.5 w-1.5 rounded-full',
            isPulsing ? 'bg-ember' : 'bg-graphite-500'
          )}
        />
      )}
    </button>
  );

  return (
    <Tooltip>
      <TooltipTrigger asChild>{cellContent}</TooltipTrigger>
      <TooltipContent className="space-y-1">
        <div className="font-mono text-[11px] font-semibold text-graphite-100">
          {gateDef.plainEnglish}
        </div>
        <div className="flex items-center justify-between gap-3 text-[11px]">
          <span className="text-graphite-300">{gate.detail}</span>
          <span
            className={cn(
              'font-mono uppercase',
              gate.status === 'pass' && 'text-steel-pass',
              gate.status === 'fail' && 'text-ash-fail',
              gate.status === 'pending' && 'text-graphite-400',
              gate.status === 'skip' && 'text-graphite-400'
            )}
          >
            {gate.status}
          </span>
        </div>
      </TooltipContent>
    </Tooltip>
  );
}

type GateBoardProps = {
  tasks: DerivedTaskRow[];
  onSelectTask?: (taskId: string) => void;
};

export function GateBoard({ tasks, onSelectTask }: GateBoardProps) {
  const navigate = useNavigate();

  const openTask = (taskId: string) => {
    if (onSelectTask) {
      onSelectTask(taskId);
    } else {
      navigate(`/tasks/${taskId}`);
    }
  };

  if (tasks.length === 0) {
    return (
      <div className="rounded-forge-lg bg-graphite-800 px-4 py-10 text-center text-xs text-graphite-300">
        Waiting for candidate tasks…
      </div>
    );
  }

  return (
    <div className="overflow-x-auto rounded-forge-lg bg-graphite-800 shadow-forge-card">
      <table className="w-full border-collapse text-left text-xs">
        <thead className="border-b border-graphite-700 bg-graphite-850 text-graphite-300">
          <tr>
            <th className="sticky left-0 z-10 min-w-[260px] bg-graphite-850 px-4 py-3 font-medium">
              Candidate Task
            </th>
            <th className="px-3 py-3 font-medium">State</th>
            {ALL_GATES.map((gate) => (
              <th key={gate.id} className="px-1.5 py-3 text-center font-mono font-medium">
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span
                      tabIndex={0}
                      className="cursor-help rounded px-1 py-0.5 hover:bg-graphite-750 hover:text-graphite-100 focus:outline-none focus:ring-2 focus:ring-ember"
                    >
                      {gate.id}
                    </span>
                  </TooltipTrigger>
                  <TooltipContent>
                    <div className="font-mono font-semibold text-graphite-100">
                      {gate.id} — {gate.shortLabel}
                    </div>
                    <div className="mt-1 text-graphite-300">{gate.plainEnglish}</div>
                  </TooltipContent>
                </Tooltip>
              </th>
            ))}
            <th className="px-3 py-3 text-right font-mono font-medium">Mut. Score</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-graphite-700/70">
          {tasks.map((task) => {
            const gateMap = new Map(task.gates.map((g) => [g.id, g]));
            const hasTitle = Boolean(task.title && task.title.trim().length > 0);

            return (
              <tr
                key={task.id}
                onClick={() => openTask(task.id)}
                className={cn(
                  'cursor-pointer transition-colors duration-forge hover:bg-graphite-750/70',
                  task.status === 'rejected' && 'bg-ash-surface/50 opacity-85',
                  task.status === 'quarantined' && 'bg-quarantine-hatch'
                )}
              >
                <td className="sticky left-0 z-10 bg-graphite-800 px-4 py-2.5">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-ember" title={task.id}>{shortId(task.id)}</span>
                    <span className="rounded bg-graphite-900 px-1.5 py-0.5 font-mono text-[10px] text-graphite-300">
                      {task.category}
                    </span>
                  </div>
                  {hasTitle ? (
                    <div className="mt-0.5 max-w-[260px] truncate text-xs text-graphite-100">
                      {task.title}
                    </div>
                  ) : (
                    <div className="mt-0.5 font-mono text-[11px] italic text-ash-dim">
                      awaiting spec
                    </div>
                  )}
                </td>

                <td className="px-3 py-2.5">
                  <TaskStatusBadge status={task.status} />
                </td>

                {ALL_GATES.map((gateDef) => {
                  const gate = gateMap.get(gateDef.id) ?? {
                    id: gateDef.id,
                    status: 'pending' as const,
                    detail: 'Pending execution',
                  };
                  const isPulsing =
                    gate.status === 'pending' &&
                    task.status === 'running' &&
                    task.activeGate === gateDef.id;

                  return (
                    <td
                      key={gateDef.id}
                      className="px-1.5 py-2.5 text-center"
                      onClick={(e) => {
                        e.stopPropagation();
                        openTask(task.id);
                      }}
                    >
                      <div className="flex justify-center">
                        <GateCell
                          taskId={task.id}
                          gate={gate}
                          isPulsing={isPulsing}
                          onActivate={() => openTask(task.id)}
                        />
                      </div>
                    </td>
                  );
                })}

                <td className="px-3 py-2.5 text-right font-mono text-xs text-graphite-100">
                  {formatPercent(task.mutation_score)}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

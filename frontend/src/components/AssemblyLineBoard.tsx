import { useNavigate } from 'react-router-dom';
import { ArrowUpRight, Check, Flame, Snowflake, X } from 'lucide-react';
import { ALL_GATES, GATE_MAP, type GateResult } from '@/api';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { ASSEMBLY_STATIONS, type DerivedTaskRow } from '@/lib/runState';
import { cn, formatPercent, shortId } from '@/lib/utils';

type Props = { tasks: DerivedTaskRow[]; onSelectTask?: (taskId: string) => void; taskHref?: (id: string) => string };

type Heat = 'queued' | 'hot' | 'forged' | 'slag' | 'quarantined';

function heatOf(t: DerivedTaskRow): Heat {
  if (t.status === 'validated' || t.status === 'independently_verified') return 'forged';
  if (t.status === 'rejected') return 'slag';
  if (t.status === 'quarantined') return 'quarantined';
  if (t.status === 'pending') return 'queued';
  return 'hot';
}

const heatMeta: Record<Heat, { label: string; chip: string; icon: typeof Flame }> = {
  queued: { label: 'Queued', chip: 'border-forge-border text-graphite-400', icon: Snowflake },
  hot: { label: 'In the fire', chip: 'border-ember-border bg-ember-soft text-ember', icon: Flame },
  forged: { label: 'Forged', chip: 'border-steel-pass-border bg-steel-pass-soft text-steel-pass', icon: Check },
  slag: { label: 'Slag', chip: 'border-ash-fail-border bg-ash-fail-soft text-ash-fail', icon: X },
  quarantined: { label: 'Quarantined', chip: 'border-quarantine-border bg-quarantine-soft text-quarantine-text', icon: X },
};

export function GateRivets({ taskId, gates, activeGate, hot }: { taskId: string; gates: GateResult[]; activeGate?: string | null; hot: boolean }) {
  const byId = new Map(gates.map((g) => [g.id, g]));
  return (
    <div className="flex items-center gap-[5px]" aria-label={`${taskId}: 13 acceptance gates`}>
      {ALL_GATES.map((def) => {
        const g = byId.get(def.id) ?? { id: def.id, status: 'pending' as const, detail: 'Pending' };
        const current = hot && g.status === 'pending' && activeGate === def.id;
        return (
          <Tooltip key={def.id}>
            <TooltipTrigger asChild>
              <span
                tabIndex={0}
                aria-label={`${def.id} ${g.status}: ${def.plainEnglish}`}
                className={cn(
                  'h-[9px] w-[9px] rounded-full transition-all duration-station focus:outline-none focus:ring-2 focus:ring-ember',
                  g.status === 'pass' && 'bg-steel-pass',
                  g.status === 'fail' && 'scale-125 bg-ash-fail',
                  g.status === 'skip' && 'bg-graphite-500',
                  g.status === 'pending' && (current ? 'animate-pulse bg-ember shadow-[0_0_10px_rgb(var(--ember))]' : 'bg-graphite-600')
                )}
              />
            </TooltipTrigger>
            <TooltipContent className="max-w-xs space-y-1">
              <p className="font-mono text-[11px] font-semibold">{def.id} · {GATE_MAP[def.id].shortLabel}</p>
              <p className="text-[11px] text-graphite-300">{def.plainEnglish}</p>
              <p className={cn('font-mono text-[11px]', g.status === 'pass' ? 'text-steel-pass' : g.status === 'fail' ? 'text-ash-fail' : 'text-graphite-400')}>
                {g.status.toUpperCase()} — {g.detail}
              </p>
            </TooltipContent>
          </Tooltip>
        );
      })}
    </div>
  );
}

function Track({ t, heat }: { t: DerivedTaskRow; heat: Heat }) {
  // A rejected task stops where its FIRST failing gate lives, even if later diagnostic checks ran.
  const failIdx = t.failingGate ? ASSEMBLY_STATIONS.findIndex((s) => s.gates.includes(t.failingGate!.id)) : -1;
  const furthestPassed = ASSEMBLY_STATIONS.reduce(
    (acc, s, i) => (s.gates.some((g) => t.gates.find((x) => x.id === g)?.status === 'pass') ? i : acc),
    -1
  );
  const stoppedIdx = Math.min(furthestPassed + 1, ASSEMBLY_STATIONS.length - 1);
  const idx =
    heat === 'slag' || heat === 'quarantined'
      ? failIdx >= 0
        ? failIdx
        : t.rejectReason
          ? stoppedIdx
          : ASSEMBLY_STATIONS.findIndex((s) => s.id === t.station)
      : ASSEMBLY_STATIONS.findIndex((s) => s.id === t.station);
  const last = ASSEMBLY_STATIONS.length - 1;
  const reach = heat === 'forged' ? last : heat === 'queued' ? -1 : idx;
  const pct = reach < 0 ? 0 : (reach / last) * 100;
  return (
    <div className="relative mx-3 h-10">
      <div className="absolute left-0 right-0 top-1/2 h-[3px] -translate-y-1/2 rounded-full bg-graphite-700" />
      <div
        className={cn(
          'absolute left-0 top-1/2 h-[3px] -translate-y-1/2 rounded-full transition-[width] duration-700 ease-out',
          heat === 'forged' && 'bg-steel-pass',
          heat === 'hot' && 'bg-gradient-to-r from-steel-pass via-ember to-ember shadow-[0_0_12px_rgb(var(--ember)/.6)]',
          heat === 'slag' && 'bg-ash-fail/70',
          heat === 'quarantined' && 'bg-quarantine/70'
        )}
        style={{ width: `${pct}%` }}
      />
      {ASSEMBLY_STATIONS.map((s, i) => {
        const done = heat === 'forged' || i < reach;
        const here = i === reach && heat !== 'forged';
        return (
          <span
            key={s.id}
            className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2"
            style={{ left: `${(i / last) * 100}%` }}
          >
            <span
              className={cn(
                'flex items-center justify-center rounded-full border-2 transition-all duration-station',
                here ? 'h-6 w-6' : 'h-3.5 w-3.5',
                done && 'border-steel-pass bg-steel-pass',
                !done && !here && 'border-graphite-600 bg-graphite-850',
                here && heat === 'hot' && 'animate-ember-pulse border-ember bg-ember text-ember-ink',
                here && heat === 'slag' && 'border-ash-fail bg-ash-fail text-white',
                here && heat === 'quarantined' && 'border-quarantine bg-quarantine text-ember-ink'
              )}
            >
              {here && heat === 'hot' && <Flame className="h-3 w-3" />}
              {here && (heat === 'slag' || heat === 'quarantined') && <X className="h-3 w-3" />}
            </span>
          </span>
        );
      })}
    </div>
  );
}

export function AssemblyLineBoard({ tasks, onSelectTask, taskHref }: Props) {
  const navigate = useNavigate();
  const open = (id: string) => (onSelectTask ? onSelectTask(id) : navigate(taskHref ? taskHref(id) : `/tasks/${id}`));

  if (!tasks.length) {
    return (
      <div className="rounded-[18px] border border-dashed border-forge-border p-10 text-center text-sm text-graphite-300">
        The furnace is cold — no candidate tasks yet.
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-[18px] border border-forge-border bg-graphite-800/70">
      {/* station header */}
      <div className="grid grid-cols-[240px_1fr_210px] items-end gap-4 border-b border-forge-border px-5 pb-3 pt-4">
        <span className="font-mono text-[10px] uppercase tracking-[0.18em] text-graphite-400">Candidate</span>
        <div className="relative mx-3 h-8">
          {ASSEMBLY_STATIONS.map((s, i) => (
            <span
              key={s.id}
              className="absolute bottom-0 -translate-x-1/2 text-center"
              style={{ left: `${(i / (ASSEMBLY_STATIONS.length - 1)) * 100}%` }}
            >
              <span className="block text-[11px] font-semibold text-graphite-200">{s.label}</span>
              <span className="block font-mono text-[9px] text-graphite-400">
                {s.gates.length ? (s.gates.length > 1 ? `${s.gates[0]}–${s.gates[s.gates.length - 1].slice(1)}` : s.gates[0]) : 'spec-only'}
              </span>
            </span>
          ))}
        </div>
        <span className="text-right font-mono text-[10px] uppercase tracking-[0.18em] text-graphite-400">13 gates</span>
      </div>

      <ul>
        {tasks.map((t) => {
          const heat = heatOf(t);
          const meta = heatMeta[heat];
          const Icon = meta.icon;
          const passed = t.gates.filter((g) => g.status === 'pass').length;
          return (
            <li key={t.id}>
              <button
                type="button"
                onClick={() => open(t.id)}
                className={cn(
                  'group relative grid w-full grid-cols-[240px_1fr_210px] items-center gap-4 border-b border-forge-border px-5 py-4 text-left transition-all duration-forge last:border-0 hover:bg-graphite-750/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ember',
                  heat === 'hot' && 'bg-gradient-to-r from-ember/[0.07] to-transparent',
                  heat === 'forged' && 'bg-gradient-to-r from-steel-pass/[0.06] to-transparent',
                  heat === 'slag' && 'opacity-80 saturate-50 hover:opacity-100 hover:saturate-100',
                  heat === 'quarantined' && 'bg-quarantine-hatch'
                )}
              >
                {heat === 'hot' && <span className="absolute inset-y-2 left-0 w-[3px] rounded-r bg-ember shadow-[0_0_12px_rgb(var(--ember))]" />}
                {heat === 'forged' && <span className="absolute inset-y-2 left-0 w-[3px] rounded-r bg-steel-pass" />}
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className={cn('font-mono text-xs', heat === 'slag' ? 'text-graphite-400 line-through' : 'text-ember')} title={t.id}>{shortId(t.id)}</span>
                    <span className={cn('inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-medium', meta.chip)}>
                      <Icon className="h-3 w-3" /> {t.status === 'independently_verified' ? 'Independently verified' : meta.label}
                    </span>
                  </div>
                  <p className={cn('mt-1 truncate text-sm', t.title ? 'text-graphite-100' : 'italic text-graphite-400')}>
                    {t.title || 'awaiting spec'}
                  </p>
                  {t.failingGate ? (
                    <p className="mt-1 line-clamp-2 text-[11px] text-ash-fail">
                      <span className="font-mono font-semibold">{t.failingGate.id}</span> — {t.failingGate.detail}
                    </p>
                  ) : t.rejectReason ? (
                    <p className="mt-1 line-clamp-2 text-[11px] text-ash-fail" title={t.rejectReason}>
                      {t.rejectReason.replace(/^(ValueError: )+/, '')}
                    </p>
                  ) : t.category && t.category !== 'candidate' ? (
                    <p className="mt-1 font-mono text-[10px] text-graphite-400">{t.category}</p>
                  ) : null}
                </div>

                <Track t={t} heat={heat} />

                <div className="flex flex-col items-end gap-1.5">
                  <GateRivets taskId={t.id} gates={t.gates} activeGate={t.activeGate} hot={heat === 'hot'} />
                  <div className="flex items-center gap-2 font-mono text-[10px] text-graphite-400">
                    <span>{passed}/13</span>
                    {t.mutation_score != null && (heat === 'forged' || heat === 'slag' || heat === 'quarantined') && <span>· mut {formatPercent(t.mutation_score)}</span>}
                    <ArrowUpRight className="h-3 w-3 opacity-0 transition-opacity group-hover:opacity-100" />
                  </div>
                </div>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

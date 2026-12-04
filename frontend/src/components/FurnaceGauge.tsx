import type { RunCounts } from '@/api';
import { cn } from '@/lib/utils';

/** One bar, five heats. Widths are the real counts; nothing is estimated. */
export function FurnaceGauge({ counts, total }: { counts: RunCounts; total?: number }) {
  const segs = [
    { key: 'forged', label: 'Forged', v: counts.validated, bar: 'bg-steel-pass', text: 'text-steel-pass' },
    { key: 'iv', label: 'Independently verified', v: counts.independently_verified, bar: 'bg-steel-pass/50', text: 'text-steel-pass' },
    { key: 'hot', label: 'In the fire', v: counts.in_progress, bar: 'bg-ember animate-pulse', text: 'text-ember' },
    { key: 'quar', label: 'Quarantined', v: counts.quarantined, bar: 'bg-quarantine', text: 'text-quarantine-text' },
    { key: 'slag', label: 'Slag', v: counts.rejected, bar: 'bg-ash-fail', text: 'text-ash-fail' },
  ];
  const sum = segs.reduce((a, s) => a + s.v, 0);
  const denom = Math.max(total ?? 0, sum);
  return (
    <div className="rounded-[18px] border border-forge-border bg-graphite-800/70 p-5">
      <div className="flex flex-wrap items-end justify-between gap-x-8 gap-y-3">
        {segs.map((s) => (
          <div key={s.key} className="min-w-[90px]">
            <p className={cn('font-serif text-4xl font-bold leading-none', s.v ? s.text : 'text-graphite-500')}>{s.v}</p>
            <p className="mt-1 text-[11px] uppercase tracking-wider text-graphite-400">{s.label}</p>
          </div>
        ))}
        <div className="ml-auto text-right">
          <p className="font-mono text-xs text-graphite-300">{denom} candidates</p>
        </div>
      </div>
      <div className="mt-4 flex h-2.5 w-full overflow-hidden rounded-full bg-graphite-700" role="img" aria-label={segs.map((s) => `${s.label} ${s.v}`).join(', ')}>
        {denom > 0 && segs.map((s) => (s.v ? <span key={s.key} className={cn('h-full transition-all duration-700', s.bar)} style={{ width: `${(s.v / denom) * 100}%` }} /> : null))}
      </div>
    </div>
  );
}

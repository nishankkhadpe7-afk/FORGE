import { ALL_GATES, type Passport } from '@/api';
import { cn, shortId } from '@/lib/utils';

const levelText: Record<string, string> = {
  independently_verified: 'Independently verified',
  validated: 'Forge validated',
  limited_independence: 'Validated · limited independence',
  none: 'Not certified',
};

function Seal({ passport }: { passport: Passport }) {
  const passed = passport.gates.filter((g) => g.status === 'pass').length;
  const ok = passport.status === 'validated' || passport.status === 'independently_verified';
  const word = ok ? levelText[passport.verification_level] ?? 'Forge validated' : passport.status === 'quarantined' ? 'Quarantined' : 'Rejected';
  const hash = (passport.integrity.spec_sha256 ?? 'unhashed').replace(/…$/, '').slice(0, 12);
  const rim = `${word.toUpperCase()} · SPEC ${hash.toUpperCase()} · ${passport.task_id.toUpperCase()} · `;
  const tone = ok ? 'text-ember' : passport.status === 'quarantined' ? 'text-quarantine' : 'text-ash-fail';
  return (
    <div className={cn('relative h-[150px] w-[150px] shrink-0', tone)} aria-label={`Seal: ${word}, ${passed} of 13 gates passed`}>
      <svg viewBox="0 0 200 200" className="seal-spin absolute inset-0 h-full w-full">
        <defs>
          <path id={`rim-${passport.task_id}`} d="M100,100 m-78,0 a78,78 0 1,1 156,0 a78,78 0 1,1 -156,0" />
        </defs>
        <circle cx="100" cy="100" r="96" fill="none" stroke="currentColor" strokeWidth="2" />
        <circle cx="100" cy="100" r="62" fill="none" stroke="currentColor" strokeWidth="1.2" strokeDasharray="2 4" />
        <text fill="currentColor" style={{ fontFamily: 'JetBrains Mono, monospace', fontSize: 11, letterSpacing: 2.2, fontWeight: 600 }}>
          <textPath href={`#rim-${passport.task_id}`} textLength="486">{rim}</textPath>
        </text>
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-serif text-[42px] font-bold leading-none">{passed}</span>
        <span className="font-mono text-[9px] tracking-[0.3em] opacity-80">OF 13 GATES</span>
      </div>
    </div>
  );
}

export function PassportCertificate({ passport, title, actions }: { passport: Passport; title?: string; actions?: React.ReactNode }) {
  const gateMap = new Map(passport.gates.map((g) => [g.id, g]));
  const date = new Date(passport.created_at);
  return (
    <section className="relative overflow-hidden rounded-[22px] border border-ember-border/60 bg-graphite-800 shadow-forge-card">
      <div className="pointer-events-none absolute inset-2 rounded-[16px] border border-forge-border" />
      {passport.illustrative && (
        <span className="pointer-events-none absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 -rotate-[14deg] select-none font-serif text-[110px] font-bold tracking-[0.2em] text-ember/[0.07]">
          SPECIMEN
        </span>
      )}
      <div className="relative grid gap-6 p-8 md:grid-cols-[1fr_auto]">
        <div className="min-w-0">
          <p className="font-mono text-[10px] uppercase tracking-[0.24em] text-graphite-400">
            FORGE · Task Quality Passport · v{passport.schema_version}
          </p>
          <h2 className="mt-3 font-serif text-[2.4rem] font-bold leading-[1.02] text-graphite-100">{title || passport.task_id}</h2>
          <dl className="mt-5 grid grid-cols-2 gap-x-8 gap-y-3 text-sm sm:grid-cols-3">
            {[
              ['Task', shortId(passport.task_id)],
              ['Repository', `${passport.repository.name} @ ${passport.repository.base_commit ?? '—'}`],
              ['Origin', passport.origin],
              ['Isolation', `${passport.environment.isolation ?? '—'} · py ${passport.environment.python ?? '—'}`],
              ['Issued', isNaN(date.getTime()) ? passport.created_at : date.toLocaleString()],
              ['Mutation', passport.mutation.score == null ? '—' : `${passport.mutation.killed}/${passport.mutation.eligible} killed`],
            ].map(([k, v]) => (
              <div key={k} className="min-w-0">
                <dt className="font-mono text-[10px] uppercase tracking-widest text-graphite-400">{k}</dt>
                <dd className="truncate font-mono text-[13px] text-graphite-100">{v}</dd>
              </div>
            ))}
          </dl>
          {actions && <div className="mt-6 flex flex-wrap gap-2">{actions}</div>}
        </div>
        <Seal passport={passport} />
      </div>

      {/* perforated stub: one cell per gate */}
      <div className="relative border-t-2 border-dashed border-forge-border px-8 pb-6 pt-5">
        <span className="absolute -left-3 -top-3 h-6 w-6 rounded-full bg-graphite-900" />
        <span className="absolute -right-3 -top-3 h-6 w-6 rounded-full bg-graphite-900" />
        <div className="grid gap-2" style={{ gridTemplateColumns: 'repeat(13, minmax(0, 1fr))' }}>
          {ALL_GATES.map((def) => {
            const st = gateMap.get(def.id)?.status ?? 'pending';
            return (
              <div
                key={def.id}
                title={`${def.id}: ${def.plainEnglish} — ${st}`}
                className={cn(
                  'flex flex-col items-center rounded-lg border py-2 font-mono text-[10px]',
                  st === 'pass' && 'border-steel-pass-border bg-steel-pass-soft text-steel-pass',
                  st === 'fail' && 'border-ash-fail-border bg-ash-fail-soft text-ash-fail',
                  (st === 'pending' || st === 'skip') && 'border-forge-border text-graphite-400'
                )}
              >
                <span className="font-semibold">{def.id}</span>
                <span className="text-[9px] opacity-80">{st === 'pass' ? '✓' : st === 'fail' ? '✕' : '·'}</span>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

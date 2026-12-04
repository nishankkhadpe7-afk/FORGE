import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { ArrowRight, EyeOff, FileCheck2, FlaskConical, FolderGit2, Hammer, History, ShieldCheck } from 'lucide-react';
import { api, ALL_GATES } from '@/api';
import { RunStatusBadge } from '@/components/StatusBadge';
import { shortId } from '@/lib/utils';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';

const steps = [
  { n: '01', icon: FolderGit2, title: 'Ingest', gates: 'G04', body: 'Pin the base commit, run the existing test suite, map every module, class and call.' },
  { n: '02', icon: Hammer, title: 'Forge', gates: 'G01–G03 · G05', body: 'Propose a missing feature, write a contract-driven spec, a hidden reference, and tests written from the spec alone.' },
  { n: '03', icon: ShieldCheck, title: 'Certify', gates: 'G06–G13', body: 'Fail on the original, pass on the reference, keep regressions green, kill mutants, survive reruns — then issue the passport.' },
];

const principles = [
  { icon: FlaskConical, title: 'Models generate. Execution decides.', body: 'No LLM opinion sits in the acceptance path.' },
  { icon: EyeOff, title: 'The tester never sees the answer.', body: 'Tests are written from the spec only — enforced in code.' },
  { icon: FileCheck2, title: 'Nothing we didn’t measure.', body: 'Every number in a passport comes from a real test run.' },
];

/** Explanatory animation of the 13 gates lighting in order. Shows no data. */
function CertificationSequence() {
  return (
    <div className="relative overflow-hidden rounded-[22px] border border-forge-border bg-graphite-800/80 p-6 shadow-forge-card">
      <div className="pointer-events-none absolute -right-16 -top-16 h-56 w-56 rounded-full bg-ember/20 blur-3xl" />
      <div className="flex items-center justify-between">
        <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-graphite-400">How a task earns its passport</span>
        <span className="font-mono text-[10px] text-graphite-400">13 gates · all must pass</span>
      </div>
      <div className="mt-6 grid grid-cols-13 gap-2" style={{ gridTemplateColumns: 'repeat(13, minmax(0, 1fr))' }}>
        {ALL_GATES.map((g, i) => (
          <Tooltip key={g.id}>
            <TooltipTrigger asChild>
              <div className="flex flex-col items-center gap-2" tabIndex={0} aria-label={`${g.id}: ${g.plainEnglish}`}>
                <span className="rivet h-4 w-4 rounded-full border border-forge-border-strong bg-graphite-700" style={{ animationDelay: `${i * 0.22}s` }} />
                <span className="font-mono text-[9px] text-graphite-400">{g.id.slice(1)}</span>
              </div>
            </TooltipTrigger>
            <TooltipContent side="bottom" className="max-w-xs">{g.plainEnglish}</TooltipContent>
          </Tooltip>
        ))}
      </div>
      <div className="mt-6 flex items-end justify-between gap-4 border-t border-dashed border-forge-border pt-5">
        <div>
          <p className="font-serif text-2xl font-bold leading-tight">Task Quality Passport</p>
          <p className="mt-1 text-xs text-graphite-300">Spec · contract · hidden tests · mutation report · hashes</p>
        </div>
        <div className="stamp flex h-20 w-20 shrink-0 items-center justify-center rounded-full border-2 border-dashed border-ember text-center font-mono text-[8px] font-semibold uppercase leading-tight tracking-widest text-ember">
          Forge
          <br />
          validated
        </div>
      </div>
    </div>
  );
}

export function HomePage() {
  const { data: runs, isLoading } = useQuery({ queryKey: ['runs'], queryFn: () => api.getRuns() });

  return (
    <div className="space-y-16 pb-10">
      <section className="grid items-center gap-10 pt-4 lg:grid-cols-[1.1fr_0.9fr]">
        <div>
          <span className="inline-flex items-center gap-2 rounded-full border border-ember-border bg-ember-soft px-3 py-1 font-mono text-[10px] uppercase tracking-[0.18em] text-ember">
            <span className="h-1.5 w-1.5 rounded-full bg-ember" /> Verified coding task factory
          </span>
          <h1 className="mt-5 !text-[clamp(2.8rem,5.4vw,4.6rem)] !leading-[0.98]">
            Repository in.
            <br />
            <span className="text-ember">Certified tasks</span> out.
          </h1>
          <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-graphite-300">
            FORGE turns a working codebase into realistic feature-development tasks — each one proven solvable, non-trivial and reliably tested, and shipped with a Task Quality Passport as evidence.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link to="/repos" className="group inline-flex items-center gap-2 rounded-full bg-ember px-5 py-3 text-sm font-semibold text-ember-ink shadow-ember-glow transition-all duration-forge hover:bg-ember-hover focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember focus-visible:ring-offset-2 focus-visible:ring-offset-graphite-900">
              Forge tasks from a repository
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </Link>
            <Link to="/replay" className="inline-flex items-center gap-2 rounded-full border border-forge-border-strong px-5 py-3 text-sm font-medium text-graphite-100 transition-colors duration-forge hover:border-ember-border hover:text-ember focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember">
              <History className="h-4 w-4" /> Watch a recorded run
            </Link>
            <Link to="/pipeline" className="px-2 text-sm text-graphite-300 underline-offset-4 hover:text-ember hover:underline">
              How FORGE decides →
            </Link>
          </div>
        </div>
        <CertificationSequence />
      </section>

      <section>
        <div className="grid gap-4 md:grid-cols-3">
          {steps.map(({ n, icon: Icon, title, gates, body }) => (
            <div key={n} className="group relative rounded-[18px] border border-forge-border bg-graphite-800/70 p-6 transition-all duration-forge hover:-translate-y-0.5 hover:border-ember-border hover:shadow-ember-glow">
              <div className="flex items-center justify-between">
                <span className="font-serif text-5xl font-bold leading-none text-graphite-600 transition-colors group-hover:text-ember">{n}</span>
                <Icon className="h-5 w-5 text-graphite-400 group-hover:text-ember" />
              </div>
              <h3 className="mt-4 text-lg font-semibold">{title}</h3>
              <p className="mt-1 font-mono text-[11px] text-ember">{gates}</p>
              <p className="mt-3 text-sm leading-relaxed text-graphite-300">{body}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="grid gap-8 lg:grid-cols-[1fr_1.1fr]">
        <div className="space-y-5">
          <h2 className="font-serif text-3xl font-bold">Why the evidence holds</h2>
          {principles.map(({ icon: Icon, title, body }) => (
            <div key={title} className="flex gap-4">
              <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-ember-soft text-ember">
                <Icon className="h-4 w-4" />
              </span>
              <div>
                <p className="font-medium">{title}</p>
                <p className="text-sm text-graphite-300">{body}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="rounded-[18px] border border-forge-border bg-graphite-800/70 p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-serif text-2xl font-bold">Recent runs</h2>
            <Link to="/runs" className="text-xs text-graphite-300 hover:text-ember">All runs →</Link>
          </div>
          {isLoading ? (
            <div className="space-y-2">{[0, 1].map((i) => <div key={i} className="h-14 animate-pulse rounded-xl bg-graphite-700/60" />)}</div>
          ) : !runs?.length ? (
            <div className="rounded-xl border border-dashed border-forge-border p-6 text-center text-sm text-graphite-300">
              No runs yet. <Link to="/repos" className="text-ember hover:underline">Add a repository</Link> to forge your first tasks.
            </div>
          ) : (
            <ul className="divide-y divide-forge-border">
              {runs.slice(0, 5).map((r) => (
                <li key={r.id}>
                  <Link to={`/runs/${r.id}`} className="flex items-center justify-between gap-3 rounded-lg px-2 py-3 transition-colors hover:bg-graphite-750">
                    <div className="min-w-0">
                      <p className="font-mono text-sm text-ember">{shortId(r.id)}</p>
                      <p className="font-mono text-[11px] text-graphite-400">{shortId(r.repo_id)} · {r.n_candidates} candidates</p>
                    </div>
                    <div className="flex items-center gap-3 font-mono text-[11px] text-graphite-300">
                      <span className="text-steel-pass">{r.counts.validated} forged</span>
                      <span className="text-ash-fail">{r.counts.rejected} slag</span>
                      <RunStatusBadge status={r.status} />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </section>
    </div>
  );
}

import { ArrowDown, Cpu, Lock, ShieldCheck } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { cn } from '@/lib/utils';

type PipelineEngine = {
  name: string;
  phase: 'mvp' | 'phase2';
  role: string;
  gates: string;
};

const PIPELINE_ENGINES: PipelineEngine[] = [
  {
    name: 'DNA',
    phase: 'mvp',
    role: 'Ingests repository, pins base commit, runs baseline tests, and builds the AST/symbol dependency graph.',
    gates: 'G04',
  },
  {
    name: 'GENESIS',
    phase: 'mvp',
    role: 'Proposes candidate features, authors TaskSpec + interface contracts, implements reference code, and generates isolated feature tests from the spec alone.',
    gates: 'G01–G03, G05',
  },
  {
    name: 'EVOLVE',
    phase: 'phase2',
    role: 'Task Genome variations: mutates feature constraints, edge cases and interface shape to create behaviourally different tasks; MAP-Elites archive keeps the best per difficulty × category cell.',
    gates: '—',
  },
  {
    name: 'VERIFY',
    phase: 'mvp',
    role: 'Runs deterministic execution checks: feature tests pass on reference, fail cleanly on base repo, regression passes, stub attacks fail, and 5 reruns stay consistent. MVP: disagreements are quarantined.',
    gates: 'G06–G08, G10–G11',
  },
  {
    name: 'TRUST',
    phase: 'mvp',
    role: 'Scores test strength with AST diff-scoped mutation testing, filters near-duplicates, and issues the Task Quality Passport.',
    gates: 'G09, G12',
  },
  {
    name: 'PACKAGE',
    phase: 'mvp',
    role: 'Exports the public/sealed Task Package archive and SWE-bench adapter with SHA-256 integrity hashes.',
    gates: 'G13',
  },
  {
    name: 'ARENA',
    phase: 'phase2',
    role: 'Evaluates blind solvers from independent model families against sealed hidden tests to award independently_verified status.',
    gates: '—',
  },
];

type GateDoc = {
  id: string;
  what: string;
  why: string;
};

const GATE_DOCS: GateDoc[] = [
  {
    id: 'G01',
    what: 'Spec schema valid',
    why: 'Ensures every candidate conforms to task_spec.schema.json before downstream generation or grading.',
  },
  {
    id: 'G02',
    what: 'Interface contract present',
    why: 'Locks exact module paths, symbol names, signatures, and exceptions so tests and solvers agree.',
  },
  {
    id: 'G03',
    what: 'No unresolved ambiguity flags',
    why: 'Prevents underspecified edge cases from causing false rejections across valid implementations.',
  },
  {
    id: 'G04',
    what: 'Base commit recorded',
    why: 'Pins the exact git commit so reference patches, diffs, and baseline regressions are reproducible.',
  },
  {
    id: 'G05',
    what: 'Reference executes',
    why: 'Confirms the reference patch applies cleanly and imports/runs without syntax or runtime failures.',
  },
  {
    id: 'G06',
    what: 'Feature tests pass on reference',
    why: 'Verifies the reference implementation satisfies every requirement tested by the spec-derived suite.',
  },
  {
    id: 'G07',
    what: 'Feature tests fail on original repo (not by infra error)',
    why: 'Proves the task demands new missing behavior rather than passing trivially or failing due to environment setup.',
  },
  {
    id: 'G08',
    what: 'Existing regression suite passes with reference',
    why: 'Guarantees the new feature integrates cleanly without breaking existing repository tests.',
  },
  {
    id: 'G09',
    what: '≥10 eligible mutants AND mutation score ≥80%',
    why: 'Measures test suite fault-detection power so weak or superficial assertions are rejected.',
  },
  {
    id: 'G10',
    what: 'Stub / hardcoded / NotImplemented solutions fail',
    why: 'Blocks trivial stubs (return None, raise NotImplementedError, return first arg) from passing the suite.',
  },
  {
    id: 'G11',
    what: '5 repeated runs consistent',
    why: 'Detects flaky, timing-sensitive, or order-dependent tests before a task is accepted.',
  },
  {
    id: 'G12',
    what: 'Not near-duplicate',
    why: 'Filters redundant tasks so the verified benchmark maintains genuine feature diversity.',
  },
  {
    id: 'G13',
    what: 'Export matches task interface',
    why: 'Validates the exported public/sealed zip archive matches the FORGE Task Package v1 contract.',
  },
];

const ISOLATION_RULES = [
  {
    title: 'Tester never sees reference implementation',
    detail:
      'Enforced in code via separate prompt builders. The Tester LLM receives only the repository context and TaskSpec / interface contract—never the Developer reference patch.',
  },
  {
    title: 'Solver never sees reference or hidden tests',
    detail:
      'Enforced in code via separate prompt builders and public/sealed package split. The Solver sees only spec.md, spec.json, and up to two visible example tests.',
  },
  {
    title: 'Acceptance is deterministic',
    detail:
      'LLMs generate artifacts; executable checks decide. No LLM "is this good?" judge sits in the accept path. Any implementation/test disagreement in MVP marks the task quarantined.',
  },
];

export function PipelinePage() {
  return (
    <div className="mx-auto max-w-5xl space-y-8">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-[rgb(var(--text))]">
          How FORGE Decides
        </h1>
        <p className="mt-1 text-sm text-[rgb(var(--muted))]">
          Deterministic verification architecture: seven pipeline engines, 13 acceptance gates, and
          enforced information isolation.
        </p>
      </div>

      {/* Vertical Pipeline */}
      <section className="space-y-3">
        <div className="flex items-center gap-2">
          <Cpu className="h-4 w-4 text-[rgb(var(--ember))]" />
          <h2 className="text-sm font-semibold text-[rgb(var(--text))]">Pipeline Engines</h2>
        </div>

        <div className="flex flex-col items-stretch">
          {PIPELINE_ENGINES.map((engine, idx) => (
            <div key={engine.name} className="flex flex-col items-stretch">
              <div
                className={cn(
                  'rounded-lg border px-4 py-3.5',
                  engine.phase === 'phase2'
                    ? 'border-[rgb(var(--border))] bg-[rgb(var(--g-850))] opacity-85'
                    : 'border-[rgb(var(--border))] bg-[rgb(var(--surface))]'
                )}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <span className="font-mono text-xs text-[rgb(var(--dim))]">
                      {String(idx + 1).padStart(2, '0')}
                    </span>
                    <span className="font-mono text-sm font-semibold tracking-wider text-[rgb(var(--text))]">
                      {engine.name}
                    </span>
                    {engine.phase === 'phase2' && (
                      <Badge variant="amber" className="font-mono text-[10px] uppercase">
                        phase 2
                      </Badge>
                    )}
                  </div>
                  <span className="font-mono text-xs text-[rgb(var(--muted))]">
                    Gates: <span className="text-[rgb(var(--ember))]">{engine.gates}</span>
                  </span>
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-[rgb(var(--muted))]">{engine.role}</p>
              </div>

              {idx < PIPELINE_ENGINES.length - 1 && (
                <div className="flex justify-center py-1 text-[rgb(var(--border-strong))]" aria-hidden="true">
                  <ArrowDown className="h-4 w-4" />
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Isolation Rules */}
      <section className="space-y-3">
        <div className="flex items-center gap-2">
          <Lock className="h-4 w-4 text-[rgb(var(--ember))]" />
          <h2 className="text-sm font-semibold text-[rgb(var(--text))]">
            Isolation &amp; Determinism Rules
          </h2>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          {ISOLATION_RULES.map((rule) => (
            <Card key={rule.title}>
              <CardHeader className="pb-2">
                <CardTitle className="text-sm text-[rgb(var(--text))]">{rule.title}</CardTitle>
              </CardHeader>
              <CardContent className="text-xs leading-relaxed text-[rgb(var(--muted))]">
                {rule.detail}
              </CardContent>
            </Card>
          ))}
        </div>
      </section>

      {/* 13 Gates Table */}
      <section className="space-y-3">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[rgb(var(--pass))]" />
          <h2 className="text-sm font-semibold text-[rgb(var(--text))]">
            The 13 Acceptance Gates (FORGE Validated = all pass)
          </h2>
        </div>

        <div className="overflow-hidden rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[rgb(var(--border))] bg-[rgb(var(--g-850))] text-[rgb(var(--muted))]">
              <tr>
                <th className="w-20 px-4 py-3 font-mono font-medium">Gate</th>
                <th className="px-4 py-3 font-medium">What it checks</th>
                <th className="px-4 py-3 font-medium">Why it matters</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[rgb(var(--border))]">
              {GATE_DOCS.map((gate) => (
                <tr key={gate.id} className="align-top hover:bg-[rgb(var(--elevated))]/50">
                  <td className="px-4 py-3 font-mono font-semibold text-[rgb(var(--ember))]">{gate.id}</td>
                  <td className="px-4 py-3 font-medium text-[rgb(var(--text))]">{gate.what}</td>
                  <td className="px-4 py-3 leading-relaxed text-[rgb(var(--muted))]">{gate.why}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

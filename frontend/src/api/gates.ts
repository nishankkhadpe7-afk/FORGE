import type { GateId } from './types';

export type GateDefinition = {
  id: GateId;
  shortLabel: string;
  description: string;
  plainEnglish: string;
  stage: string;
};

export const ALL_GATES: GateDefinition[] = [
  {
    id: 'G01',
    shortLabel: 'Schema',
    description: 'Spec schema valid',
    plainEnglish: 'G01: task specification validates against task_spec.schema.json.',
    stage: 'spec',
  },
  {
    id: 'G02',
    shortLabel: 'Interface',
    description: 'Interface contract present',
    plainEnglish: 'G02: exact symbol names, module paths, and signatures are locked before coding.',
    stage: 'spec',
  },
  {
    id: 'G03',
    shortLabel: 'Ambiguity',
    description: 'No unresolved ambiguity flags',
    plainEnglish: 'G03: all underspecified edge cases are resolved before tests are written.',
    stage: 'spec',
  },
  {
    id: 'G04',
    shortLabel: 'Commit',
    description: 'Base commit recorded',
    plainEnglish: 'G04: pins the exact git commit so every patch and regression run is reproducible.',
    stage: 'spec',
  },
  {
    id: 'G05',
    shortLabel: 'Ref Exec',
    description: 'Reference executes',
    plainEnglish: 'G05: reference patch applies cleanly and imports without syntax or runtime errors.',
    stage: 'implement',
  },
  {
    id: 'G06',
    shortLabel: 'Feat Pass',
    description: 'Feature tests pass on reference',
    plainEnglish: 'G06: every generated feature test passes against the reference implementation.',
    stage: 'verify',
  },
  {
    id: 'G07',
    shortLabel: 'Base Fail',
    description: 'Feature tests fail on original repo (not by infra error)',
    plainEnglish:
      'G07: the new tests must fail on the original code — proves the feature is actually new.',
    stage: 'verify',
  },
  {
    id: 'G08',
    shortLabel: 'Regress',
    description: 'Existing regression suite passes with reference',
    plainEnglish: 'G08: adding the feature breaks zero existing repository tests.',
    stage: 'verify',
  },
  {
    id: 'G09',
    shortLabel: 'Mutation',
    description: '≥10 eligible mutants AND mutation score ≥80%',
    plainEnglish:
      'G09: at least 10 diff mutants are eligible and ≥80% are killed by the feature tests.',
    stage: 'mutate',
  },
  {
    id: 'G10',
    shortLabel: 'Stubs',
    description: 'Stub / hardcoded / NotImplemented solutions fail',
    plainEnglish:
      'G10: trivial stubs (return None, raise NotImplementedError, return input) must fail the tests.',
    stage: 'mutate',
  },
  {
    id: 'G11',
    shortLabel: 'Stability',
    description: '5 repeated runs consistent',
    plainEnglish: 'G11: 5 repeated test executions produce identical pass results with zero flakiness.',
    stage: 'stability',
  },
  {
    id: 'G12',
    shortLabel: 'Dedupe',
    description: 'Not near-duplicate',
    plainEnglish: 'G12: candidate is not a near-duplicate of previously accepted tasks.',
    stage: 'dedupe',
  },
  {
    id: 'G13',
    shortLabel: 'Export',
    description: 'Export matches task interface',
    plainEnglish:
      'G13: exported public/sealed zip archive validates against the FORGE Task Package contract.',
    stage: 'export',
  },
];

export const GATE_MAP: Record<GateId, GateDefinition> = ALL_GATES.reduce(
  (acc, gate) => {
    acc[gate.id] = gate;
    return acc;
  },
  {} as Record<GateId, GateDefinition>
);

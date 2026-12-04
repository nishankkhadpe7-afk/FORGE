import {
  ALL_GATES,
  type ForgeEvent,
  type GateId,
  type GateResult,
  type RunCounts,
  type Stage,
  type TaskSummary,
} from '@/api';

export type AssemblyStationId =
  | 'spec'
  | 'implement'
  | 'tests'
  | 'verify'
  | 'mutate'
  | 'stability'
  | 'package';

export const ASSEMBLY_STATIONS: { id: AssemblyStationId; label: string; gates: GateId[] }[] = [
  { id: 'spec', label: 'Spec', gates: ['G01', 'G02', 'G03', 'G04'] },
  { id: 'implement', label: 'Implement', gates: ['G05'] },
  { id: 'tests', label: 'Tests', gates: [] },
  { id: 'verify', label: 'Verify', gates: ['G06', 'G07', 'G08'] },
  { id: 'mutate', label: 'Mutate', gates: ['G09', 'G10'] },
  { id: 'stability', label: 'Stability', gates: ['G11', 'G12'] },
  { id: 'package', label: 'Package', gates: ['G13'] },
];

export type DerivedTaskRow = TaskSummary & {
  activeGate?: GateId | null;
  station: AssemblyStationId;
  lastMessage?: string;
  failingGate?: { id: GateId; detail: string } | null;
  rejectReason?: string | null;
};

export function normalizeGates(existing: GateResult[]): GateResult[] {
  const byId = new Map(existing.map((g) => [g.id, { ...g }]));
  return ALL_GATES.map(
    (def) =>
      byId.get(def.id) ?? {
        id: def.id,
        status: 'pending',
        detail: 'Pending execution',
      }
  );
}

function stageToStation(stage: Stage): AssemblyStationId {
  switch (stage) {
    case 'ingest':
    case 'baseline':
    case 'analyze':
    case 'propose':
    case 'spec':
      return 'spec';
    case 'implement':
      return 'implement';
    case 'tests':
      return 'tests';
    case 'verify':
      return 'verify';
    case 'mutate':
      return 'mutate';
    case 'stability':
    case 'dedupe':
      return 'stability';
    case 'passport':
    case 'export':
    case 'solve':
      return 'package';
  }
}

export type DerivedRunState = {
  derivedTasks: DerivedTaskRow[];
  activeStage: Stage | null;
  seenStages: Set<Stage>;
  counts: RunCounts;
};

export function deriveRunStateFromEvents(
  runId: string,
  baseTasks: TaskSummary[],
  events: ForgeEvent[],
  runCountsFallback: RunCounts | undefined,
  options: {
    isIllustrative?: boolean;
    forceDerivedCounts?: boolean;
    /** Authoritative task outcomes from the API / bundle, applied only once the run is terminal. */
    finalOutcomes?: Record<string, { status: TaskSummary['status']; reason?: string | null }>;
  } = {}
): DerivedRunState {
  const map = new Map<string, DerivedTaskRow>();

  for (const t of baseTasks) {
    map.set(t.id, {
      ...t,
      gates: normalizeGates(t.gates),
      activeGate: null,
      station: 'spec',
      failingGate: null,
    });
  }

  let latestStage: Stage | null = null;
  const stages = new Set<Stage>();

  for (const ev of events) {
    latestStage = ev.stage;
    stages.add(ev.stage);

    if (!ev.task_id) continue;

    let row = map.get(ev.task_id);
    if (!row) {
      row = {
        id: ev.task_id,
        run_id: runId || ev.run_id,
        title: '',
        origin: 'synthetic',
        category: 'candidate',
        status: 'running',
        difficulty: null,
        mutation_score: null,
        gates: normalizeGates([]),
        activeGate: null,
        station: 'spec',
        failingGate: null,
        ...(options.isIllustrative ? { illustrative: true } : {}),
      };
      map.set(ev.task_id, row);
    }

    row.station = stageToStation(ev.stage);
    row.lastMessage = ev.message;

    if (row.status === 'pending') {
      row.status = 'running';
    }

    if (ev.gate) {
      const target = row.gates.find((g) => g.id === ev.gate);
      if (target) {
        if (ev.kind === 'passed') {
          target.status = 'pass';
          target.detail = ev.message;
        } else if (ev.kind === 'failed') {
          target.status = 'fail';
          target.detail = ev.message;
          if (!row.failingGate) {
            row.failingGate = { id: ev.gate, detail: ev.message };
          }
          if (row.status !== 'quarantined') {
            row.status = 'rejected';
          }
        } else if (ev.kind === 'started' || ev.kind === 'progress') {
          row.activeGate = ev.gate;
        }
      }
    }

    if (ev.stage === 'solve' && ev.kind === 'passed') {
      row.status = 'independently_verified';
    } else if (
      row.status !== 'rejected' &&
      row.status !== 'quarantined' &&
      row.gates.every((g) => g.status === 'pass')
    ) {
      row.status = 'validated';
    }
  }

  if (options.finalOutcomes) {
    for (const [id, outcome] of Object.entries(options.finalOutcomes)) {
      const row = map.get(id);
      if (!row) continue;
      row.status = outcome.status;
      if ((outcome.status === 'rejected' || outcome.status === 'quarantined') && !row.failingGate && outcome.reason) {
        row.rejectReason = outcome.reason;
      }
      row.activeGate = null;
    }
  }

  for (const row of map.values()) {
    if (row.status === 'running' && !row.activeGate) {
      const nextPending = row.gates.find((g) => g.status === 'pending');
      row.activeGate = nextPending ? nextPending.id : null;
    }
  }

  const rows = Array.from(map.values());

  let counts: RunCounts = runCountsFallback ?? {
    validated: 0,
    independently_verified: 0,
    rejected: 0,
    quarantined: 0,
    in_progress: 0,
  };

  if (rows.length > 0 && (options.forceDerivedCounts || events.length > 0)) {
    counts = {
      validated: rows.filter((r) => r.status === 'validated').length,
      independently_verified: rows.filter((r) => r.status === 'independently_verified').length,
      rejected: rows.filter((r) => r.status === 'rejected').length,
      quarantined: rows.filter((r) => r.status === 'quarantined').length,
      in_progress: rows.filter((r) => r.status === 'running' || r.status === 'pending').length,
    };
  }

  return {
    derivedTasks: rows,
    activeStage: latestStage,
    seenStages: stages,
    counts,
  };
}

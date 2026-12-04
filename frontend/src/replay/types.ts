import type { ForgeEvent, Passport, Run, TaskDetail } from '@/api';

export type ReplaySpeed = 1 | 2 | 4;

export type RecordedRunBundle = {
  run: Run;
  events: ForgeEvent[];
  tasks: Record<string, TaskDetail>;
  passports: Record<string, Passport>;
  recordedAt: string | null;
  sourceLabel: string;
};

import { Badge } from './ui/badge';
import type { GateStatus, MutantStatus, RepoStatus, RunStatus, TaskStatus } from '@/api';

export function RepoStatusBadge({ status }: { status: RepoStatus }) {
  switch (status) {
    case 'ready':
      return <Badge variant="pass">ready</Badge>;
    case 'ingesting':
      return <Badge variant="ember">ingesting</Badge>;
    case 'baseline_failed':
      return <Badge variant="fail">baseline_failed</Badge>;
    case 'error':
      return <Badge variant="fail">error</Badge>;
  }
}

export function RunStatusBadge({ status }: { status: RunStatus }) {
  switch (status) {
    case 'running':
      return (
        <Badge variant="ember">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-ember" />
          running
        </Badge>
      );
    case 'done':
      return <Badge variant="steel">done</Badge>;
    case 'queued':
      return <Badge variant="muted">queued</Badge>;
    case 'error':
      return <Badge variant="fail">error</Badge>;
  }
}

export function TaskStatusBadge({ status }: { status: TaskStatus }) {
  switch (status) {
    case 'validated':
      return <Badge variant="steel">forged · validated</Badge>;
    case 'independently_verified':
      return <Badge variant="pass">forged · verified</Badge>;
    case 'running':
      return (
        <Badge variant="ember">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-ember" />
          hot
        </Badge>
      );
    case 'rejected':
      return <Badge variant="fail">slag · rejected</Badge>;
    case 'quarantined':
      return <Badge variant="quarantine">quarantined</Badge>;
    case 'pending':
      return <Badge variant="muted">queued</Badge>;
  }
}

export function GateStatusBadge({ status }: { status: GateStatus }) {
  switch (status) {
    case 'pass':
      return <Badge variant="pass">pass</Badge>;
    case 'fail':
      return <Badge variant="fail">fail</Badge>;
    case 'skip':
      return <Badge variant="muted">skip</Badge>;
    case 'pending':
      return <Badge variant="muted">pending</Badge>;
  }
}

export function MutantStatusBadge({ status }: { status: MutantStatus }) {
  switch (status) {
    case 'killed':
      return <Badge variant="pass">killed</Badge>;
    case 'survived':
      return <Badge variant="fail">survived</Badge>;
    case 'invalid':
      return <Badge variant="muted">invalid</Badge>;
    case 'equivalent_suspected':
      return <Badge variant="amber">equivalent?</Badge>;
  }
}

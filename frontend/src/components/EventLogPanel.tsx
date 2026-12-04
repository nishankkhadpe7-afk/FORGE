import { useMemo, useState } from 'react';
import type { ForgeEvent } from '@/api';
import { Badge } from '@/components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { shortId } from '@/lib/utils';
import { cn } from '@/lib/utils';

export function EventLogPanel({ events }: { events: ForgeEvent[] }) {
  const [taskFilter, setTaskFilter] = useState<string>('all');

  const taskIds = useMemo(() => {
    const ids = new Set<string>();
    for (const ev of events) {
      if (ev.task_id) ids.add(ev.task_id);
    }
    return Array.from(ids).sort();
  }, [events]);

  const filteredEvents = useMemo(() => {
    const list =
      taskFilter === 'all'
        ? events
        : taskFilter === 'run-level'
          ? events.filter((e) => e.task_id === null)
          : events.filter((e) => e.task_id === taskFilter);
    return [...list].reverse();
  }, [events, taskFilter]);

  return (
    <div className="rounded-forge-lg bg-graphite-800 shadow-forge-card">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-graphite-700 px-4 py-3">
        <div className="flex items-center gap-2">
          <h2 className="text-sm font-semibold text-graphite-100">Event Stream</h2>
          <span className="font-mono text-xs text-graphite-400">({filteredEvents.length})</span>
        </div>

        <div className="w-48">
          <Select value={taskFilter} onValueChange={setTaskFilter}>
            <SelectTrigger aria-label="Filter events by task" className="h-8 text-xs">
              <SelectValue placeholder="Filter by task" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All events</SelectItem>
              <SelectItem value="run-level">Run-level only</SelectItem>
              {taskIds.map((id) => (
                <SelectItem key={id} value={id}>
                  <span className="font-mono text-xs">{id}</span>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="max-h-72 overflow-y-auto divide-y divide-graphite-700/60 font-mono text-xs">
        {filteredEvents.length === 0 ? (
          <div className="px-4 py-8 text-center text-graphite-400">
            No events matching filter.
          </div>
        ) : (
          filteredEvents.map((ev) => (
            <div
              key={ev.seq}
              className="flex flex-wrap items-center gap-2.5 px-4 py-2 hover:bg-graphite-750/50"
            >
              <span className="w-8 shrink-0 text-graphite-400">#{ev.seq}</span>
              <span className="shrink-0 text-graphite-400">
                {new Date(ev.ts).toLocaleTimeString()}
              </span>
              <Badge variant="muted" className="shrink-0 font-mono text-[10px] uppercase">
                {ev.stage}
              </Badge>
              {ev.gate && (
                <Badge
                  variant={
                    ev.kind === 'passed' ? 'pass' : ev.kind === 'failed' ? 'fail' : 'default'
                  }
                  className="shrink-0 font-mono text-[10px]"
                >
                  {ev.gate}
                </Badge>
              )}
              {ev.task_id && (
                <span className="shrink-0 rounded bg-graphite-900 px-1.5 py-0.5 text-[11px] text-ember">
                  {shortId(ev.task_id)}
                </span>
              )}
              <span
                className={cn(
                  'min-w-0 flex-1 break-words font-sans text-xs',
                  ev.kind === 'failed'
                    ? 'text-ash-fail'
                    : ev.kind === 'passed'
                      ? 'text-graphite-100'
                      : 'text-graphite-300'
                )}
              >
                {ev.message}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

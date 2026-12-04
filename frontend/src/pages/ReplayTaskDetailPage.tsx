import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { RecordedRunBanner } from '@/components/RecordedRunBanner';
import { TaskDetailContent } from '@/components/TaskDetailContent';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { useReplay } from '@/replay/ReplayContext';

export function ReplayTaskDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { bundle } = useReplay();

  if (!bundle) {
    return (
      <div className="mx-auto max-w-4xl space-y-4">
        <RecordedRunBanner recordedAt={null} />
        <Card>
          <CardContent className="space-y-3 py-10 text-center text-sm text-[rgb(var(--muted))]">
            <p>No recorded run bundle is currently loaded.</p>
            <Link to="/replay" className="inline-flex items-center gap-1.5 text-xs text-[rgb(var(--ember))] hover:underline">
              <ArrowLeft className="h-3.5 w-3.5" />
              Return to Replay loader
            </Link>
          </CardContent>
        </Card>
      </div>
    );
  }

  const task = id ? bundle.tasks[id] : undefined;
  const passport = id ? bundle.passports[id] : undefined;

  if (!task) {
    const taskEvents = bundle.events.filter((e) => e.task_id === id);
    return (
      <div className="mx-auto max-w-6xl space-y-4">
        <RecordedRunBanner recordedAt={bundle.recordedAt} sourceLabel={bundle.sourceLabel} />
        <Link
          to="/replay"
          className="inline-flex items-center gap-1.5 text-xs text-[rgb(var(--muted))] hover:text-[rgb(var(--text))]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to recorded run {bundle.run.id}
        </Link>
        <Card>
          <CardHeader>
            <CardTitle className="font-mono text-sm">
              Task <span className="text-[rgb(var(--ember))]">{id}</span> — no detail file in bundle
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs text-[rgb(var(--muted))]">
            <p>
              The loaded bundle does not contain <span className="font-mono">tasks/{id}.json</span>
              . Only recorded events for this task are shown below.
            </p>
            {taskEvents.length > 0 && (
              <div className="divide-y divide-[rgb(var(--border))] rounded-md border border-[rgb(var(--border))] bg-[rgb(var(--bg))] font-mono">
                {taskEvents.map((ev) => (
                  <div key={ev.seq} className="flex flex-wrap items-center gap-3 px-3 py-2">
                    <span className="text-[rgb(var(--dim))]">#{ev.seq}</span>
                    <span className="text-[rgb(var(--muted))]">{ev.stage}</span>
                    {ev.gate && <span className="text-[rgb(var(--ember))]">{ev.gate}</span>}
                    <span className="text-[rgb(var(--text))]">{ev.message}</span>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    );
  }

  const handleBundleExport = async (): Promise<Blob> => {
    const payload = JSON.stringify({ task, passport: passport ?? null }, null, 2);
    return new Blob([payload], { type: 'application/json' });
  };

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <RecordedRunBanner recordedAt={bundle.recordedAt} sourceLabel={bundle.sourceLabel} />
      <TaskDetailContent
        task={task}
        passport={passport}
        backTo="/replay"
        backLabel={bundle.run.id}
        onDownloadExport={handleBundleExport}
      />
    </div>
  );
}

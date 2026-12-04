import { useQuery } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { api } from '@/api';
import { TaskDetailContent } from '@/components/TaskDetailContent';

export function TaskDetailPage() {
  const { id } = useParams<{ id: string }>();

  const taskQuery = useQuery({
    queryKey: ['task', id],
    queryFn: () => api.getTask(id!),
    enabled: Boolean(id),
  });

  const passportQuery = useQuery({
    queryKey: ['task-passport', id],
    queryFn: () => api.getTaskPassport(id!),
    enabled: Boolean(id),
  });

  const task = taskQuery.data;

  if (taskQuery.isLoading) {
    return (
      <div className="mx-auto max-w-6xl space-y-4">
        <div className="h-24 animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
        <div className="h-96 animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
      </div>
    );
  }

  if (taskQuery.isError || !task) {
    return (
      <div className="mx-auto max-w-6xl space-y-4">
        <Link to="/runs" className="inline-flex items-center gap-1.5 text-xs text-[rgb(var(--muted))] hover:text-[rgb(var(--text))]">
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to runs
        </Link>
        <div className="rounded-lg border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 p-4 text-sm text-[rgb(var(--fail))]">
          {(taskQuery.error as Error | undefined)?.message || 'Task not found'}
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl">
      <TaskDetailContent
        task={task}
        passport={passportQuery.data}
        passportLoading={passportQuery.isLoading}
        passportError={passportQuery.error as Error | null}
        backTo={`/runs/${task.run_id}`}
        backLabel={task.run_id}
      />
    </div>
  );
}

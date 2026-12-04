import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { Play } from 'lucide-react';
import { api, type RunOrigin } from '@/api';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

type GenerateTasksDialogProps = {
  repoId: string;
  repoName: string;
  disabled?: boolean;
};

export function GenerateTasksDialog({ repoId, repoName, disabled }: GenerateTasksDialogProps) {
  const [open, setOpen] = useState(false);
  const [nCandidates, setNCandidates] = useState(5);
  const [origin, setOrigin] = useState<RunOrigin>('synthetic');
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: () =>
      api.createRun({
        repo_id: repoId,
        n_candidates: nCandidates,
        origin,
      }),
    onSuccess: (run) => {
      void queryClient.invalidateQueries({ queryKey: ['runs'] });
      setOpen(false);
      setError(null);
      navigate(`/runs/${run.id}`);
    },
    onError: (err: Error) => {
      setError(err.message || 'Failed to start generation run');
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (nCandidates < 1 || nCandidates > 10) {
      setError('Number of candidates must be between 1 and 10.');
      return;
    }
    setError(null);
    mutation.mutate();
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm" disabled={disabled}>
          <Play className="h-3.5 w-3.5" />
          Generate tasks
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Generate verified tasks</DialogTitle>
          <DialogDescription>
            Launch a candidate generation &amp; 13-gate verification run for{' '}
            <span className="font-mono text-[rgb(var(--text))]">{repoName}</span>.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="n-candidates" className="text-xs font-medium text-[rgb(var(--text))]">
              Candidate count (1–10)
            </label>
            <Input
              id="n-candidates"
              type="number"
              min={1}
              max={10}
              value={nCandidates}
              onChange={(e) => setNCandidates(Number(e.target.value))}
              className="font-mono text-xs"
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-xs font-medium text-[rgb(var(--text))]">Task origin</label>
            <Select value={origin} onValueChange={(v) => setOrigin(v as RunOrigin)}>
              <SelectTrigger aria-label="Task origin">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="synthetic">synthetic (LLM feature proposals)</SelectItem>
                <SelectItem value="historical">historical (git commit mining)</SelectItem>
                <SelectItem value="mixed">mixed</SelectItem>
              </SelectContent>
            </Select>
          </div>
          {error && (
            <div className="rounded border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 px-3 py-2 text-xs text-[rgb(var(--fail))]">
              {error}
            </div>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" size="sm" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" size="sm" disabled={mutation.isPending}>
              {mutation.isPending ? 'Starting run…' : 'Start run'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

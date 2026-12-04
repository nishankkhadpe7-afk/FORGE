import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { FolderPlus } from 'lucide-react';
import { api, type Repo } from '@/api';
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

type AddRepoDialogProps = {
  onCreated?: (repo: Repo) => void;
};

export function AddRepoDialog({ onCreated }: AddRepoDialogProps) {
  const [open, setOpen] = useState(false);
  const [source, setSource] = useState('demo_repos/demo-cart');
  const [name, setName] = useState('');
  const [error, setError] = useState<string | null>(null);
  const queryClient = useQueryClient();

  const mutation = useMutation({
    mutationFn: () =>
      api.createRepo({
        source: source.trim(),
        ...(name.trim() ? { name: name.trim() } : {}),
      }),
    onSuccess: (repo) => {
      void queryClient.invalidateQueries({ queryKey: ['repos'] });
      setOpen(false);
      setName('');
      setError(null);
      onCreated?.(repo);
    },
    onError: (err: Error) => {
      setError(err.message || 'Failed to add repository');
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!source.trim()) {
      setError('Source path or git URL is required.');
      return;
    }
    setError(null);
    mutation.mutate();
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="sm">
          <FolderPlus className="h-4 w-4" />
          Add repository
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add repository</DialogTitle>
          <DialogDescription>
            Ingest a local repository path or git URL, record its base commit (G04), and run its baseline test suite.
          </DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="repo-source" className="text-xs font-medium text-[rgb(var(--text))]">
              Source path or git URL
            </label>
            <Input
              id="repo-source"
              value={source}
              onChange={(e) => setSource(e.target.value)}
              placeholder="demo_repos/demo-cart or https://github.com/..."
              className="font-mono text-xs"
              required
            />
          </div>
          <div className="space-y-1.5">
            <label htmlFor="repo-name" className="text-xs font-medium text-[rgb(var(--text))]">
              Display name <span className="text-[rgb(var(--dim))]">(optional)</span>
            </label>
            <Input
              id="repo-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="demo-cart"
              className="font-mono text-xs"
            />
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
              {mutation.isPending ? 'Ingesting…' : 'Ingest repository'}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  );
}

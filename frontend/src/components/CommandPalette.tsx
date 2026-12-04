import { useEffect, useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  FolderGit2,
  GitBranch,
  History,
  Search,
  Sparkles,
} from 'lucide-react';
import { api } from '@/api';
import { Dialog, DialogContent, DialogClose } from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { cn, shortId } from '@/lib/utils';

type PaletteItem = {
  id: string;
  label: string;
  meta: string;
  to: string;
  group: 'Navigation' | 'Repositories' | 'Runs' | 'Tasks';
  icon: typeof FolderGit2;
};

type CommandPaletteProps = {
  open: boolean;
  onOpenChange: (open: boolean) => void;
};

const STATIC_ROUTES: PaletteItem[] = [
  { id: 'nav-repos', label: 'Repositories', meta: '/repos', to: '/repos', group: 'Navigation', icon: FolderGit2 },
  { id: 'nav-runs', label: 'Runs', meta: '/runs', to: '/runs', group: 'Navigation', icon: Activity },
  { id: 'nav-replay', label: 'Replay Recorded Run', meta: '/replay', to: '/replay', group: 'Navigation', icon: History },
  { id: 'nav-metrics', label: 'Metrics', meta: '/metrics', to: '/metrics', group: 'Navigation', icon: BarChart3 },
  { id: 'nav-pipeline', label: 'How FORGE decides', meta: '/pipeline', to: '/pipeline', group: 'Navigation', icon: GitBranch },
];

export function CommandPalette({ open, onOpenChange }: CommandPaletteProps) {
  const [query, setQuery] = useState('');
  const [selectedIndex, setSelectedIndex] = useState(0);
  const navigate = useNavigate();

  const reposQuery = useQuery({
    queryKey: ['repos'],
    queryFn: () => api.getRepos(),
    enabled: open,
  });

  const runsQuery = useQuery({
    queryKey: ['runs'],
    queryFn: () => api.getRuns(),
    enabled: open,
  });

  const firstRunId = runsQuery.data?.[0]?.id;
  const tasksQuery = useQuery({
    queryKey: ['tasks', firstRunId],
    queryFn: () => api.getTasks(firstRunId!),
    enabled: open && Boolean(firstRunId),
  });

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        onOpenChange(!open);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onOpenChange]);

  const items = useMemo<PaletteItem[]>(() => {
    const all: PaletteItem[] = [...STATIC_ROUTES];

    for (const repo of reposQuery.data ?? []) {
      all.push({
        id: `repo-${repo.id}`,
        label: repo.name,
        meta: `${repo.language} · ${repo.base_commit ?? 'no commit'}`,
        to: `/repos/${repo.id}`,
        group: 'Repositories',
        icon: FolderGit2,
      });
    }

    for (const run of runsQuery.data ?? []) {
      all.push({
        id: `run-${run.id}`,
        label: run.id,
        meta: `${run.status} · ${run.n_candidates} candidates`,
        to: `/runs/${run.id}`,
        group: 'Runs',
        icon: Activity,
      });
    }

    for (const task of tasksQuery.data ?? []) {
      all.push({
        id: `task-${task.id}`,
        label: `${shortId(task.id)}${task.title ? ` — ${task.title}` : ''}`,
        meta: `${task.status} · ${task.run_id}`,
        to: `/tasks/${task.id}`,
        group: 'Tasks',
        icon: Sparkles,
      });
    }

    const q = query.trim().toLowerCase();
    if (!q) return all;
    return all.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.meta.toLowerCase().includes(q) ||
        item.group.toLowerCase().includes(q)
    );
  }, [reposQuery.data, runsQuery.data, tasksQuery.data, query]);

  useEffect(() => {
    setSelectedIndex(0);
  }, [query, open]);

  const selectItem = (item: PaletteItem) => {
    onOpenChange(false);
    setQuery('');
    navigate(item.to);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setSelectedIndex((i) => Math.min(items.length - 1, i + 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setSelectedIndex((i) => Math.max(0, i - 1));
    } else if (e.key === 'Enter' && items[selectedIndex]) {
      e.preventDefault();
      selectItem(items[selectedIndex]);
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent hideClose className="max-w-xl p-0 overflow-hidden bg-graphite-850 border-graphite-600">
        <div className="flex items-center gap-2 border-b border-graphite-700 px-4 py-3">
          <Search className="h-4 w-4 text-ember" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Jump to repository, run, task, or view..."
            aria-label="Command palette search"
            autoFocus
            className="border-0 bg-transparent px-0 text-sm focus-visible:ring-0"
          />
          <DialogClose
            aria-label="Close (Esc)"
            className="shrink-0 rounded-md border border-forge-border bg-graphite-750 px-2 py-1 font-mono text-[10px] text-graphite-300 transition-colors hover:border-ember-border hover:text-graphite-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember"
          >
            ESC
          </DialogClose>
        </div>

        <div className="max-h-80 overflow-y-auto p-2" role="listbox" aria-label="Search results">
          {items.length === 0 ? (
            <div className="px-4 py-8 text-center text-xs text-graphite-400">
              No matching repositories, runs, or tasks.
            </div>
          ) : (
            items.map((item, idx) => {
              const Icon = item.icon;
              const active = idx === selectedIndex;
              return (
                <button
                  key={item.id}
                  type="button"
                  role="option"
                  aria-selected={active}
                  onMouseEnter={() => setSelectedIndex(idx)}
                  onClick={() => selectItem(item)}
                  className={cn(
                    'flex w-full items-center justify-between gap-3 rounded-forge px-3 py-2 text-left text-xs transition-colors duration-forge',
                    active
                      ? 'bg-graphite-750 text-graphite-100'
                      : 'text-graphite-300 hover:bg-graphite-800'
                  )}
                >
                  <div className="flex min-w-0 items-center gap-2.5">
                    <Icon
                      className={cn(
                        'h-3.5 w-3.5 shrink-0',
                        active ? 'text-ember' : 'text-graphite-400'
                      )}
                    />
                    <span className="truncate font-medium">{item.label}</span>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <span className="font-mono text-[11px] text-graphite-400">{item.meta}</span>
                    <span className="rounded bg-graphite-900 px-1.5 py-0.5 font-mono text-[10px] text-graphite-400">
                      {item.group}
                    </span>
                  </div>
                </button>
              );
            })
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

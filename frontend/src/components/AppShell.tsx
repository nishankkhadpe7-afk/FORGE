import { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { Activity, BarChart3, FolderGit2, GitBranch, History, Home, Search } from 'lucide-react';
import { IS_MOCK } from '@/api';
import { CommandPalette } from '@/components/CommandPalette';
import { ThemeToggle } from '@/components/ThemeToggle';
import { BrandIcon, Wordmark } from '@/components/Wordmark';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';
import { cn, shortId } from '@/lib/utils';

const navItems = [
  { to: '/', label: 'Home', icon: Home, end: true },
  { to: '/repos', label: 'Repositories', icon: FolderGit2 },
  { to: '/runs', label: 'Runs', icon: Activity },
  { to: '/replay', label: 'Recorded runs', icon: History },
  { to: '/metrics', label: 'Metrics', icon: BarChart3 },
  { to: '/pipeline', label: 'How FORGE decides', icon: GitBranch },
];

function crumb(pathname: string): string {
  const seg = pathname.split('/').filter(Boolean);
  if (!seg.length) return 'Home';
  const map: Record<string, string> = { repos: 'Repositories', runs: 'Runs', tasks: 'Task', replay: 'Recorded run', metrics: 'Metrics', pipeline: 'How FORGE decides' };
  return [map[seg[0]] ?? seg[0], ...seg.slice(1).map((x) => shortId(decodeURIComponent(x)))].join('  /  ');
}

export function AppShell() {
  const location = useLocation();
  const isReplayRoute = location.pathname.startsWith('/replay');
  const [paletteOpen, setPaletteOpen] = useState(false);


  const mode = isReplayRoute
    ? { label: 'Recorded', cls: 'border-quarantine-border text-quarantine-text', dot: 'bg-quarantine' }
    : IS_MOCK
      ? { label: 'Sample data', cls: 'border-quarantine-border text-quarantine-text', dot: 'bg-quarantine' }
      : { label: 'Live', cls: 'border-steel-pass-border text-steel-pass', dot: 'bg-steel-pass animate-pulse' };

  return (
    <div className="flex h-screen w-full overflow-hidden bg-graphite-900 text-graphite-100">
      <CommandPalette open={paletteOpen} onOpenChange={setPaletteOpen} />

      <aside className="flex w-[68px] shrink-0 flex-col items-center border-r border-forge-border bg-graphite-950/60 py-3">
        <NavLink to="/" aria-label="FORGE home" className="mb-5 block rounded-xl shadow-ember-glow transition-transform duration-forge hover:scale-105 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember focus-visible:ring-offset-2 focus-visible:ring-offset-graphite-900">
          <BrandIcon className="h-10 w-10 rounded-xl" />
        </NavLink>
        <nav className="flex flex-1 flex-col items-center gap-1.5" aria-label="Primary navigation">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <Tooltip key={to}>
              <TooltipTrigger asChild>
                <NavLink
                  to={to}
                  end={end}
                  aria-label={label}
                  className={({ isActive }) =>
                    cn(
                      'relative flex h-10 w-10 items-center justify-center rounded-xl transition-all duration-forge focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember',
                      isActive
                        ? 'bg-ember-soft text-ember before:absolute before:-left-[14px] before:h-5 before:w-[3px] before:rounded-full before:bg-ember'
                        : 'text-graphite-400 hover:bg-graphite-800 hover:text-graphite-100'
                    )
                  }
                >
                  <Icon className="h-[18px] w-[18px]" />
                </NavLink>
              </TooltipTrigger>
              <TooltipContent side="right">{label}</TooltipContent>
            </Tooltip>
          ))}
        </nav>
        <span className="font-mono text-[9px] tracking-widest text-graphite-400">v1</span>
      </aside>

      <div className="relative flex min-w-0 flex-1 flex-col overflow-hidden">
        <header className="z-10 flex h-14 shrink-0 items-center justify-between gap-4 border-b border-forge-border bg-graphite-900/80 px-6 backdrop-blur">
          <div className="flex min-w-0 items-center gap-4">
            <NavLink to="/" aria-label="FORGE home" className="shrink-0 rounded focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember">
              <Wordmark className="h-[18px]" />
            </NavLink>
            <span className="h-4 w-px bg-forge-border" />
            <span className="truncate font-mono text-[11px] uppercase tracking-[0.14em] text-graphite-400">{crumb(location.pathname)}</span>
          </div>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={() => setPaletteOpen(true)}
              className="hidden items-center gap-2 rounded-full border border-forge-border bg-graphite-850 py-1.5 pl-3 pr-1.5 text-xs text-graphite-300 transition-colors duration-forge hover:border-ember-border hover:text-graphite-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember sm:inline-flex"
            >
              <Search className="h-3.5 w-3.5" />
              Jump to…
              <kbd className="rounded-full bg-graphite-700 px-2 py-0.5 font-mono text-[10px] text-graphite-300">Ctrl K</kbd>
            </button>
            <span className={cn('inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-[10px] uppercase tracking-wider', mode.cls)}>
              <span className={cn('h-1.5 w-1.5 rounded-full', mode.dot)} />
              {mode.label}
            </span>
            <ThemeToggle />
          </div>
        </header>

        <main className="forge-floor relative flex-1 overflow-y-auto">
          <div className="relative mx-auto max-w-[1280px] px-6 py-8 lg:px-10">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}

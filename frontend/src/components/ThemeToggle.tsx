import { Flame, Sun } from 'lucide-react';
import { useTheme } from '@/theme/ThemeContext';
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip';

export function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const dark = theme === 'dark';
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button
          type="button"
          role="switch"
          aria-checked={!dark}
          aria-label={dark ? 'Switch to Daylight mode' : 'Switch to Night shift mode'}
          onClick={(e) => {
            const r = e.currentTarget.getBoundingClientRect();
            toggle({ x: r.left + r.width / 2, y: r.top + r.height / 2 });
          }}
          className="group relative flex h-8 w-[60px] items-center rounded-full border border-forge-border bg-graphite-850 p-0.5 transition-colors duration-forge hover:border-ember-border focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ember"
        >
          <span
            className={`absolute top-0.5 flex h-[26px] w-[26px] items-center justify-center rounded-full bg-ember text-ember-ink shadow-ember-glow transition-transform duration-station ease-[cubic-bezier(.7,0,.2,1)] ${dark ? 'translate-x-0' : 'translate-x-[28px]'}`}
          >
            {dark ? <Flame className="h-3.5 w-3.5" /> : <Sun className="h-3.5 w-3.5" />}
          </span>
          <Flame className={`ml-[7px] h-3 w-3 transition-opacity ${dark ? 'opacity-0' : 'text-graphite-400 opacity-100'}`} />
          <Sun className={`ml-auto mr-[7px] h-3 w-3 transition-opacity ${dark ? 'text-graphite-400 opacity-100' : 'opacity-0'}`} />
        </button>
      </TooltipTrigger>
      <TooltipContent side="bottom">{dark ? 'Night shift — switch to Daylight' : 'Daylight — switch to Night shift'}</TooltipContent>
    </Tooltip>
  );
}

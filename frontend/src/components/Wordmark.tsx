import { useTheme } from '@/theme/ThemeContext';
import { cn } from '@/lib/utils';

/** The FORGE serif wordmark. Always an image — never re-typeset. */
export function Wordmark({ className, tone }: { className?: string; tone?: 'auto' | 'ember' | 'ink' | 'paper' }) {
  const { theme } = useTheme();
  const t = !tone || tone === 'auto' ? (theme === 'dark' ? 'ember' : 'ink') : tone;
  return <img src={`/brand/forge-wordmark-${t}.png`} alt="FORGE" className={cn('h-6 w-auto select-none', className)} draggable={false} />;
}

/** Anvil + flame app icon. Dark mode: white flame / ink anvil. Light mode: ink flame / white anvil. */
export function BrandIcon({ className }: { className?: string }) {
  const { theme } = useTheme();
  return <img src={`/brand/forge-icon-${theme}.png`} alt="FORGE" className={cn('h-10 w-10 select-none', className)} draggable={false} />;
}

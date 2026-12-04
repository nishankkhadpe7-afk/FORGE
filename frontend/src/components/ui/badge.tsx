import * as React from 'react';
import { cva, type VariantProps } from 'class-variance-authority';
import { cn } from '@/lib/utils';

const badgeVariants = cva(
  'inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-medium tracking-tight',
  {
    variants: {
      variant: {
        default: 'border-graphite-600 bg-graphite-750 text-graphite-100',
        ember: 'border-ember-border bg-ember-soft text-ember',
        steel: 'border-ember-edge bg-steel-surface text-steel-text',
        pass: 'border-steel-pass-border bg-steel-pass-soft text-steel-pass',
        fail: 'border-ash-fail-border bg-ash-fail-soft text-ash-fail',
        amber: 'border-quarantine-border bg-quarantine-soft text-quarantine-text',
        quarantine: 'border-quarantine-border bg-quarantine-hatch text-quarantine-text',
        muted: 'border-graphite-700 bg-graphite-850 text-graphite-300',
      },
    },
    defaultVariants: {
      variant: 'default',
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

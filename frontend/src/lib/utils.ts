import { type ClassValue, clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined) return '—';
  if (seconds < 60) return `${seconds.toFixed(1)}s`;
  const mins = Math.floor(seconds / 60);
  const rem = Math.round(seconds % 60);
  return `${mins}m ${rem}s`;
}

export function formatPercent(value: number | null | undefined, digits = 1): string {
  if (value === null || value === undefined) return '—';
  return `${(value * 100).toFixed(digits)}%`;
}

export function formatUsd(value: number | null | undefined): string {
  if (value === null || value === undefined) return '—';
  return `$${value.toFixed(3)}`;
}

/** Display-only id: "<32-hex run>-task_001" -> "task_001", 32-hex run id -> first 8 chars. URLs keep full ids. */
export function shortId(id: string | null | undefined): string {
  if (!id) return '';
  const m = id.match(/-(task_\d+)$/);
  if (m) return m[1];
  return /^[0-9a-f]{32}$/i.test(id) ? id.slice(0, 8) : id;
}

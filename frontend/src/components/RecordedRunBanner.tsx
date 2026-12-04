import { History, UploadCloud } from 'lucide-react';
import { Button } from '@/components/ui/button';

type RecordedRunBannerProps = {
  recordedAt: string | null;
  sourceLabel?: string;
  onReset?: () => void;
};

export function RecordedRunBanner({
  recordedAt,
  sourceLabel,
  onReset,
}: RecordedRunBannerProps) {
  const formattedTime = recordedAt ? new Date(recordedAt).toLocaleString() : 'Timestamp not in bundle';

  return (
    <div
      role="status"
      className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-quarantine-border bg-quarantine-soft px-4 py-2.5 text-xs text-graphite-200"
    >
      <div className="flex flex-wrap items-center gap-2.5">
        <History className="h-4 w-4 shrink-0 text-quarantine-text" />
        <span className="font-mono font-semibold tracking-wide text-quarantine-text">
          RECORDED RUN — replayed, not live
        </span>
        <span className="text-graphite-400">·</span>
        <span className="font-mono text-graphite-100">Recorded: {formattedTime}</span>
        {sourceLabel && (
          <>
            <span className="text-graphite-400">·</span>
            <span className="font-mono text-graphite-300 break-all">{sourceLabel}</span>
          </>
        )}
      </div>
      {onReset && (
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={onReset}
          className="h-7 border-amber-500/40 bg-amber-500/10 text-xs text-amber-200 hover:bg-amber-500/20 hover:text-graphite-100"
        >
          <UploadCloud className="h-3.5 w-3.5" />
          Load another bundle
        </Button>
      )}
    </div>
  );
}

import { AlertTriangle } from 'lucide-react';
import { Badge } from './ui/badge';

type IllustrativeBadgeProps = {
  illustrative?: boolean;
  className?: string;
};

export function IllustrativeBadge({ illustrative, className }: IllustrativeBadgeProps) {
  if (!illustrative) return null;
  return (
    <Badge
      variant="amber"
      className={className}
      title="Displayed data comes from illustrative contract examples"
    >
      <AlertTriangle className="h-3 w-3" />
      ILLUSTRATIVE DATA
    </Badge>
  );
}

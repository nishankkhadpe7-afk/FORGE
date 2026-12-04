import type { MutantResult, Passport } from '@/api';
import { MutantStatusBadge } from '@/components/StatusBadge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatPercent } from '@/lib/utils';

type MutationPanelProps = {
  mutants: MutantResult[];
  mutationScore: number | null;
  passportMutation?: Passport['mutation'];
};

export function MutationPanel({
  mutants,
  mutationScore,
  passportMutation,
}: MutationPanelProps) {
  const score = passportMutation?.score ?? mutationScore;
  const eligible = passportMutation?.eligible ?? mutants.filter((m) => m.status !== 'invalid').length;
  const killed = passportMutation?.killed ?? mutants.filter((m) => m.status === 'killed').length;
  const survived = passportMutation?.survived ?? mutants.filter((m) => m.status === 'survived').length;
  const invalid = passportMutation?.invalid ?? mutants.filter((m) => m.status === 'invalid').length;
  const threshold = passportMutation?.threshold ?? 0.8;
  const minEligible = passportMutation?.min_eligible ?? 10;

  const pct = score !== null ? Math.max(0, Math.min(100, score * 100)) : 0;
  const radius = 50;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (pct / 100) * circumference;
  const passesThreshold = score !== null && score >= threshold && eligible >= minEligible;

  return (
    <div className="grid gap-4 lg:grid-cols-3">
      {/* Score Ring */}
      <Card>
        <CardHeader className="pb-2">
          <CardTitle className="text-xs font-medium text-[rgb(var(--muted))]">
            Mutation Score (Gate G09)
          </CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col items-center justify-center py-4">
          <div className="relative flex h-36 w-36 items-center justify-center">
            <svg className="h-36 w-36 -rotate-90" viewBox="0 0 120 120" aria-hidden="true">
              <circle
                cx="60"
                cy="60"
                r={radius}
                fill="none"
                stroke="rgb(var(--border))"
                strokeWidth="10"
              />
              <circle
                cx="60"
                cy="60"
                r={radius}
                fill="none"
                stroke={score === null ? 'rgb(var(--pending))' : passesThreshold ? 'rgb(var(--pass))' : 'rgb(var(--fail))'}
                strokeWidth="10"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={score === null ? circumference : strokeDashoffset}
                className="transition-all duration-500"
              />
            </svg>
            <div className="absolute flex flex-col items-center text-center">
              <span className="font-mono text-xl font-semibold text-[rgb(var(--text))]">
                {formatPercent(score)}
              </span>
              <span className="font-mono text-[11px] text-[rgb(var(--muted))]">
                {killed} / {eligible} killed
              </span>
            </div>
          </div>

          <div className="mt-4 grid w-full grid-cols-3 gap-2 border-t border-[rgb(var(--border))] pt-3 text-center font-mono text-xs">
            <div>
              <div className="text-[10px] text-[rgb(var(--dim))]">KILLED</div>
              <div className="text-[rgb(var(--pass))]">{killed}</div>
            </div>
            <div>
              <div className="text-[10px] text-[rgb(var(--dim))]">SURVIVED</div>
              <div className="text-[rgb(var(--fail))]">{survived}</div>
            </div>
            <div>
              <div className="text-[10px] text-[rgb(var(--dim))]">INVALID</div>
              <div className="text-[rgb(var(--muted))]">{invalid}</div>
            </div>
          </div>

          <p className="mt-3 text-center text-[11px] text-[rgb(var(--dim))]">
            Gate G09 requires ≥{minEligible} eligible mutants &amp; ≥{Math.round(threshold * 100)}% score
          </p>
        </CardContent>
      </Card>

      {/* Mutants Table */}
      <Card className="lg:col-span-2">
        <CardHeader className="flex flex-row items-center justify-between pb-3">
          <CardTitle>Mutant Operators ({mutants.length})</CardTitle>
          <span className="font-mono text-xs text-[rgb(var(--dim))]">AST diff-scoped</span>
        </CardHeader>
        <CardContent className="p-0">
          {mutants.length === 0 ? (
            <div className="px-4 py-10 text-center text-xs text-[rgb(var(--muted))]">
              No mutants recorded for this task.
            </div>
          ) : (
            <div className="overflow-x-auto border-t border-[rgb(var(--border))]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[rgb(var(--border))] bg-[rgb(var(--g-850))] text-[rgb(var(--muted))]">
                  <tr>
                    <th className="px-4 py-2.5 font-medium">ID</th>
                    <th className="px-4 py-2.5 font-medium">Operator</th>
                    <th className="px-4 py-2.5 font-medium">Location</th>
                    <th className="px-4 py-2.5 font-medium text-right">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[rgb(var(--border))]">
                  {mutants.map((mutant) => (
                    <tr key={mutant.id} className="hover:bg-[rgb(var(--elevated))]/50">
                      <td className="px-4 py-2.5 font-mono text-[rgb(var(--text))]">{mutant.id}</td>
                      <td className="px-4 py-2.5 font-mono text-[rgb(var(--ember))]">{mutant.operator}</td>
                      <td className="px-4 py-2.5 font-mono text-[rgb(var(--muted))]">{mutant.location}</td>
                      <td className="px-4 py-2.5 text-right">
                        <MutantStatusBadge status={mutant.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

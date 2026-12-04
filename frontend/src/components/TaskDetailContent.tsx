import { Link } from 'react-router-dom';
import { AlertCircle, ArrowLeft, Lock, ShieldAlert } from 'lucide-react';
import type { Passport, TaskDetail } from '@/api';
import { IllustrativeBadge } from '@/components/IllustrativeBadge';
import { MutationPanel } from '@/components/MutationPanel';
import { PassportViewer } from '@/components/PassportViewer';
import { TaskStatusBadge } from '@/components/StatusBadge';
import { Badge } from '@/components/ui/badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { formatPercent, shortId } from '@/lib/utils';

type TaskDetailContentProps = {
  task: TaskDetail;
  passport?: Passport;
  passportLoading?: boolean;
  passportError?: Error | null;
  backTo: string;
  backLabel: string;
  onDownloadExport?: () => Promise<Blob>;
};

export function TaskDetailContent({
  task,
  passport,
  passportLoading,
  passportError,
  backTo,
  backLabel,
  onDownloadExport,
}: TaskDetailContentProps) {
  const visibleTestLines = task.visible_tests
    ? task.visible_tests.replace(/\n$/, '').split('\n')
    : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <div className="flex items-center gap-2 text-xs text-[rgb(var(--muted))]">
          <Link to={backTo} className="inline-flex items-center gap-1 hover:text-[rgb(var(--text))]">
            <ArrowLeft className="h-3.5 w-3.5" />
            <span className="font-mono">{shortId(backLabel)}</span>
          </Link>
          <span>/</span>
          <span className="font-mono text-[rgb(var(--text))]">{shortId(task.id)}</span>
        </div>

        <div className="mt-2 flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="font-mono text-sm font-semibold text-[rgb(var(--ember))]" title={task.id}>{shortId(task.id)}</span>
              <h1 className="text-xl font-semibold tracking-tight text-[rgb(var(--text))]">{task.title}</h1>
              <TaskStatusBadge status={task.status} />
              <IllustrativeBadge illustrative={task.illustrative || passport?.illustrative} />
            </div>
            <div className="flex flex-wrap items-center gap-3 font-mono text-xs text-[rgb(var(--muted))]">
              <span>origin: {task.origin}</span>
              <span>·</span>
              <span>category: {task.category}</span>
              <span>·</span>
              <span>commit: {task.spec.base_commit}</span>
              <span>·</span>
              <span>difficulty: {task.difficulty !== null ? task.difficulty.toFixed(2) : '—'}</span>
              <span>·</span>
              <span>mutation: {formatPercent(task.mutation_score)}</span>
            </div>
          </div>
        </div>
      </div>

      {task.reject_reasons.length > 0 && (
        <div className="rounded-lg border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 p-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-[rgb(var(--fail))]">
            <ShieldAlert className="h-4 w-4" />
            Rejection / Quarantine Reasons
          </div>
          <ul className="mt-2 list-disc space-y-1 pl-5 text-xs text-[rgb(var(--text))]">
            {task.reject_reasons.map((reason, idx) => (
              <li key={idx}>{reason}</li>
            ))}
          </ul>
        </div>
      )}

      {/* Tabs */}
      <Tabs defaultValue="spec">
        <TabsList>
          <TabsTrigger value="spec">Spec</TabsTrigger>
          <TabsTrigger value="tests">Tests</TabsTrigger>
          <TabsTrigger value="mutation">Mutation</TabsTrigger>
          <TabsTrigger value="passport">Passport</TabsTrigger>
        </TabsList>

        {/* Spec Tab */}
        <TabsContent value="spec" className="space-y-4">
          <Card>
            <CardHeader className="pb-2">
              <CardTitle>Summary</CardTitle>
            </CardHeader>
            <CardContent className="text-sm leading-relaxed text-[rgb(var(--text))]">
              {task.spec.summary}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle>Interface Contract</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {task.spec.interface.symbols.map((sym, idx) => (
                <div
                  key={`${sym.module}.${sym.name}-${idx}`}
                  className="rounded-md border border-[rgb(var(--border))] bg-[rgb(var(--bg))] p-3.5"
                >
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <Badge variant="ember" className="font-mono text-[10px]">
                      {sym.kind}
                    </Badge>
                    <span className="font-mono text-[rgb(var(--muted))]">{sym.module}</span>
                    {sym.raises && sym.raises.length > 0 && (
                      <span className="font-mono text-[rgb(var(--fail))]">
                        raises: {sym.raises.join(', ')}
                      </span>
                    )}
                  </div>
                  <pre className="mt-2 overflow-x-auto font-mono text-xs text-[rgb(var(--text))]">
                    <code>{sym.signature}</code>
                  </pre>
                  {sym.doc && <p className="mt-2 text-xs text-[rgb(var(--muted))]">{sym.doc}</p>}
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-3">
              <CardTitle>Requirements ({task.spec.requirements.length})</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <div className="overflow-x-auto border-t border-[rgb(var(--border))]">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[rgb(var(--border))] bg-[rgb(var(--g-850))] text-[rgb(var(--muted))]">
                    <tr>
                      <th className="w-20 px-4 py-2.5 font-medium">ID</th>
                      <th className="px-4 py-2.5 font-medium">Behavior</th>
                      <th className="px-4 py-2.5 font-medium">Acceptance Condition</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[rgb(var(--border))]">
                    {task.spec.requirements.map((req) => (
                      <tr key={req.id} className="align-top hover:bg-[rgb(var(--elevated))]/40">
                        <td className="px-4 py-3 font-mono font-semibold text-[rgb(var(--ember))]">
                          {req.id}
                        </td>
                        <td className="px-4 py-3 text-[rgb(var(--text))]">{req.behavior}</td>
                        <td className="px-4 py-3 font-mono text-[rgb(var(--muted))]">{req.acceptance}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader className="pb-3">
                <CardTitle>Constraints</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <div>
                  <div className="text-[rgb(var(--muted))]">Allowed paths</div>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {task.spec.constraints.allowed_paths?.length ? (
                      task.spec.constraints.allowed_paths.map((p) => (
                        <Badge key={p} variant="default" className="font-mono">
                          {p}
                        </Badge>
                      ))
                    ) : (
                      <span className="font-mono text-[rgb(var(--dim))]">—</span>
                    )}
                  </div>
                </div>
                <div>
                  <div className="text-[rgb(var(--muted))]">Protected paths</div>
                  <div className="mt-1 flex flex-wrap gap-1.5">
                    {task.spec.constraints.protected_paths?.length ? (
                      task.spec.constraints.protected_paths.map((p) => (
                        <Badge key={p} variant="muted" className="font-mono">
                          {p}
                        </Badge>
                      ))
                    ) : (
                      <span className="font-mono text-[rgb(var(--dim))]">—</span>
                    )}
                  </div>
                </div>
                <div className="flex items-center justify-between border-t border-[rgb(var(--border))] pt-2.5">
                  <span className="text-[rgb(var(--muted))]">No new dependencies</span>
                  <span className="font-mono text-[rgb(var(--text))]">
                    {task.spec.constraints.no_new_dependencies ? 'true' : 'false'}
                  </span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle>Edge Cases &amp; Ambiguity</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <div>
                  <div className="text-[rgb(var(--muted))]">Edge cases</div>
                  {task.spec.edge_cases && task.spec.edge_cases.length > 0 ? (
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {task.spec.edge_cases.map((ec) => (
                        <Badge key={ec} variant="muted" className="font-mono">
                          {ec}
                        </Badge>
                      ))}
                    </div>
                  ) : (
                    <p className="mt-1 text-[rgb(var(--dim))]">None listed.</p>
                  )}
                </div>

                <div className="border-t border-[rgb(var(--border))] pt-2.5">
                  <div className="text-[rgb(var(--muted))]">Ambiguity flags</div>
                  {task.spec.ambiguity_flags.length === 0 ? (
                    <p className="mt-1 font-mono text-[rgb(var(--pass))]">0 unresolved flags (G03 pass)</p>
                  ) : (
                    <ul className="mt-1.5 space-y-1.5">
                      {task.spec.ambiguity_flags.map((flag) => (
                        <li
                          key={flag.id}
                          className="rounded border border-[rgb(var(--border))] bg-[rgb(var(--bg))] p-2"
                        >
                          <div className="flex items-center justify-between font-mono">
                            <span>{flag.id}</span>
                            <Badge variant={flag.resolved ? 'pass' : 'fail'}>
                              {flag.resolved ? 'resolved' : 'unresolved'}
                            </Badge>
                          </div>
                          <p className="mt-1 text-[rgb(var(--text))]">{flag.question}</p>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        {/* Tests Tab */}
        <TabsContent value="tests" className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-500/35 bg-amber-500/10 px-4 py-3 text-xs text-amber-200">
            <div className="flex items-center gap-2">
              <Lock className="h-4 w-4 text-amber-300" />
              <span>
                <strong>Hidden tests sealed</strong> — only visible sample tests are exposed in the
                public task interface.
              </span>
            </div>
            {passport?.validation.feature_tests_total !== null &&
              passport?.validation.feature_tests_total !== undefined && (
                <span className="font-mono text-amber-300">
                  Total feature suite: {passport.validation.feature_tests_total} tests
                </span>
              )}
          </div>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-3">
              <CardTitle>Visible Tests</CardTitle>
              <span className="font-mono text-xs text-[rgb(var(--dim))]">
                {visibleTestLines.length} lines
              </span>
            </CardHeader>
            <CardContent>
              {visibleTestLines.length === 0 ? (
                <div className="py-8 text-center text-xs text-[rgb(var(--dim))]">
                  No visible tests available.
                </div>
              ) : (
                <div className="overflow-x-auto rounded-md border border-[rgb(var(--border))] bg-[rgb(var(--bg))] font-mono text-xs">
                  <table className="w-full border-collapse">
                    <tbody>
                      {visibleTestLines.map((line, i) => (
                        <tr key={i} className="hover:bg-[rgb(var(--surface))]/60">
                          <td className="w-10 select-none border-r border-[rgb(var(--border))] px-3 py-0.5 text-right text-[rgb(var(--dim))]">
                            {i + 1}
                          </td>
                          <td className="whitespace-pre px-3 py-0.5 text-[rgb(var(--text))]">{line}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>

          {task.reference_patch && (
            <Card>
              <CardHeader className="pb-3">
                <CardTitle>Reference Patch (Revealed)</CardTitle>
              </CardHeader>
              <CardContent>
                <pre className="overflow-x-auto rounded-md border border-[rgb(var(--border))] bg-[rgb(var(--bg))] p-3 font-mono text-xs text-[rgb(var(--text))]">
                  {task.reference_patch}
                </pre>
              </CardContent>
            </Card>
          )}
        </TabsContent>

        {/* Mutation Tab */}
        <TabsContent value="mutation">
          <MutationPanel
            mutants={task.mutants}
            mutationScore={task.mutation_score}
            passportMutation={passport?.mutation}
          />
        </TabsContent>

        {/* Passport Tab */}
        <TabsContent value="passport">
          {passportLoading && (
            <div className="h-64 animate-pulse rounded-lg border border-[rgb(var(--border))] bg-[rgb(var(--surface))]" />
          )}
          {passportError && (
            <div className="flex items-center gap-2 rounded-lg border border-[rgb(var(--fail))]/40 bg-[rgb(var(--fail))]/10 p-4 text-xs text-[rgb(var(--fail))]">
              <AlertCircle className="h-4 w-4" />
              Failed to load passport: {passportError.message}
            </div>
          )}
          {!passportLoading && !passportError && !passport && (
            <Card>
              <CardContent className="py-10 text-center text-xs text-[rgb(var(--muted))]">
                No passport JSON file included for this task.
              </CardContent>
            </Card>
          )}
          {passport && (
            <PassportViewer passport={passport} onDownloadExport={onDownloadExport} title={task.title} />
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}

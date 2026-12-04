import { useState } from 'react';
import { Check, Code2, Copy, Download } from 'lucide-react';
import { ALL_GATES, GATE_MAP, api, type Passport } from '@/api';
import { PassportCertificate } from '@/components/PassportCertificate';
import { GateStatusBadge } from '@/components/StatusBadge';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { formatDuration, formatPercent, formatUsd } from '@/lib/utils';

function CopyButton({ value, label }: { value: string; label: string }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch {
      // Clipboard unavailable
    }
  };

  return (
    <button
      type="button"
      onClick={handleCopy}
      aria-label={`Copy ${label}`}
      className="inline-flex items-center gap-1 rounded border border-[rgb(var(--border))] bg-[rgb(var(--bg))] px-2 py-0.5 font-mono text-[11px] text-[rgb(var(--muted))] hover:border-[rgb(var(--border-strong))] hover:text-[rgb(var(--text))]"
    >
      {copied ? <Check className="h-3 w-3 text-[rgb(var(--pass))]" /> : <Copy className="h-3 w-3" />}
      {copied ? 'Copied' : 'Copy'}
    </button>
  );
}

type PassportViewerProps = {
  passport: Passport;
  onDownloadExport?: () => Promise<Blob>;
  title?: string;
};

export function PassportViewer({ passport, onDownloadExport, title }: PassportViewerProps) {
  const [showRaw, setShowRaw] = useState(false);
  const [downloading, setDownloading] = useState(false);

  const handleDownload = async () => {
    setDownloading(true);
    try {
      const blob = onDownloadExport
        ? await onDownloadExport()
        : await api.downloadTaskExport(passport.task_id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${passport.task_id}_package.${blob.type.includes('zip') ? 'zip' : 'json'}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } finally {
      setDownloading(false);
    }
  };

  const gateMap = new Map(passport.gates.map((g) => [g.id, g]));
  const reqEntries = Object.entries(passport.validation.requirement_coverage);
  const maxReqTests = Math.max(1, ...reqEntries.map(([, count]) => count));

  const integrityEntries = [
    { label: 'spec_sha256', value: passport.integrity.spec_sha256 },
    { label: 'reference_sha256', value: passport.integrity.reference_sha256 },
    { label: 'visible_tests_sha256', value: passport.integrity.visible_tests_sha256 },
    { label: 'hidden_tests_sha256', value: passport.integrity.hidden_tests_sha256 },
  ];

  return (
    <div className="space-y-4">
      <PassportCertificate
        passport={passport}
        title={title}
        actions={
          <>
            <Button type="button" size="sm" onClick={handleDownload} disabled={downloading}>
              <Download className="h-3.5 w-3.5" />
              {downloading ? 'Preparing…' : 'Download task package'}
            </Button>
            <Button type="button" variant="secondary" size="sm" onClick={() => setShowRaw((v) => !v)}>
              <Code2 className="h-3.5 w-3.5" />
              {showRaw ? 'Hide passport JSON' : 'Passport JSON'}
            </Button>
            <CopyButton value={JSON.stringify(passport, null, 2)} label="passport JSON" />
          </>
        }
      />

      {showRaw && (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="font-mono text-xs text-[rgb(var(--muted))]">passport.json</CardTitle>
            <CopyButton value={JSON.stringify(passport, null, 2)} label="raw passport JSON" />
          </CardHeader>
          <CardContent>
            <pre className="max-h-96 overflow-auto rounded-md border border-[rgb(var(--border))] bg-[rgb(var(--bg))] p-3 font-mono text-xs text-[rgb(var(--text))]">
              {JSON.stringify(passport, null, 2)}
            </pre>
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 lg:grid-cols-2">
        {/* 13-Gate Checklist */}
        <Card>
          <CardHeader className="pb-3">
            <CardTitle>13-Gate Acceptance Checklist</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <div className="divide-y divide-[rgb(var(--border))] border-t border-[rgb(var(--border))]">
              {ALL_GATES.map((def) => {
                const gate = gateMap.get(def.id);
                return (
                  <div
                    key={def.id}
                    className="flex items-center justify-between gap-3 px-4 py-2 text-xs"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="font-mono font-semibold text-[rgb(var(--text))]">{def.id}</span>
                        <span className="text-[rgb(var(--muted))]">{GATE_MAP[def.id].description}</span>
                      </div>
                      {gate?.detail && (
                        <div className="mt-0.5 truncate font-mono text-[11px] text-[rgb(var(--dim))]">
                          {gate.detail}
                        </div>
                      )}
                    </div>
                    <GateStatusBadge status={gate?.status ?? 'pending'} />
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>

        {/* Coverage, Stub Attacks, Provenance & Integrity */}
        <div className="space-y-4">
          {/* Requirement Coverage Bars */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle>Requirement Test Coverage</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {reqEntries.length === 0 ? (
                <p className="text-xs text-[rgb(var(--dim))]">No requirement coverage recorded.</p>
              ) : (
                reqEntries.map(([reqId, count]) => {
                  const widthPct = Math.round((count / maxReqTests) * 100);
                  return (
                    <div key={reqId} className="space-y-1">
                      <div className="flex items-center justify-between font-mono text-xs">
                        <span className="text-[rgb(var(--text))]">{reqId}</span>
                        <span className="text-[rgb(var(--muted))]">
                          {count} {count === 1 ? 'test' : 'tests'}
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-[rgb(var(--bg))]">
                        <div
                          className="h-full rounded-full bg-[rgb(var(--ember))]"
                          style={{ width: `${widthPct}%` }}
                        />
                      </div>
                    </div>
                  );
                })
              )}
            </CardContent>
          </Card>

          {/* Stub Attacks */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle>Stub &amp; Hardcoding Attacks (G10)</CardTitle>
            </CardHeader>
            <CardContent>
              {!passport.validation.stub_attacks || passport.validation.stub_attacks.length === 0 ? (
                <p className="text-xs text-[rgb(var(--dim))]">No stub attack records.</p>
              ) : (
                <div className="flex flex-wrap gap-2">
                  {passport.validation.stub_attacks.map((attack) => (
                    <div
                      key={attack.kind}
                      className="flex items-center gap-2 rounded border border-[rgb(var(--border))] bg-[rgb(var(--bg))] px-2.5 py-1.5 text-xs"
                    >
                      <span className="font-mono text-[rgb(var(--text))]">{attack.kind}</span>
                      <Badge variant={attack.rejected ? 'pass' : 'fail'}>
                        {attack.rejected ? 'rejected' : 'passed (bad)'}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
              <div className="mt-3 flex flex-wrap gap-4 border-t border-[rgb(var(--border))] pt-2.5 font-mono text-[11px] text-[rgb(var(--muted))]">
                <span>Repeat runs: {passport.validation.repeat_runs}</span>
                <span>Inconsistent: {passport.validation.inconsistent_runs ?? '—'}</span>
                <span>
                  Regression: {passport.validation.regression_tests_total ?? '—'} tests
                </span>
              </div>
            </CardContent>
          </Card>

          {/* Models & Quality */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle>Models &amp; Quality Signals</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2 font-mono">
                <div className="rounded bg-[rgb(var(--bg))] px-2.5 py-1.5">
                  <div className="text-[10px] text-[rgb(var(--dim))]">CREATOR</div>
                  <div className="text-[rgb(var(--text))]">{passport.models.creator ?? '—'}</div>
                </div>
                <div className="rounded bg-[rgb(var(--bg))] px-2.5 py-1.5">
                  <div className="text-[10px] text-[rgb(var(--dim))]">DEVELOPER</div>
                  <div className="text-[rgb(var(--text))]">{passport.models.developer ?? '—'}</div>
                </div>
                <div className="rounded bg-[rgb(var(--bg))] px-2.5 py-1.5">
                  <div className="text-[10px] text-[rgb(var(--dim))]">TESTER</div>
                  <div className="text-[rgb(var(--text))]">{passport.models.tester ?? '—'}</div>
                </div>
                <div className="rounded bg-[rgb(var(--bg))] px-2.5 py-1.5">
                  <div className="text-[10px] text-[rgb(var(--dim))]">SOLVER</div>
                  <div className="text-[rgb(var(--text))]">{passport.models.solver ?? 'not run'}</div>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2 border-t border-[rgb(var(--border))] pt-2.5 font-mono">
                <div>
                  <div className="text-[10px] text-[rgb(var(--dim))]">DIFFICULTY</div>
                  <div>{passport.quality.difficulty_score?.toFixed(2) ?? '—'}</div>
                </div>
                <div>
                  <div className="text-[10px] text-[rgb(var(--dim))]">MAX SIMILARITY</div>
                  <div>{formatPercent(passport.quality.max_similarity)}</div>
                </div>
                <div>
                  <div className="text-[10px] text-[rgb(var(--dim))]">COST / TIME</div>
                  <div>
                    {formatUsd(passport.history.llm_cost_usd)} ·{' '}
                    {formatDuration(passport.history.runtime_s)}
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Integrity Hashes */}
          <Card>
            <CardHeader className="pb-3">
              <CardTitle>Integrity Hashes (SHA-256)</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {integrityEntries.map((item) => (
                <div
                  key={item.label}
                  className="flex items-center justify-between gap-2 rounded bg-[rgb(var(--bg))] px-3 py-1.5 text-xs"
                >
                  <span className="font-mono text-[rgb(var(--muted))]">{item.label}</span>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[rgb(var(--text))]">{item.value ?? '—'}</span>
                    {item.value && <CopyButton value={item.value} label={item.label} />}
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

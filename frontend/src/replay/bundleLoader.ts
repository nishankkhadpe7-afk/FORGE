import JSZip from 'jszip';
import type { ForgeEvent, Passport, Run, TaskDetail } from '@/api';
import type { RecordedRunBundle } from './types';

function normalizeBundlePath(rawPath: string): string {
  return rawPath.replace(/\\/g, '/').replace(/^\.\//, '');
}

function stripRootPrefix(paths: string[]): (p: string) => string {
  const runJsonPath = paths.find((p) => p === 'run.json' || p.endsWith('/run.json'));
  if (!runJsonPath || runJsonPath === 'run.json') {
    return (p) => p;
  }
  const prefix = runJsonPath.slice(0, runJsonPath.length - 'run.json'.length);
  return (p) => (p.startsWith(prefix) ? p.slice(prefix.length) : p);
}

function parseEventsJsonl(raw: string): ForgeEvent[] {
  const events: ForgeEvent[] = [];
  const lines = raw.split('\n');
  for (let i = 0; i < lines.length; i += 1) {
    const trimmed = lines[i].trim();
    if (!trimmed) continue;
    try {
      events.push(JSON.parse(trimmed) as ForgeEvent);
    } catch (err) {
      throw new Error(`Invalid JSON on events.jsonl line ${i + 1}: ${(err as Error).message}`);
    }
  }
  return events.sort((a, b) => a.seq - b.seq);
}

function buildBundleFromMap(
  entries: Map<string, string>,
  sourceLabel: string
): RecordedRunBundle {
  const normalizedKeys = Array.from(entries.keys()).map(normalizeBundlePath);
  const strip = stripRootPrefix(normalizedKeys);

  const files = new Map<string, string>();
  for (const [rawKey, content] of entries.entries()) {
    const rel = strip(normalizeBundlePath(rawKey));
    files.set(rel, content);
  }

  const runRaw = files.get('run.json');
  if (!runRaw) {
    throw new Error('Recorded bundle is missing required run.json');
  }

  let run: Run;
  try {
    run = JSON.parse(runRaw) as Run;
  } catch (err) {
    throw new Error(`Invalid run.json: ${(err as Error).message}`);
  }

  const eventsRaw = files.get('events.jsonl');
  if (eventsRaw === undefined) {
    throw new Error('Recorded bundle is missing required events.jsonl');
  }
  const events = parseEventsJsonl(eventsRaw);

  const tasks: Record<string, TaskDetail> = {};
  const passports: Record<string, Passport> = {};

  for (const [relPath, content] of files.entries()) {
    if (relPath.startsWith('tasks/') && relPath.endsWith('.json')) {
      try {
        const parsed = JSON.parse(content) as TaskDetail;
        const fallbackId = relPath.slice('tasks/'.length, -'.json'.length);
        const key = parsed.id || fallbackId;
        tasks[key] = parsed;
      } catch (err) {
        throw new Error(`Invalid JSON in ${relPath}: ${(err as Error).message}`);
      }
    } else if (relPath.startsWith('passports/') && relPath.endsWith('.json')) {
      try {
        const parsed = JSON.parse(content) as Passport;
        const fallbackId = relPath
          .slice('passports/'.length, -'.json'.length)
          .replace(/\.passport$/, '');
        const key = parsed.task_id || fallbackId;
        passports[key] = parsed;
      } catch (err) {
        throw new Error(`Invalid JSON in ${relPath}: ${(err as Error).message}`);
      }
    }
  }

  const lastEventTs = events.length > 0 ? events[events.length - 1].ts : null;
  const recordedAt = run.finished_at ?? run.started_at ?? lastEventTs ?? null;

  return {
    run,
    events,
    tasks,
    passports,
    recordedAt,
    sourceLabel,
  };
}

export async function loadBundleFromZipBuffer(
  buffer: ArrayBuffer,
  sourceLabel: string
): Promise<RecordedRunBundle> {
  const zip = await JSZip.loadAsync(buffer);
  const entries = new Map<string, string>();

  const pending: Promise<void>[] = [];
  zip.forEach((relativePath, zipEntry) => {
    if (zipEntry.dir) return;
    if (relativePath.endsWith('.json') || relativePath.endsWith('.jsonl')) {
      pending.push(
        zipEntry.async('string').then((text) => {
          entries.set(relativePath, text);
        })
      );
    }
  });

  await Promise.all(pending);
  return buildBundleFromMap(entries, sourceLabel);
}

export async function loadBundleFromFolderFiles(files: FileList | File[]): Promise<RecordedRunBundle> {
  const list = Array.from(files);
  if (list.length === 0) {
    throw new Error('No files selected');
  }

  if (list.length === 1 && list[0].name.toLowerCase().endsWith('.zip')) {
    const buffer = await list[0].arrayBuffer();
    return loadBundleFromZipBuffer(buffer, list[0].name);
  }

  const entries = new Map<string, string>();
  await Promise.all(
    list
      .filter((f) => f.name.endsWith('.json') || f.name.endsWith('.jsonl'))
      .map(async (file) => {
        const relPath = file.webkitRelativePath || file.name;
        const text = await file.text();
        entries.set(relPath, text);
      })
  );

  const firstRel = list[0].webkitRelativePath;
  const folderName = firstRel ? firstRel.split('/')[0] : 'Selected files';
  return buildBundleFromMap(entries, folderName);
}

function isZipMagic(buffer: ArrayBuffer): boolean {
  if (buffer.byteLength < 4) return false;
  const bytes = new Uint8Array(buffer, 0, 4);
  return bytes[0] === 0x50 && bytes[1] === 0x4b && bytes[2] === 0x03 && bytes[3] === 0x04;
}

export async function loadBundleFromUrl(url: string): Promise<RecordedRunBundle> {
  const trimmed = url.trim();
  if (!trimmed) {
    throw new Error('Replay URL is empty');
  }

  const res = await fetch(trimmed);
  if (!res.ok) {
    throw new Error(`Failed to fetch replay URL (${res.status} ${res.statusText})`);
  }

  const contentType = res.headers.get('content-type') || '';
  const buffer = await res.arrayBuffer();

  if (
    trimmed.toLowerCase().endsWith('.zip') ||
    contentType.includes('zip') ||
    contentType.includes('octet-stream') ||
    isZipMagic(buffer)
  ) {
    return loadBundleFromZipBuffer(buffer, trimmed);
  }

  // Otherwise treat URL as a base directory URL containing run.json, events.jsonl, tasks/, passports/
  const baseUrl = trimmed.replace(/\/+$/, '');
  const [runRes, eventsRes] = await Promise.all([
    fetch(`${baseUrl}/run.json`),
    fetch(`${baseUrl}/events.jsonl`),
  ]);

  if (!runRes.ok) {
    throw new Error(`Failed to fetch ${baseUrl}/run.json (${runRes.status})`);
  }
  if (!eventsRes.ok) {
    throw new Error(`Failed to fetch ${baseUrl}/events.jsonl (${eventsRes.status})`);
  }

  const entries = new Map<string, string>();
  entries.set('run.json', await runRes.text());
  const eventsText = await eventsRes.text();
  entries.set('events.jsonl', eventsText);

  const discoveredTaskIds = new Set<string>();
  for (const ev of parseEventsJsonl(eventsText)) {
    if (ev.task_id) discoveredTaskIds.add(ev.task_id);
  }

  // Also inspect optional manifest.json if hosted alongside the folder
  try {
    const manifestRes = await fetch(`${baseUrl}/manifest.json`);
    if (manifestRes.ok) {
      const manifest = (await manifestRes.json()) as {
        tasks?: string[];
        passports?: string[];
      };
      manifest.tasks?.forEach((t) => discoveredTaskIds.add(t.replace(/\.json$/, '')));
      manifest.passports?.forEach((p) => discoveredTaskIds.add(p.replace(/\.json$/, '')));
    }
  } catch {
    // Optional manifest
  }

  await Promise.all(
    Array.from(discoveredTaskIds).map(async (taskId) => {
      const [taskRes, passportRes] = await Promise.all([
        fetch(`${baseUrl}/tasks/${encodeURIComponent(taskId)}.json`).catch(() => null),
        fetch(`${baseUrl}/passports/${encodeURIComponent(taskId)}.json`).catch(() => null),
      ]);
      if (taskRes?.ok) {
        entries.set(`tasks/${taskId}.json`, await taskRes.text());
      }
      if (passportRes?.ok) {
        entries.set(`passports/${taskId}.json`, await passportRes.text());
      }
    })
  );

  return buildBundleFromMap(entries, baseUrl);
}

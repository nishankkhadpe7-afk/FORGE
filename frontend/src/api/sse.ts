import { useCallback, useEffect, useRef, useState } from 'react';
import eventsRaw from '@contracts/examples/events.example.jsonl?raw';
import { API_BASE } from './client';
import { IS_MOCK } from './index';
import type { ForgeEvent } from './types';

const parsedMockEvents: ForgeEvent[] = eventsRaw
  .split('\n')
  .map((line) => line.trim())
  .filter(Boolean)
  .map((line) => JSON.parse(line) as ForgeEvent);

export type UseRunEventsResult = {
  events: ForgeEvent[];
  isConnected: boolean;
  isComplete: boolean;
  error: string | null;
  replay: () => void;
};

export function useRunEvents(runId: string | undefined): UseRunEventsResult {
  const [events, setEvents] = useState<ForgeEvent[]>([]);
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const [isComplete, setIsComplete] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [replayNonce, setReplayNonce] = useState<number>(0);
  const lastSeqRef = useRef<number>(0);

  const replay = useCallback(() => {
    setEvents([]);
    setIsComplete(false);
    setError(null);
    lastSeqRef.current = 0;
    setReplayNonce((n) => n + 1);
  }, []);

  useEffect(() => {
    if (!runId) return;

    if (IS_MOCK) {
      setEvents([]);
      setIsConnected(true);
      setIsComplete(false);
      setError(null);

      let index = 0;
      const timer = window.setInterval(() => {
        if (index >= parsedMockEvents.length) {
          window.clearInterval(timer);
          setIsConnected(false);
          setIsComplete(true);
          return;
        }
        const nextEvent: ForgeEvent = {
          ...parsedMockEvents[index],
          run_id: runId,
        };
        index += 1;
        setEvents((prev) => [...prev, nextEvent]);
      }, 400);

      return () => {
        window.clearInterval(timer);
      };
    }

    setEvents([]);
    setIsComplete(false);
    setError(null);
    lastSeqRef.current = 0;

    let closed = false;
    let source: EventSource | null = null;

    const connect = () => {
      if (closed) return;
      const afterQuery = lastSeqRef.current > 0 ? `?after_seq=${lastSeqRef.current}` : '';
      source = new EventSource(`${API_BASE}/runs/${encodeURIComponent(runId)}/events${afterQuery}`);

      source.onopen = () => {
        setIsConnected(true);
        setError(null);
      };

      const handleEvent = (ev: MessageEvent<string>) => {
        try {
          const parsed = JSON.parse(ev.data) as ForgeEvent;
          if (parsed.seq <= lastSeqRef.current) return;
          lastSeqRef.current = parsed.seq;
          setEvents((prev) => [...prev, parsed]);
        } catch {
          // Ignore malformed event frame
        }
      };

      source.addEventListener('forge', handleEvent as EventListener);
      source.onmessage = handleEvent;

      source.onerror = () => {
        setIsConnected(false);
        // The server closes the stream once the run is terminal: that is completion, not a fault.
        fetch(`${API_BASE}/runs/${encodeURIComponent(runId)}`)
          .then((res) => (res.ok ? res.json() : null))
          .then((run: { status?: string } | null) => {
            if (closed) return;
            if (run && (run.status === 'done' || run.status === 'error')) {
              source?.close();
              setIsComplete(true);
              setError(null);
            } else {
              setError('Live stream interrupted — reconnecting');
            }
          })
          .catch(() => {
            if (!closed) setError('Live stream interrupted — reconnecting');
          });
      };
    };

    connect();

    return () => {
      closed = true;
      source?.close();
    };
  }, [runId, replayNonce]);

  return {
    events,
    isConnected,
    isComplete,
    error,
    replay,
  };
}

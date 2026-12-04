import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import {
  loadBundleFromFolderFiles,
  loadBundleFromUrl,
} from './bundleLoader';
import type { RecordedRunBundle, ReplaySpeed } from './types';

type ReplayContextValue = {
  bundle: RecordedRunBundle | null;
  isLoading: boolean;
  error: string | null;
  visibleCount: number;
  isPlaying: boolean;
  speed: ReplaySpeed;
  setSpeed: (speed: ReplaySpeed) => void;
  play: () => void;
  pause: () => void;
  restart: () => void;
  jumpToEnd: () => void;
  loadFiles: (files: FileList | File[]) => Promise<void>;
  loadUrl: (url: string) => Promise<void>;
  clearBundle: () => void;
};

const ReplayContext = createContext<ReplayContextValue | null>(null);

const BASE_EVENT_INTERVAL_MS = 600;

export function ReplayProvider({ children }: { children: ReactNode }) {
  const [bundle, setBundle] = useState<RecordedRunBundle | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [visibleCount, setVisibleCount] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [speed, setSpeed] = useState<ReplaySpeed>(1);

  const activateBundle = useCallback((loaded: RecordedRunBundle) => {
    setBundle(loaded);
    setVisibleCount(0);
    setIsPlaying(loaded.events.length > 0);
    setError(null);
  }, []);

  const loadFiles = useCallback(
    async (files: FileList | File[]) => {
      setIsLoading(true);
      setError(null);
      try {
        const loaded = await loadBundleFromFolderFiles(files);
        activateBundle(loaded);
      } catch (err) {
        setError((err as Error).message || 'Failed to load recorded run bundle');
      } finally {
        setIsLoading(false);
      }
    },
    [activateBundle]
  );

  const loadUrl = useCallback(
    async (url: string) => {
      setIsLoading(true);
      setError(null);
      try {
        const loaded = await loadBundleFromUrl(url);
        activateBundle(loaded);
      } catch (err) {
        setError((err as Error).message || 'Failed to load replay bundle from URL');
      } finally {
        setIsLoading(false);
      }
    },
    [activateBundle]
  );

  // Auto-load VITE_REPLAY_URL if configured
  useEffect(() => {
    const replayUrl = import.meta.env.VITE_REPLAY_URL as string | undefined;
    if (replayUrl && replayUrl.trim()) {
      void loadUrl(replayUrl.trim());
    }
  }, [loadUrl]);

  // Playback timer respecting 1x / 2x / 4x speed
  useEffect(() => {
    if (!bundle || !isPlaying) return;
    if (visibleCount >= bundle.events.length) {
      setIsPlaying(false);
      return;
    }

    const delayMs = Math.max(40, Math.round(BASE_EVENT_INTERVAL_MS / speed));
    const timer = window.setInterval(() => {
      setVisibleCount((prev) => {
        if (!bundle || prev >= bundle.events.length) {
          setIsPlaying(false);
          return prev;
        }
        const next = prev + 1;
        if (next >= bundle.events.length) {
          setIsPlaying(false);
        }
        return next;
      });
    }, delayMs);

    return () => window.clearInterval(timer);
  }, [bundle, isPlaying, speed, visibleCount]);

  const play = useCallback(() => {
    if (!bundle || bundle.events.length === 0) return;
    if (visibleCount >= bundle.events.length) {
      setVisibleCount(0);
    }
    setIsPlaying(true);
  }, [bundle, visibleCount]);

  const pause = useCallback(() => {
    setIsPlaying(false);
  }, []);

  const restart = useCallback(() => {
    if (!bundle) return;
    setVisibleCount(0);
    setIsPlaying(bundle.events.length > 0);
  }, [bundle]);

  const jumpToEnd = useCallback(() => {
    if (!bundle) return;
    setIsPlaying(false);
    setVisibleCount(bundle.events.length);
  }, [bundle]);

  const clearBundle = useCallback(() => {
    setIsPlaying(false);
    setVisibleCount(0);
    setBundle(null);
    setError(null);
  }, []);

  const value = useMemo<ReplayContextValue>(
    () => ({
      bundle,
      isLoading,
      error,
      visibleCount,
      isPlaying,
      speed,
      setSpeed,
      play,
      pause,
      restart,
      jumpToEnd,
      loadFiles,
      loadUrl,
      clearBundle,
    }),
    [
      bundle,
      isLoading,
      error,
      visibleCount,
      isPlaying,
      speed,
      play,
      pause,
      restart,
      jumpToEnd,
      loadFiles,
      loadUrl,
      clearBundle,
    ]
  );

  return <ReplayContext.Provider value={value}>{children}</ReplayContext.Provider>;
}

export function useReplay(): ReplayContextValue {
  const ctx = useContext(ReplayContext);
  if (!ctx) {
    throw new Error('useReplay must be used inside ReplayProvider');
  }
  return ctx;
}

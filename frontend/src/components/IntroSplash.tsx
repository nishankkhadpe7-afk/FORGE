import { useEffect, useState } from 'react';

const KEY = 'forge-intro-seen';

/** Plays the FORGE intro once per browser session. Click / Esc skips. Reduced motion: never shown. */
export function IntroSplash() {
  const [show, setShow] = useState(() => {
    try {
      if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches) return false;
      return sessionStorage.getItem(KEY) !== '1';
    } catch {
      return false;
    }
  });
  const [leaving, setLeaving] = useState(false);

  const done = () => {
    try {
      sessionStorage.setItem(KEY, '1');
    } catch {
      /* ignore */
    }
    setLeaving(true);
    window.setTimeout(() => setShow(false), 450);
  };

  useEffect(() => {
    if (!show) return;
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && done();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [show]);

  if (!show) return null;
  return (
    <div
      role="presentation"
      onClick={done}
      className={`fixed inset-0 z-[100] flex cursor-pointer items-center justify-center bg-[#0f1115] transition-opacity duration-500 ${leaving ? 'opacity-0' : 'opacity-100'}`}
    >
      <video src="/brand/forge-intro.webm" autoPlay muted playsInline onEnded={done} className="w-[min(78vw,1100px)]" />
      <span className="absolute bottom-8 font-mono text-[11px] uppercase tracking-[0.2em] text-[#646c7a]">click or esc to skip</span>
    </div>
  );
}

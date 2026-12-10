// Tiny polling hook for the read-only REST panels. Read display is never gated; it just refreshes.

import { useCallback, useEffect, useRef, useState } from "react";

export function usePoll<T>(fn: () => Promise<T>, intervalMs: number): {
  data: T | null;
  error: string | null;
  refresh: () => Promise<void>;
} {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fnRef = useRef(fn);
  fnRef.current = fn;
  const aliveRef = useRef(true);

  const refresh = useCallback(async () => {
    try {
      const result = await fnRef.current();
      if (aliveRef.current) {
        setData(result);
        setError(null);
      }
    } catch (e) {
      if (aliveRef.current) setError(e instanceof Error ? e.message : String(e));
    }
  }, []);

  useEffect(() => {
    aliveRef.current = true;
    void refresh();
    const id = window.setInterval(() => void refresh(), intervalMs);
    return () => {
      aliveRef.current = false;
      window.clearInterval(id);
    };
  }, [intervalMs, refresh]);

  return { data, error, refresh };
}

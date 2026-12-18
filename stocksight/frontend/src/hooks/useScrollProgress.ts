import { useEffect, useState, type RefObject } from 'react';

/**
 * How far the page has scrolled through `ref`, as a number from 0 to 1.
 *
 * 0 = the top of the element is at the top of the viewport (nothing scrolled),
 * 1 = the bottom of the element has reached the bottom of the viewport.
 *
 * Reads are throttled to one per animation frame, so a fast scroll produces at
 * most 60 updates a second instead of one per scroll event.
 */
export function useScrollProgress<T extends HTMLElement>(ref: RefObject<T | null>): number {
  const [progress, setProgress] = useState(0);

  useEffect(() => {
    let frame = 0;

    const measure = () => {
      frame = 0;
      const el = ref.current;
      if (!el) return;
      // Distance the page can scroll while the element is on screen.
      const travel = el.offsetHeight - window.innerHeight;
      // How far into that distance we are. rect.top goes negative as we scroll.
      const scrolled = -el.getBoundingClientRect().top;
      const next = travel <= 0 ? 1 : scrolled / travel;
      // Rounded so tiny sub-pixel jitter doesn't trigger extra renders.
      setProgress(Math.min(1, Math.max(0, Math.round(next * 1000) / 1000)));
    };

    const schedule = () => {
      if (!frame) frame = window.requestAnimationFrame(measure);
    };

    measure();
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    return () => {
      if (frame) window.cancelAnimationFrame(frame);
      window.removeEventListener('scroll', schedule);
      window.removeEventListener('resize', schedule);
    };
  }, [ref]);

  return progress;
}

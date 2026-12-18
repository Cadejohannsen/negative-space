import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import Background from '../components/Background';
import IntroChart from '../components/intro/IntroChart';
import LoginForm from '../components/LoginForm';
import { useAuth } from '../context/AuthContext';
import { usePreferences } from '../context/PreferencesContext';
import { useScrollProgress } from '../hooks';
import { markIntroSeen } from '../lib/intro';

/**
 * The scroll-driven welcome sequence. This is the first thing a new visitor
 * sees. It starts playing by itself as soon as it opens, and on wide screens a
 * login panel sits on the right, so people can log in while it plays. On narrow
 * screens there is no room for the panel, so the intro ends at the login page
 * instead. The Skip button at the bottom jumps to the login page straight away.
 *
 * How it works, in one paragraph: the page is a very tall but completely empty
 * "track" (one viewport per scene, plus one spare) whose only job is to give
 * the page something to scroll. The visuals live in a separate stage that is
 * `position: fixed`, so it covers the screen and never moves. Scrolling
 * therefore does not move anything visually - it only changes one number,
 * `progress` (0 at the top of the track, 1 at the bottom). Every scene reads
 * that number to work out its own opacity and offset, so the animation is
 * perfectly tied to the scrollbar, forwards and backwards.
 */

// ------------------------------------------------------------------ content
interface Scene {
  kind: 'title' | 'feature' | 'finale';
  kicker: string;
  heading: string;
  body: string;
  /** Short supporting facts shown as chips under the text. */
  points?: string[];
}

const SCENES: Scene[] = [
  {
    kind: 'title',
    kicker: 'MarketMag',
    heading: 'STOCK MARKET\nPREDICTION',
    body: 'Live market data and daily AI price forecasts, with the track record to go with them.',
  },
  {
    kind: 'feature',
    kicker: '01 — Live market data',
    heading: 'The market, as it moves',
    body: 'Prices, interactive charts and the major indices are pulled from Yahoo Finance and refreshed automatically throughout the trading day.',
    points: ['Real quotes', 'Index overview', 'Auto refresh'],
  },
  {
    kind: 'feature',
    kicker: '02 — Daily AI forecasts',
    heading: 'A forecast after every close',
    body: 'When the bell rings, the models retrain on the newest data and publish fresh 1-day and 5-day forecasts, each with a confidence range rather than a single lucky number.',
    points: ['30+ stocks', '1 and 5 day horizons', 'Confidence ranges'],
  },
  {
    kind: 'feature',
    kicker: '03 — An honest track record',
    heading: 'Every call, scored',
    body: 'Yesterday’s forecasts are checked against what actually happened and kept on the record. You can see how often the AI was right before you trust it with anything.',
    points: ['Scored daily', 'Nothing hidden', 'Accuracy history'],
  },
  {
    kind: 'feature',
    kicker: '04 — Make it yours',
    heading: 'Built the way you like it',
    body: 'Light or dark, your own accent colour, fonts, chart style, indicators and dashboard layout. Pick once and it follows your account everywhere.',
    points: ['Themes', 'Custom dashboard', 'Saved to your account'],
  },
  {
    kind: 'finale',
    kicker: 'That’s the tour',
    heading: 'Ready when you are',
    body: 'Log in to get your watchlist, saved layout and preferences back.',
  },
];

const SCENE_COUNT = SCENES.length;
/** Share of the total scroll each scene occupies. */
const SPAN = 1 / SCENE_COUNT;
/** One viewport per scene, plus one extra so the last scene has time on screen. */
const TRACK_VIEWPORTS = SCENE_COUNT + 1;
/**
 * How many screens of scrolling each scene gets. Bigger = slower, more time to
 * read. 1.6 means you scroll a bit over one and a half screens per scene.
 */
const SCREENS_PER_SCENE = 1.6;
/**
 * How long each scene's text stays still and fully visible, as a fraction of
 * its slice either side of centre. 0.3 = it holds for 60% of its slice, fades
 * out over the next 20%, and the following scene fades in over the 20% after.
 * Must stay below 0.5, or neighbouring scenes would overlap.
 */
const HOLD = 0.3;
/**
 * Click-to-play speed: seconds each scene takes when the intro scrolls itself.
 * Because the hold zone is measured in scroll distance, the text still sits
 * still for most of this time.
 */
const SECONDS_PER_SCENE = 4.5;
/** Screen width (Tailwind's `lg`) from which the login panel is shown beside the text. */
const WIDE_QUERY = '(min-width: 1024px)';

/** Keys pressed while typing in the login form must not count as "take control". */
const inForm = (target: EventTarget | null) =>
  target instanceof HTMLElement && !!target.closest('input, textarea, select, form');

/** True while the screen is wide enough for the side-by-side login panel. */
function useIsWide() {
  const [wide, setWide] = useState(() => window.matchMedia?.(WIDE_QUERY).matches ?? false);
  useEffect(() => {
    const mq = window.matchMedia?.(WIDE_QUERY);
    if (!mq) return;
    const onChange = () => setWide(mq.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);
  return wide;
}

// ------------------------------------------------------------------ helpers
const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
/** 0 before `from`, 1 after `to`, linear in between. */
const ramp = (p: number, from: number, to: number) => clamp01((p - from) / (to - from));

// ------------------------------------------------------------------ page
const Intro: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { prefs } = usePreferences();

  const trackRef = useRef<HTMLDivElement>(null);
  const progress = useScrollProgress(trackRef);

  // Someone already logged in has no reason to be sent to the login form.
  const destination = user ? '/dashboard' : '/login';

  // Honour both the in-app Animations switch and the OS "reduce motion" setting.
  const [systemReduced] = useState(
    () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false,
  );
  const motionOff = !prefs.animations || systemReduced;
  const wide = useIsWide();

  const finish = useCallback(() => {
    markIntroSeen();
    navigate(destination, { replace: true });
  }, [destination, navigate]);

  // Seen once is seen; the gate on "/" will not send them back here.
  useEffect(() => {
    markIntroSeen();
  }, []);

  // Browsers helpfully restore your old scroll position on reload, which would
  // drop you into the middle of the intro. Start at the top, every time.
  useEffect(() => {
    const previous = window.history.scrollRestoration;
    window.history.scrollRestoration = 'manual';
    window.scrollTo({ top: 0, behavior: 'auto' });
    return () => {
      window.history.scrollRestoration = previous;
    };
  }, []);

  // Escape is the keyboard equivalent of the Skip button.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && !inForm(e.target)) finish();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [finish]);

  // Autoplay: the page scrolls itself at a steady speed, so every animation
  // runs exactly as if the user were scrolling. It starts as soon as the intro
  // opens. Clicking the screen pauses or resumes; any real scrolling takes back
  // control. Typing in the login panel does not stop it.
  const [autoplay, setAutoplay] = useState(!motionOff);
  useEffect(() => {
    if (!autoplay) return;
    const speed = (window.innerHeight * SCREENS_PER_SCENE) / SECONDS_PER_SCENE; // px per second
    let pos = window.scrollY; // kept as a float; scrollY rounds to whole pixels
    let last = performance.now();
    let frame = 0;

    const step = (now: number) => {
      pos += (speed * (now - last)) / 1000;
      last = now;
      const max = document.documentElement.scrollHeight - window.innerHeight;
      // 'instant' overrides the site-wide `scroll-behavior: smooth`, which would
      // otherwise try to animate each tiny step and fight this loop.
      window.scrollTo({ top: Math.min(pos, max), behavior: 'instant' });
      if (pos >= max) {
        setAutoplay(false); // reached the end; the hand-off below takes over
        return;
      }
      frame = window.requestAnimationFrame(step);
    };
    frame = window.requestAnimationFrame(step);

    const stop = () => setAutoplay(false);
    const onKey = (e: KeyboardEvent) => {
      if (!inForm(e.target)) stop();
    };
    window.addEventListener('wheel', stop, { passive: true });
    window.addEventListener('touchstart', stop, { passive: true });
    window.addEventListener('keydown', onKey);
    return () => {
      window.cancelAnimationFrame(frame);
      window.removeEventListener('wheel', stop);
      window.removeEventListener('touchstart', stop);
      window.removeEventListener('keydown', onKey);
    };
  }, [autoplay]);

  const onStageClick = (e: React.MouseEvent) => {
    // Buttons and links inside the stage (scene dots, finale buttons) do their own thing.
    if ((e.target as HTMLElement).closest('a, button')) return;
    setAutoplay((playing) => !playing);
  };

  // With the login panel on screen they can log in right here, so reaching
  // the end just stops there. Without it, hold a beat and go to the login page.
  const showPanel = wide && !user;
  const atEnd = !motionOff && !showPanel && progress >= 0.995;
  useEffect(() => {
    if (!atEnd) return;
    const timer = window.setTimeout(finish, 1300);
    return () => window.clearTimeout(timer); // scrolling back up cancels it
  }, [atEnd, finish]);

  if (motionOff) return <IntroStatic destination={destination} onDone={finish} />;

  const cueOut = 1 - ramp(progress, 0, 0.05);

  return (
    <div className="relative">
      <Background />

      {/* Thin bar across the top showing how far through the intro you are. */}
      <div className="fixed top-0 left-0 right-0 h-[3px] z-40 bg-line/10">
        <div
          className="h-full bg-accent origin-left"
          style={{ transform: `scaleX(${progress})` }}
        />
      </div>

      {/*
        The track: a tall, empty spacer. Its height is the entire reason the
        page scrolls, and one viewport per scene (+1 spare) is what makes
        `progress` advance at the rate the scenes below expect.
      */}
      <div ref={trackRef} style={{ height: `${TRACK_VIEWPORTS * SCREENS_PER_SCENE * 100}vh` }} aria-hidden />

      {/*
        The stage: everything you actually see. `fixed` rather than `sticky`
        because this project sets `overflow-x: hidden` on <body>, which makes
        sticky positioning unreliable in Chrome and Safari. Fixed also suits it
        better - the stage is meant to cover the screen for the whole intro.
        The stage is not scrollable itself, so wheel and touch scrolling pass
        straight through to the page.
      */}
      <div className="fixed inset-0 overflow-hidden cursor-pointer" onClick={onStageClick}>
        <IntroChart progress={progress} />

        {/* Wordmark, top left. */}
        <div className="absolute top-6 left-6 sm:left-8 z-20 flex items-center gap-2.5">
          <span className="w-2.5 h-2.5 rounded-full bg-accent" />
          <span className="font-head text-fg text-xl tracking-widest">MarketMag</span>
        </div>

        {/* Scene dots, right edge. Clicking one scrolls to that scene. */}
        <nav
          className="absolute left-2 sm:left-3 top-1/2 -translate-y-1/2 z-20 flex flex-col gap-3"
          aria-label="Intro sections"
        >
          {SCENES.map((scene, i) => {
            const active = Math.abs(progress - i / SCENE_COUNT) < SPAN / 2;
            return (
              <button
                key={scene.kicker}
                type="button"
                aria-label={scene.heading.replace('\n', ' ')}
                aria-current={active}
                onClick={() =>
                  window.scrollTo({ top: i * window.innerHeight * SCREENS_PER_SCENE, behavior: 'smooth' })
                }
                className="group grid place-items-center w-5 h-5"
              >
                <span
                  className={`rounded-full transition-all duration-300 ${
                    active
                      ? 'w-2.5 h-2.5 bg-accent'
                      : 'w-1.5 h-1.5 bg-fg/30 group-hover:bg-fg/70'
                  }`}
                />
              </button>
            );
          })}
        </nav>

        {/* The scenes themselves, stacked on top of each other. */}
        {SCENES.map((scene, i) => {
          // Where in the scroll this scene is meant to be centred.
          const at = i / SCENE_COUNT;
          // -1 = one scene below, 0 = centred, +1 = one scene above.
          let phase = (progress - at) / SPAN;
          // The last scene must not fade out again once we have arrived.
          if (i === SCENE_COUNT - 1) phase = Math.min(0, phase);
          // Hold zone: near the centre the scene counts as perfectly centred, so
          // it sits still and readable. Outside it, the scene moves and fades,
          // reaching fully gone at the halfway point to the next scene.
          const raw = Math.abs(phase);
          phase = raw <= HOLD ? 0 : (Math.sign(phase) * (raw - HOLD)) / (0.5 - HOLD);

          const away = Math.abs(phase);
          if (away >= 1) return null; // fully off screen - skip the work

          const opacity = clamp01(1 - away);
          // Deeper lines move further than the heading, which reads as depth.
          const shift = (depth: number) => `translateY(${-phase * depth}px)`;

          return (
            <section
              key={scene.kicker}
              className={`absolute inset-0 flex items-center px-8 sm:px-12 lg:px-16 z-10 ${
                showPanel ? 'lg:pr-[30rem] xl:pr-[34rem]' : ''
              }`}
              style={{ opacity, pointerEvents: opacity > 0.6 ? 'auto' : 'none' }}
              aria-hidden={opacity < 0.6}
            >
              <div className="max-w-xl" style={{ transform: `scale(${1 - away * 0.05})` }}>
                <p
                  className="text-accent text-xs sm:text-sm font-semibold uppercase tracking-[0.25em] mb-4"
                  style={{ transform: shift(30) }}
                >
                  {scene.kicker}
                </p>

                <h2
                  className="font-head text-fg leading-[0.95] mb-5 whitespace-pre-line"
                  style={{
                    fontSize:
                      scene.kind === 'title'
                        ? 'clamp(2.75rem, 8vw, 5.5rem)'
                        : 'clamp(2rem, 5.5vw, 3.75rem)',
                    transform: shift(55),
                  }}
                >
                  {scene.heading}
                </h2>

                <p
                  className="text-muted text-base sm:text-lg leading-relaxed max-w-lg"
                  style={{ fontWeight: 300, transform: shift(80) }}
                >
                  {scene.kind === 'finale' && showPanel
                    ? 'Enter your details on the right to get your watchlist, saved layout and preferences back.'
                    : scene.body}
                </p>

                {scene.points && (
                  <ul className="flex flex-wrap gap-2 mt-7" style={{ transform: shift(105) }}>
                    {scene.points.map((point, j) => (
                      <li
                        key={point}
                        className="px-3.5 py-1.5 rounded-full border border-line/20 bg-surface/50 backdrop-blur-sm text-xs sm:text-sm text-fg/90"
                        style={{
                          // Chips arrive one after another as the scene settles.
                          opacity: clamp01(1 - away * (1.2 + j * 0.3)),
                        }}
                      >
                        {point}
                      </li>
                    ))}
                  </ul>
                )}

                {scene.kind === 'finale' && (
                  <div
                    className="mt-9 flex flex-col sm:flex-row gap-3"
                    style={{ transform: shift(105) }}
                  >
                    {!showPanel && (
                      <button type="button" onClick={finish} className="btn-pill btn-pill-primary">
                        {user ? 'Open my dashboard' : 'Go to login'}
                      </button>
                    )}
                    {!user && (
                      <Link
                        to="/register"
                        onClick={markIntroSeen}
                        className="btn-pill btn-pill-secondary"
                      >
                        Create an account
                      </Link>
                    )}
                  </div>
                )}
              </div>
            </section>
          );
        })}

        {/* Shown while click-to-play is running. */}
        {autoplay && (
          <div className="absolute bottom-24 left-0 right-0 z-20 flex justify-center pointer-events-none">
            <p className="text-[11px] text-muted uppercase tracking-[0.3em]">Playing · click to pause</p>
          </div>
        )}

        {/* "Taking you there" notice, shown while the end-of-intro timer runs. */}
        {atEnd && (
          <div className="absolute bottom-24 left-0 right-0 z-20 flex flex-col items-center gap-2">
            <p className="text-xs text-muted uppercase tracking-[0.2em]">
              {user ? 'Opening your dashboard' : 'Taking you to login'}
            </p>
            <div className="w-36 h-[3px] rounded-full bg-line/15 overflow-hidden">
              <div className="intro-countdown h-full w-full bg-accent origin-left" />
            </div>
          </div>
        )}

        {/* Scroll hint, shown while paused at the very top. */}
        <div
          className="absolute bottom-20 left-0 right-0 z-20 flex flex-col items-center gap-2 transition-opacity duration-300"
          style={{ opacity: autoplay ? 0 : cueOut, pointerEvents: 'none' }}
        >
          <span className="text-[11px] text-muted uppercase tracking-[0.3em]">Scroll or click to play</span>
          <svg className="intro-bob w-4 h-4 text-accent" viewBox="0 0 24 24" fill="none" aria-hidden>
            <path d="M12 4v15m0 0l-6-6m6 6l6-6" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </div>
      </div>

      {/*
        Login panel, right side, wide screens only. It is a sibling of the
        stage rather than inside it, so clicking in it never pauses the intro.
      */}
      {showPanel && (
        <aside
          className="fixed top-1/2 -translate-y-1/2 right-10 xl:right-16 z-30 w-[24rem] panel-card intro-panel-in"
          style={{ padding: '2rem' }}
          aria-label="Log in"
        >
          <p className="text-accent text-xs font-semibold uppercase tracking-[0.25em] mb-2">Welcome back</p>
          <h2 className="font-head text-3xl text-fg mb-1">Log in</h2>
          <p className="text-muted text-sm mb-6">The tour keeps playing while you type.</p>
          <LoginForm
            idPrefix="intro-"
            onRegisterClick={markIntroSeen}
            onSuccess={() => {
              markIntroSeen();
              navigate('/dashboard', { replace: true });
            }}
          />
        </aside>
      )}

      {/* Skip button, fixed to the bottom of the screen for the whole intro. */}
      <div className="fixed bottom-0 left-0 right-0 z-40 flex justify-center pb-5 pt-10 bg-gradient-to-t from-canvas via-canvas/70 to-transparent pointer-events-none">
        <button
          type="button"
          onClick={finish}
          className="pointer-events-auto group flex items-center gap-2 px-5 py-2.5 rounded-full border border-line/20 bg-surface/70 backdrop-blur-sm text-sm text-muted hover:text-fg hover:border-line/40 transition-colors"
        >
          Skip intro
          <span className="hidden sm:inline text-[11px] text-muted/70 group-hover:text-muted">
            (Esc)
          </span>
          <svg className="w-4 h-4" viewBox="0 0 24 24" fill="none" aria-hidden>
            <path d="M5 12h14m0 0l-5-5m5 5l-5 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </button>
      </div>
    </div>
  );
};

// ------------------------------------------------------------------ no-motion version
/**
 * Shown when animations are switched off in Settings, or the operating system
 * asks for reduced motion. Same words, no scrolling required.
 */
const IntroStatic: React.FC<{ destination: string; onDone: () => void }> = ({ destination, onDone }) => (
  <div className="relative min-h-screen">
    <Background />
    <div className="relative z-10 max-w-3xl mx-auto px-6 py-16">
      <p className="text-accent text-sm font-semibold uppercase tracking-[0.25em] mb-3">MarketMag</p>
      <h1 className="font-head text-fg text-4xl sm:text-5xl leading-none mb-4">
        Stock market prediction
      </h1>
      <p className="text-muted mb-10 max-w-lg" style={{ fontWeight: 300 }}>
        Live market data and daily AI price forecasts, with the track record to go with them.
      </p>

      <div className="space-y-4">
        {SCENES.filter((s) => s.kind === 'feature').map((scene) => (
          <div key={scene.kicker} className="panel-card">
            <p className="text-accent text-xs font-semibold uppercase tracking-[0.2em] mb-2">
              {scene.kicker}
            </p>
            <h2 className="text-fg font-semibold text-lg mb-1.5">{scene.heading}</h2>
            <p className="text-sm text-muted leading-relaxed">{scene.body}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-col sm:flex-row gap-3 mt-10">
        <button type="button" onClick={onDone} className="btn-pill btn-pill-primary">
          {destination === '/dashboard' ? 'Open my dashboard' : 'Go to login'}
        </button>
        <Link to="/register" onClick={markIntroSeen} className="btn-pill btn-pill-secondary">
          Create an account
        </Link>
      </div>
    </div>
  </div>
);

export default Intro;

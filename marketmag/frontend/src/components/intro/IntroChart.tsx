import React, { useLayoutEffect, useRef } from 'react';

/**
 * The "rolling" visual behind the intro text: a stock chart that draws itself
 * as the page scrolls, then projects a dashed forecast with a confidence cone.
 *
 * Nothing here animates on its own. Every shape is positioned from the single
 * `progress` number (0 to 1) handed down by the Intro page, so the drawing is
 * always exactly as far along as the scrollbar is - including when you scroll
 * back up, which runs the whole thing in reverse for free.
 */

// ----------------------------------------------------------------- geometry
// One fixed coordinate space; the SVG scales it to fill whatever size it gets.
const VIEW_W = 1000;
const VIEW_H = 440;
const PLOT_BOTTOM = 392; // y of value 0
const PLOT_TOP = 56; // y of value 1
const PLOT_LEFT = 20;

/** A made-up but believable price series. Values are 0-1, not dollars. */
const HISTORY = [
  0.18, 0.22, 0.19, 0.27, 0.31, 0.26, 0.35, 0.33, 0.41, 0.38, 0.47, 0.52,
  0.46, 0.55, 0.61, 0.57, 0.66, 0.72, 0.68, 0.75, 0.81, 0.78, 0.86, 0.9,
];
/** The forecast. Its first value repeats the last real one so the two lines meet. */
const FORECAST = [0.9, 0.95, 0.98, 1.02];

const HISTORY_END_X = 680;
const FORECAST_END_X = 962;

/** Turn a 0-1 value into a y coordinate. */
const toY = (value: number) => PLOT_BOTTOM - value * (PLOT_BOTTOM - PLOT_TOP);

const historyPoints = HISTORY.map(
  (v, i): [number, number] => [
    PLOT_LEFT + (i / (HISTORY.length - 1)) * (HISTORY_END_X - PLOT_LEFT),
    toY(v),
  ],
);
const forecastPoints = FORECAST.map(
  (v, i): [number, number] => [
    HISTORY_END_X + (i / (FORECAST.length - 1)) * (FORECAST_END_X - HISTORY_END_X),
    toY(v),
  ],
);

/**
 * A smooth line through every point. Each segment is a cubic curve whose two
 * control points sit at the midpoint x, which flattens the line as it arrives
 * at and leaves each point - the usual "smoothed chart" look.
 */
function smoothPath(points: [number, number][]): string {
  let d = `M ${points[0][0]} ${points[0][1]}`;
  for (let i = 0; i < points.length - 1; i += 1) {
    const [x0, y0] = points[i];
    const [x1, y1] = points[i + 1];
    const midX = (x0 + x1) / 2;
    d += ` C ${midX} ${y0} ${midX} ${y1} ${x1} ${y1}`;
  }
  return d;
}

const HISTORY_D = smoothPath(historyPoints);
const FORECAST_D = smoothPath(forecastPoints);
/** The same line, closed along the bottom, for the soft gradient underneath it. */
const HISTORY_FILL_D = `${HISTORY_D} L ${HISTORY_END_X} ${PLOT_BOTTOM + 8} L ${PLOT_LEFT} ${PLOT_BOTTOM + 8} Z`;

/** The forecast's confidence range: widens the further out it guesses. */
const CONE_D = (() => {
  const spread = (i: number) => (i / (FORECAST.length - 1)) * 0.16;
  const upper = forecastPoints.map(([x], i) => `${x} ${toY(FORECAST[i] + spread(i))}`);
  const lower = forecastPoints
    .map(([x], i) => `${x} ${toY(FORECAST[i] - spread(i) * 1.2)}`)
    .reverse();
  return `M ${upper.join(' L ')} L ${lower.join(' L ')} Z`;
})();

/** Decorative volume bars, one under each history point. */
const BARS = historyPoints.map(([x], i) => ({
  x: x - 7,
  height: 16 + ((i * 37) % 11) * 4,
  // Point in the draw where this bar pops in, so they grow left to right.
  at: (i / (HISTORY.length - 1)) * 0.95,
}));

// ----------------------------------------------------------------- timing
// Which slice of the scroll each part of the drawing gets. The real line hands
// over to the forecast at exactly one moment (DRAW_HANDOVER) so the dot that
// rides the line never has to jump between the two.
/** How far the grid slides sideways across the whole scroll, in user units. */
const GRID_DRIFT = 48;
/** Grid lines run past the edges by this much, so the drift never bares an edge. */
const GRID_OVERHANG = GRID_DRIFT + 12;

const DRAW_HANDOVER = 0.7;
const FORECAST_DONE = 0.92;

const clamp01 = (v: number) => (v < 0 ? 0 : v > 1 ? 1 : v);
/** 0 before `from`, 1 after `to`, linear in between. */
const ramp = (p: number, from: number, to: number) => clamp01((p - from) / (to - from));

// ----------------------------------------------------------------- component
const IntroChart: React.FC<{ progress: number }> = ({ progress }) => {
  const historyRef = useRef<SVGPathElement>(null);
  const forecastRef = useRef<SVGPathElement>(null);
  const headRef = useRef<SVGGElement>(null);
  const fillClipRef = useRef<SVGRectElement>(null);
  const forecastClipRef = useRef<SVGRectElement>(null);

  const historyDraw = ramp(progress, 0, DRAW_HANDOVER);
  const forecastDraw = ramp(progress, DRAW_HANDOVER, FORECAST_DONE);
  const coneIn = ramp(progress, DRAW_HANDOVER + 0.02, 0.9);
  // Past the handover the real line is complete and the forecast is in progress.
  const forecasting = forecastDraw > 0;

  /**
   * Everything that has to sit *exactly* on the line is positioned here rather
   * than in the markup, because it needs the line's real length, and only the
   * browser knows that. Writing straight to the nodes (instead of into state)
   * keeps this to one React render per scroll frame.
   */
  useLayoutEffect(() => {
    const path = (forecasting ? forecastRef : historyRef).current;
    const head = headRef.current;
    if (!path || !head) return;

    const along = forecasting ? forecastDraw : historyDraw;
    const point = path.getPointAtLength(path.getTotalLength() * clamp01(along));

    // The glowing dot at the head of the line.
    head.setAttribute('transform', `translate(${point.x} ${point.y})`);

    // Two clip windows that follow the dot, so the gradient fill and the dashed
    // forecast are only ever visible behind the part of the line already drawn.
    fillClipRef.current?.setAttribute('width', String(forecasting ? HISTORY_END_X : point.x));
    forecastClipRef.current?.setAttribute(
      'width',
      String(forecasting ? Math.max(0, point.x - HISTORY_END_X) + 2 : 0),
    );
  }, [forecasting, historyDraw, forecastDraw]);

  return (
    // preserveAspectRatio "meet" scales the drawing to fit inside the stage,
    // centred. "slice" would fill the stage edge to edge but crop the sides -
    // and the sides are where the story is, since the forecast sits far right.
    <svg
      viewBox={`0 0 ${VIEW_W} ${VIEW_H}`}
      preserveAspectRatio="xMidYMid meet"
      className="absolute inset-0 w-full h-full"
      aria-hidden
    >
      <defs>
        <linearGradient id="intro-under" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="rgb(var(--c-accent))" stopOpacity="0.28" />
          <stop offset="100%" stopColor="rgb(var(--c-accent))" stopOpacity="0" />
        </linearGradient>
        {/* Widths are set by the layout effect above; 0 means "nothing yet". */}
        <clipPath id="intro-clip-fill">
          <rect ref={fillClipRef} x="0" y="0" width="0" height={VIEW_H} />
        </clipPath>
        <clipPath id="intro-clip-forecast">
          <rect ref={forecastClipRef} x={HISTORY_END_X} y="0" width="0" height={VIEW_H} />
        </clipPath>
      </defs>

      {/* Grid, drifting sideways as you scroll for a touch of parallax. */}
      <g
        stroke="rgb(var(--c-line) / 0.07)"
        strokeWidth="1"
        style={{ transform: `translateX(${-progress * GRID_DRIFT}px)` }}
      >
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <line key={`h${v}`} x1={-GRID_OVERHANG} x2={VIEW_W + GRID_OVERHANG} y1={toY(v)} y2={toY(v)} />
        ))}
        {Array.from({ length: 15 }, (_, i) => ((i - 1) * VIEW_W) / 12).map((x) => (
          <line key={`v${x}`} x1={x} x2={x} y1={PLOT_TOP - 24} y2={PLOT_BOTTOM} />
        ))}
      </g>

      {/* Volume bars: each one grows as the line sweeps past it. */}
      <g fill="rgb(var(--c-accent) / 0.22)">
        {BARS.map((bar) => {
          const grown = ramp(historyDraw, bar.at - 0.04, bar.at + 0.06);
          if (grown <= 0) return null;
          const height = bar.height * grown;
          return (
            <rect key={bar.x} x={bar.x} width="14" y={PLOT_BOTTOM - height} height={height} rx="2" />
          );
        })}
      </g>

      {/* Soft fill under the real line, revealed up to the head of the line. */}
      <g clipPath="url(#intro-clip-fill)">
        <path d={HISTORY_FILL_D} fill="url(#intro-under)" />
      </g>

      {/* The confidence cone, fanning open as the forecast is drawn. */}
      <path
        d={CONE_D}
        fill="rgb(var(--c-accent) / 0.16)"
        stroke="rgb(var(--c-accent) / 0.3)"
        strokeWidth="1"
        clipPath="url(#intro-clip-forecast)"
        style={{
          opacity: coneIn,
          transform: `scaleY(${0.7 + coneIn * 0.3})`,
          transformOrigin: `${HISTORY_END_X}px ${toY(FORECAST[0])}px`,
        }}
      />

      {/*
        The drawing trick: pathLength={1} relabels the line's own length as 1,
        so a dash of 1 covers the whole thing and the dash offset is simply
        "how much is still hidden". 1 = invisible, 0 = fully drawn.
      */}
      <path
        ref={historyRef}
        d={HISTORY_D}
        fill="none"
        stroke="rgb(var(--c-accent))"
        strokeWidth="3.5"
        strokeLinecap="round"
        pathLength={1}
        strokeDasharray={1}
        strokeDashoffset={1 - historyDraw}
      />

      {/* The forecast is already dashed, so it is revealed with a clip instead. */}
      <path
        ref={forecastRef}
        d={FORECAST_D}
        fill="none"
        stroke="rgb(var(--c-fg) / 0.75)"
        strokeWidth="3"
        strokeLinecap="round"
        strokeDasharray="10 9"
        clipPath="url(#intro-clip-forecast)"
      />

      {/* Head of the line: a pulsing ring plus a solid dot. */}
      <g ref={headRef} style={{ opacity: historyDraw > 0.02 ? 1 : 0 }}>
        <circle className="intro-ring" cx="0" cy="0" r="9" fill="rgb(var(--c-accent) / 0.45)" />
        <circle cx="0" cy="0" r="6" fill="rgb(var(--c-accent))" stroke="rgb(var(--c-bg))" strokeWidth="2" />
      </g>
    </svg>
  );
};

export default IntroChart;

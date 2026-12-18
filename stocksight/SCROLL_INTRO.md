# The Scroll Intro — How It Works

A guide to the scroll-driven welcome animation: what it does, how it's built, and
how to change it.

---

## 1. What it does

When someone opens the app for the very first time, they don't land on the home
page. They land on a full-screen animation at `/intro`.

As they scroll:

1. **A stock chart draws itself** across the screen, left to right, with a glowing
   dot riding the head of the line and volume bars growing underneath it.
2. **Six "scenes" of text fade through**, one per screen of scrolling — the title,
   four things the app does, then a closing scene.
3. Near the end, the solid line hands over to a **dashed forecast** with a
   widening **confidence cone** — a visual pun on what the app actually does.
4. When they hit the bottom, a short "Taking you to login" bar fills and the app
   **navigates to `/login`** on its own.

At any point they can **click "Skip intro"** at the bottom of the screen (or press
**Esc**) to jump straight to the login page.

It plays **once each time the app is opened**, and again **after logging out**.
Reloading the page doesn't replay it. There's also a **"Watch again"** button in
Settings → Appearance.

---

## 2. The one big idea

This is the thing to understand. Everything else is detail.

> **Scrolling doesn't move anything. It just changes one number.**

The page is built from two pieces that are siblings, not nested:

```
┌─ /intro ────────────────────────────────┐
│                                         │
│  ┌─ THE TRACK ─────────────────────┐    │   An empty <div>, 7 screens tall.
│  │                                 │    │   You never see it. Its only job is
│  │  (completely empty, 700vh tall) │    │   to make the page scrollable.
│  │                                 │    │
│  └─────────────────────────────────┘    │
│                                         │
│  ┌─ THE STAGE ─────────────────────┐    │   position: fixed, covers the screen.
│  │                                 │    │   Never moves, never scrolls.
│  │   chart + text + buttons        │    │   Everything you see is in here.
│  │                                 │    │
│  └─────────────────────────────────┘    │
└─────────────────────────────────────────┘
```

Because the stage is `fixed`, scrolling the page doesn't move it one pixel. What
scrolling *does* is change how far down the invisible track you are — and that
gets measured as a single number called **`progress`**:

- `progress = 0` → top of the track, nothing scrolled
- `progress = 0.5` → halfway down
- `progress = 1` → bottom of the track

Then every single moving thing on screen is just a **formula based on
`progress`**. Scene 3's opacity is a formula. The chart line's length is a
formula. The grid's sideways drift is a formula.

**Why this approach is nice:** because nothing is "playing," scrolling *backwards*
runs the whole animation in reverse automatically. You get that for free. There
are no timers to rewind, no animation states to keep in sync, and the animation
can never get out of step with the scrollbar — it *is* the scrollbar.

---

## 3. The files

| File | Lines | What it does |
|---|---|---|
| [src/hooks/useScrollProgress.ts](frontend/src/hooks/useScrollProgress.ts) | 46 | Turns scroll position into the `progress` number |
| [src/pages/Intro.tsx](frontend/src/pages/Intro.tsx) | 392 | The page: the scenes, the text, skip button, ending |
| [src/components/intro/IntroChart.tsx](frontend/src/components/intro/IntroChart.tsx) | 250 | The self-drawing chart behind the text |
| [src/lib/intro.ts](frontend/src/lib/intro.ts) | 43 | Remembers "already seen" for the current visit |

And these existing files were edited:

| File | Change |
|---|---|
| [src/App.tsx](frontend/src/App.tsx) | Added the `/intro` route and the first-visit gate on `/` |
| [src/index.css](frontend/src/index.css) | Three looping CSS animations (the pulsing dot, the scroll arrow, the countdown bar) |
| [src/pages/Settings.tsx](frontend/src/pages/Settings.tsx) | A "Watch again" button under Appearance |
| [src/context/AuthContext.tsx](frontend/src/context/AuthContext.tsx) | `logout()` clears the seen flag so the intro replays |

No new dependencies. No animation library. It's plain React, SVG and CSS.

---

## 4. Measuring the scroll — `useScrollProgress.ts`

This hook is the engine. You hand it a ref to an element and it tells you how far
the page has scrolled through that element, as 0 to 1.

The maths is two lines:

```ts
const travel = el.offsetHeight - window.innerHeight;   // how far it CAN scroll
const scrolled = -el.getBoundingClientRect().top;      // how far it HAS scrolled
const next = scrolled / travel;
```

**`getBoundingClientRect().top`** is the distance from the top of the viewport to
the top of the element. At the very top of the page that's `0`. Scroll down 300px
and it becomes `-300`. So negating it gives "pixels scrolled," which is why
there's a minus sign.

**`travel`** is the element's height minus one screen. A 7-screen-tall element can
only scroll 6 screens' worth before its bottom reaches the bottom of the viewport.
That's the distance that maps onto 0 → 1.

### The performance bit

Scroll events fire *far* faster than the screen refreshes — a fast flick can
produce hundreds per second. Re-rendering React on each one would stutter. So the
hook throttles to one measurement per animation frame:

```ts
const schedule = () => {
  if (!frame) frame = window.requestAnimationFrame(measure);
};
```

The `if (!frame)` is the whole trick. When a scroll event arrives it books a
measurement for the next frame and records the booking in `frame`. Any further
scroll events that arrive before that frame see `frame` is already set and do
nothing. `measure()` clears `frame` back to `0` when it runs. Net result: **at most
60 updates per second**, no matter how hard you scroll.

The value is also rounded to 3 decimals, so sub-pixel jitter doesn't trigger
pointless re-renders.

---

## 5. How a scene knows when it's on screen

In [Intro.tsx](frontend/src/pages/Intro.tsx) there are 6 scenes in a `SCENES`
array. Each one gets an equal slice of the scroll:

```ts
const SCENE_COUNT = SCENES.length;          // 6
const SPAN = 1 / SCENE_COUNT;               // 0.1667 — one scene's share
const TRACK_VIEWPORTS = SCENE_COUNT + 1;    // 7 screens tall
```

Scene `i` is meant to be dead-centre at `progress = i / SCENE_COUNT`:

| Scene | Content | Centred at |
|---|---|---|
| 0 | Title | 0.000 |
| 1 | Live market data | 0.167 |
| 2 | Daily AI forecasts | 0.333 |
| 3 | Honest track record | 0.500 |
| 4 | Make it yours | 0.667 |
| 5 | Finale + button | 0.833 |

Then the key line — **`phase`**:

```ts
let phase = (progress - at) / SPAN;
```

This re-expresses "where are we?" from the scene's own point of view:

- `phase = -1` → one full scene *below*, hasn't arrived yet
- `phase =  0` → perfectly centred
- `phase = +1` → one full scene *above*, already gone

**Worked example.** Scene 2 is centred at `0.333`. Say `progress = 0.29`:

```
phase = (0.29 - 0.333) / 0.1667 = -0.26
```

Slightly negative — scene 2 is just below centre, on its way in. From that one
number everything else follows:

```ts
const away = Math.abs(phase);                   // 0.26 — distance from centre
if (away >= 1) return null;                     // off screen? don't render at all
const opacity = clamp01(1 - away * 1.35);       // 0.65 — fading in
const shift = (depth) => `translateY(${-phase * depth}px)`;
```

`opacity` fades to zero by `away = 0.74` rather than `1.0` (that's what the
`1.35` multiplier does). This matters: it means a scene is **fully invisible
before the next one starts appearing**, so you never see two headlines ghosted
over each other.

### The hold zone (reading time)

On its own, `phase` keeps changing the whole time you scroll, so text would never
sit still. Two constants in `Intro.tsx` fix that:

```ts
const SCREENS_PER_SCENE = 1.6;  // screens of scrolling per scene (track is taller)
const HOLD = 0.3;               // part of each slice where text is frozen
```

```ts
const raw = Math.abs(phase);
phase = raw <= HOLD ? 0 : (Math.sign(phase) * (raw - HOLD)) / (0.5 - HOLD);
```

While `raw` is within `HOLD` of centre, `phase` is forced to `0` — the scene is
treated as perfectly centred, so it doesn't move or fade. Outside that it moves
and fades, reaching invisible exactly halfway to the next scene, where the next
one starts fading in. So per scene: **60% held still, 20% fading out, and the
next 20% belongs to the next scene fading in** — never two at once.

Want more reading time? Raise `SCREENS_PER_SCENE` (more scrolling per scene) or
`HOLD` (bigger frozen zone, quicker fades). Keep `HOLD` below `0.5`.

> Note: with the hold zone, the opacity formula is now just `1 - away`. The
> `1.35` multiplier mentioned above was from the first version.

### The parallax

`shift(depth)` is what gives the text its sense of depth. Each line gets a
different `depth` value:

```tsx
<p  style={{ transform: shift(30) }}>   {/* kicker  — moves least */}
<h2 style={{ transform: shift(55) }}>   {/* heading */}
<p  style={{ transform: shift(80) }}>   {/* body    */}
<ul style={{ transform: shift(105) }}>  {/* chips   — moves most */}
```

They all slide the same *direction* but different *distances*, which reads as the
lines arriving one after another rather than as one solid block. The negative
sign (`-phase * depth`) means a scene starts *below* centre and travels upward as
you scroll down — matching the direction of your scroll.

The chips get one extra touch: each chip's opacity uses `away * (1.6 + j * 0.45)`
where `j` is its position in the row, so they pop in left to right.

### Two special cases

```ts
if (i === SCENE_COUNT - 1) phase = Math.min(0, phase);
```

The last scene would normally fade out again as you keep scrolling past its
centre. Clamping `phase` to a maximum of `0` pins it at full opacity once you
arrive. That's why the track is **7** screens for **6** scenes — the spare screen
at the end gives the finale room to sit there, fully visible, while you finish
scrolling.

The first scene needs no clamp: it's centred at `progress = 0`, so it's already
at full opacity the instant the page loads. Nothing to fade in from.

---

## 6. How the chart draws itself — `IntroChart.tsx`

The chart takes exactly one prop — `progress` — and derives everything from it.

### The shape of the line

The price series is a hardcoded array of 24 numbers between 0 and 1 (not dollars
— just shape). `toY()` converts a value into an SVG y coordinate, and
`smoothPath()` turns the points into a curved path string.

`smoothPath` is worth a look because it's a classic:

```ts
const midX = (x0 + x1) / 2;
d += ` C ${midX} ${y0} ${midX} ${y1} ${x1} ${y1}`;
```

For each pair of points it draws a cubic Bézier curve whose two control points
both sit at the **horizontal midpoint** — one at the starting height, one at the
ending height. That flattens the curve as it arrives at and leaves each data
point, giving the smooth S-shaped "chart line" look instead of hard corners. All
of this is computed once at module load, since the shape never changes.

### The drawing trick

This is the neatest part. To make a line appear to draw itself:

```tsx
<path
  pathLength={1}
  strokeDasharray={1}
  strokeDashoffset={1 - historyDraw}
/>
```

`pathLength={1}` tells SVG: *"however long this line really is, call it 1."* All
dash measurements are now in that unit. So a dash of `1` is exactly one
line-length long — the whole line is a single dash, followed by an equally long
gap.

`strokeDashoffset` then slides that dash pattern along the line:

- offset `1` → the dash is pushed entirely off; you're looking at the gap. **Invisible.**
- offset `0.5` → half the line is dash. **Half drawn.**
- offset `0` → the dash starts exactly at the start. **Fully drawn.**

So `strokeDashoffset = 1 - historyDraw` is literally "how much is still hidden."
No JavaScript measuring, no hardcoded path lengths — it works for any path shape.

### The timeline

The chart splits the scroll into phases using a little helper:

```ts
const ramp = (p, from, to) => clamp01((p - from) / (to - from));
```

`ramp` is "0 before `from`, 1 after `to`, straight line in between." It's used
everywhere:

```ts
const historyDraw  = ramp(progress, 0, 0.7);      // solid line draws over the first 70%
const forecastDraw = ramp(progress, 0.7, 0.92);   // dashed forecast takes over
const coneIn       = ramp(progress, 0.72, 0.9);   // confidence cone fans open
```

The handover at `0.7` is deliberate and shared: **the moment the solid line
finishes is the exact moment the forecast starts.** That matters because of the
dot — see below.

### The dot on the head of the line

The glowing dot has to sit exactly on the line, which means knowing the line's
real coordinates. Only the browser knows those, so this part is imperative:

```ts
useLayoutEffect(() => {
  const path = (forecasting ? forecastRef : historyRef).current;
  const along = forecasting ? forecastDraw : historyDraw;
  const point = path.getPointAtLength(path.getTotalLength() * along);
  head.setAttribute('transform', `translate(${point.x} ${point.y})`);
  ...
});
```

`getPointAtLength()` asks the browser "where is the point 60% of the way along
this path?" and gets back real x/y coordinates.

Three deliberate choices here:

- **`useLayoutEffect`, not `useEffect`** — layout effects run *before* the browser
  paints, so the dot is already in position on the frame it appears. A plain
  `useEffect` would leave it one frame behind, which shows up as the dot lagging
  the line during fast scrolls.
- **`setAttribute`, not React state** — writing straight to the DOM node means no
  second render. If this went through `useState`, every scroll frame would cause
  React to render twice instead of once.
- **Why the shared handover point matters** — when the dot switches from the solid
  line to the forecast line, it's at 100% of the solid line and 0% of the
  forecast. Those are the *same point in space* (the forecast's first value
  deliberately repeats the last real value, so the lines meet). The dot glides
  through the switch with no visible jump. An earlier version had the forecast
  start drawing at 0.62 while the solid line was still going, which put the two
  at different places — the dot teleported forward about 135 units of the
  chart's 1000-unit width at that moment.

The same effect also sets the width of two **clip rectangles**, which is how the
gradient fill under the line and the dashed forecast get revealed. They're
clipped to the dot's actual x position, so the fill can never run ahead of the
line head. (Doing that declaratively, from `progress` alone, would have drifted:
a wiggly line's *length* grows faster than its *width*, so a fill revealed
linearly by x would creep ahead of a line drawn by length.)

### Why `preserveAspectRatio="meet"`

The chart is one fixed 1000×440 coordinate space scaled to fill the screen.
`"meet"` scales it to fit *inside* the stage, centred. The tempting alternative,
`"slice"`, fills the screen edge to edge but crops the sides — and on a 16:9
monitor it would crop roughly 110 units off each side, cutting off both the start
of the line and the forecast at the far right. The sides are where the story is,
so `"meet"` it is.

---

## 7. When it plays — `lib/intro.ts`

Three tiny functions over one **`sessionStorage`** key:

```ts
hasSeenIntro()   // has it played during this visit?
markIntroSeen()  // remember that it has
forgetIntro()    // used on logout and by the "Watch again" button
```

**Why `sessionStorage`:** it's like `localStorage`, but the browser wipes it when
the app/tab is closed. It *does* survive a page reload. That gives exactly the
behaviour wanted: once per launch, not on every refresh. (The first version used
`localStorage`, which never clears — so the intro played once *ever*.)

**Logout** — in [AuthContext.tsx](frontend/src/context/AuthContext.tsx), `logout()`
calls `forgetIntro()`. The logout buttons then navigate to `/`, the gate sees no
flag, and the intro plays again.

The gate lives in [App.tsx](frontend/src/App.tsx):

```tsx
function HomeOrIntro() {
  return hasSeenIntro() ? <Home /> : <Navigate to="/intro" replace />;
}
```

That component is what `/` renders. It checks the flag on **every render** (not
just once), so logging out and landing back on `/` is picked up. `replace` on the
redirect stops the back button bouncing between home and the intro.

The flag is set as soon as the intro mounts, so skipping or bailing halfway both
count as "played" for this visit. There's also an in-memory `seenThisSession`
fallback for when storage is blocked.

---

## 8. Getting out: skip, Esc, and the ending

**The skip button** is `position: fixed` at the bottom of the screen, so it's
there for the whole intro. The wrapper has `pointer-events-none` with
`pointer-events-auto` on the button itself — that way the gradient fade behind it
doesn't swallow clicks or block scrolling.

**Esc does the same thing**, via a `keydown` listener on `window`.

**Reaching the bottom** triggers the hand-off:

```tsx
const atEnd = !motionOff && progress >= 0.995;

useEffect(() => {
  if (!atEnd) return;
  const timer = window.setTimeout(finish, 1300);
  return () => window.clearTimeout(timer);   // scrolling back up cancels it
}, [atEnd, finish]);
```

The 1300ms pause is so it doesn't feel like it yanked the page out from under
them — the "Taking you to login" bar fills during it, so the navigation is
announced rather than sprung. And because the effect depends on the *boolean*
`atEnd` rather than on `progress` itself, scrolling back up tears the effect down
and the cleanup cancels the timer. Change your mind and nothing happens.

> If you change `1300`, change the `intro-countdown` animation duration in
> `index.css` to match, or the bar will finish out of step with the navigation.

All three exits run the same `finish()`, which marks the intro seen and navigates
to `destination`. `destination` is `/login` normally — but `/dashboard` if
someone's already logged in, since sending a logged-in user to a login form would
be silly.

---

## 8b. Autoplay (and click to pause)

The intro **starts playing by itself** as soon as it opens
(`useState(!motionOff)`). It doesn't play a separate animation: a loop moves
the real page scroll position forward a little every frame, so `progress`
changes exactly as if the user were scrolling, and every animation follows.

```ts
const speed = (window.innerHeight * SCREENS_PER_SCENE) / SECONDS_PER_SCENE;
pos += (speed * elapsedMs) / 1000;
window.scrollTo({ top: pos, behavior: 'instant' });
```

- `SECONDS_PER_SCENE` (4.5) sets the pace. Raise it for a slower tour.
- `behavior: 'instant'` matters: the site sets `scroll-behavior: smooth`,
  which would try to animate each tiny step and fight the loop.
- Clicking the screen pauses; clicking again resumes. Using the mouse wheel,
  touching the screen or pressing a key also stops it, so the user always gets
  control back. **Keys typed in the login form don't count** (`inForm()`), so
  the tour keeps playing while someone types their email and password.
- When it reaches the bottom it stops.

## 8c. The login panel beside the intro

On screens at least 1024px wide (`WIDE_QUERY`, Tailwind's `lg`), a login card
sits fixed on the right, next to the scene text. It uses the same
`components/LoginForm.tsx` as the Login page, so there is only one copy of the
form logic.

- It is a **sibling of the stage**, not inside it, so clicking in it never
  pauses the intro.
- The scene text gets extra right padding (`lg:pr-[30rem]`) so it never runs
  under the card.
- The scene dots moved to the left edge to make room.
- Logging in from the panel marks the intro as seen and goes to `/dashboard`.
- Because the user can log in right there, reaching the end of the intro
  **does not** auto-redirect to `/login` when the panel is showing; the finale
  text points them to the form instead.
- On narrow screens (phones) there's no room, so the panel is hidden and the
  old behaviour applies: the finale has a "Go to login" button and the end of
  the intro hands over to `/login`.
- If someone is already logged in, the panel is hidden too.

## 9. Accessibility

Animation like this can cause genuine discomfort (motion sickness, vestibular
problems), so there's a complete escape hatch:

```tsx
const motionOff = !prefs.animations || systemReduced;
if (motionOff) return <IntroStatic ... />;
```

It honours **both** your app's existing Animations toggle in Settings **and** the
operating system's "reduce motion" accessibility setting. When either is on,
`IntroStatic` renders instead: the same words as plain cards in a normal
scrollable page, no scroll-jacking, with a Continue button. Not a degraded
version — just a calm one.

Other bits:

- Scenes that are faded out get `aria-hidden` and `pointerEvents: 'none'`, so a
  screen reader doesn't read all six at once and you can't tab into an invisible
  button.
- The invisible track gets `aria-hidden` — it's a spacer with no meaning.
- The chart is `aria-hidden` too; it's decoration, and the text says everything
  it says.
- The scene dots on the right are real `<button>`s in a labelled `<nav>`, so they
  work with a keyboard. Clicking one scrolls to that scene:
  `window.scrollTo({ top: i * window.innerHeight })` — which works out exactly
  right, since scene `i` is centred at `i / SCENE_COUNT` of a track whose total
  travel is `SCENE_COUNT` screens.

---

## 10. Two gotchas worth knowing

**Why `fixed` and not `sticky`.** The textbook way to build this is
`position: sticky` on the stage inside the track. I started there. The problem is
that your `index.css` sets `overflow-x: hidden` on `<body>`, and per CSS spec that
forces the computed `overflow-y` to `auto`, turning `<body>` into a scroll
container. Sticky positioning inside that is unreliable in Chrome and Safari —
it's a well-known trap. `fixed` sidesteps it entirely and is arguably a better
fit here anyway, since the stage is meant to cover the screen for the whole
intro. (A `fixed` element isn't scrollable itself, so wheel and touch scrolling
pass straight through to the page.)

**Browsers restore scroll position on reload.** Refresh halfway through and you'd
reappear halfway through, which looks broken. So the intro sets
`history.scrollRestoration = 'manual'` on mount, jumps to the top, and politely
puts the setting back on unmount.

---

## 11. How to change things

### Edit the words

The `SCENES` array at the top of [Intro.tsx](frontend/src/pages/Intro.tsx) is all
the copy. Each entry:

```ts
{
  kind: 'feature',                       // 'title' | 'feature' | 'finale'
  kicker: '02 — Daily AI forecasts',     // small accent-coloured line
  heading: 'A forecast after every close',
  body: 'When the bell rings, the models retrain...',
  points: ['30+ stocks', '1 and 5 day horizons', 'Confidence ranges'],
}
```

`\n` in a `heading` becomes a line break (the element has `whitespace-pre-line`).

### Add or remove a scene

Just add or delete an entry in `SCENES`. **Everything adjusts automatically** —
the track gets taller, the slices get narrower, a dot appears in the rail. That's
the point of deriving `SCENE_COUNT`, `SPAN` and `TRACK_VIEWPORTS` from the array
rather than hardcoding them.

Two constraints: keep exactly one `finale` and keep it last (the "don't fade out"
clamp is applied to the last entry), and give each scene a unique `kicker`, since
that's used as the React key.

### Make it faster or slower to scroll through

`TRACK_VIEWPORTS` controls the total scroll distance. It's `SCENE_COUNT + 1` right
now. Make it `SCENE_COUNT + 2` for a more leisurely pace with a longer pause on
the finale, or multiply for something much longer. Fewer scenes is the blunter
way to shorten it.

### Retune the fades

In the scene loop, `opacity = clamp01(1 - away * 1.35)`. Raise `1.35` for snappier,
more abrupt cuts between scenes; lower it toward `1.0` for longer cross-fades
(but go too low and two scenes will be visible at once). The `shift(30/55/80/105)`
values control how far each line travels — bigger numbers, more dramatic
parallax.

### Change the chart

In [IntroChart.tsx](frontend/src/components/intro/IntroChart.tsx): `HISTORY` is the
price shape, `FORECAST` is the projection. **Keep `FORECAST[0]` equal to the last
value of `HISTORY`** or the two lines won't meet and the dot will jump at the
handover. `DRAW_HANDOVER` (0.7) moves the point where solid becomes dashed.

Everything uses your theme's CSS variables (`--c-accent`, `--c-fg`, `--c-bg`), so
the chart already follows whatever accent colour and light/dark mode the user has
picked. Nothing to do there.

### Send them somewhere other than login

The `destination` variable near the top of the `Intro` component. All three exits
(skip, Esc, scroll to the end) go through it.

---

## 12. Testing it

The intro only shows once, which makes it mildly annoying to iterate on. Options:

1. **Just visit `/intro` directly** — `http://localhost:5173/intro`. The route
   always renders, regardless of the seen flag. This is the easy one.
2. **Settings → Appearance → Welcome intro → "Watch again"**.
3. **Close and reopen the app**, or **log out** — both replay it.
4. **Clear the flag by hand** in the browser console, then reload `/`:
   ```js
   sessionStorage.removeItem('marketmag:intro-seen');
   ```

Things worth checking by eye: scrolling **back up** (should run cleanly in
reverse), a **narrow window** (the chart band gets short — text should still be
readable), **Settings → Animations off** (should get the static version, with no
scroll-jacking), and the **dot at the 0.7 handover** (should glide, not jump).

---

## 13. Performance notes

The whole animation is one number flowing into inline styles, which keeps it
cheap:

- **One React render per animation frame, maximum** — enforced by the
  `requestAnimationFrame` gate in the hook.
- **Off-screen scenes return `null`.** At any moment at most two of the six scenes
  exist in the DOM.
- **The dot writes straight to the DOM** instead of through state, so it doesn't
  cause a second render per frame.
- **Animated properties are `opacity` and `transform` only.** Both are composited
  by the GPU and don't trigger layout or repaint. Animating `top` or `height`
  instead would force a layout recalculation every frame and visibly stutter.
- **Path geometry is computed once** at module load, not per render.

The one deliberate cost is `getPointAtLength` / `getTotalLength` in the layout
effect — those force the browser to measure the path. It's two path measurements
per frame, which is comfortably affordable, and the alternatives were all worse.

---

## 14. Known limitation

On a tall narrow phone, `preserveAspectRatio="meet"` scales the 1000×440 chart to
fit the width, so it ends up as a fairly short horizontal band in the middle of
the screen with the text over it. It reads fine — the chart is background — but
it's less striking than on a wide monitor. If that bothers you, the fix is a
second, more vertical `viewBox` swapped in under a width media query.

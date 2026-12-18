# 3 · Negative Space (hyperbolic)

**What it is:** an Asteroids-style game played on a **hyperbolic plane**, a surface with constant negative curvature, shown through the **Poincaré disk**.

**Purpose:** an experiment in non-Euclidean geometry. The curved space is real math, not a visual trick: every ship, bullet and rock moves along true hyperbolic straight lines (geodesics).

## The idea
- **The whole infinite plane fits inside the circle.** You're always at the center. Things shrink toward the rim because the rim is infinitely far away.
- **Straight lines look like arcs.** Bullets and rocks travel on arcs that meet the rim at right angles.
- **The arena wraps around like a two-holed donut.** Classic Asteroids wraps a rectangle into a donut shape. Here the arena is an octagon with opposite sides glued together (the *Bolza surface*, genus 2). Glued edges share a color, and a surface map in the corner shows which "gate" you just crossed.
- **You can see yourself.** Every object appears once in every octagon of the tiling. Your nearest copy is about 3.06 units away, which is once around a hole.

## Features
- Rocks in three sizes, two kinds of saucers, warp jumps and sectors that get harder
- Toggle between the **Poincaré** and **Klein** disk views (V)
- Aim line showing your shot's path (L), zoom, ship-locked camera (C)
- A built-in explainer of the geometry (H)
- Synthesized sound, saved high score and settings

## Run it
Open `index.html` in a browser.

## Controls
| Key | Action |
|---|---|
| ← → / A D | Rotate |
| ↑ / W | Thrust |
| Space | Fire |
| Shift / ↓ | Warp jump |
| V | Switch Poincaré / Klein view |
| C | Lock camera to ship |
| L | Aim line on/off |
| G | Grid on/off |
| + / − / mouse wheel | Zoom |
| H | How the geometry works |
| P / M / F | Pause / mute / fullscreen |
| B | Debug readout |

## How it works (for the curious)
- Positions live on the **hyperboloid model** (x² + y² − t² = −1). Each object is a 3×3 Lorentz matrix, and motion is a hyperbolic "boost".
- Screen-wrap means moving an object back into the octagon using the surface's 8 side-pairing translations.
- Collisions use true surface distance, so you can hit something through a gate.

## Built with
HTML, CSS, JavaScript, Canvas 2D, Web Audio API.

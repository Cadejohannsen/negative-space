# 2 · VOIDSHARD (detailed)

**What it is:** a full-featured Asteroids-style game in one HTML file (~2,500 lines). Tagline: *"Break the void. Survive the swarm."*

**Purpose:** the "complete game" version. It takes the simple version's mechanics and adds enemies, progression, menus, saved accounts and polish.

## Features
- **Enemy saucers** that hunt and shoot at you
- **Power-ups** and **shields**
- **Waves** that ramp up in difficulty
- **Pilot accounts:** sign in or create an account. Accounts are stored only in this browser, with passwords salted and hashed (PBKDF2)
- **High-score leaderboard:** all pilots, or just your own scores
- **Settings:** volume, glow intensity, neon or classic white-vector color theme, screen shake, starfield
- **Gamepad support**
- Particle effects and synthesized sound

## Run it
Open `index.html` in a browser.

## Controls
| Input | Action |
|---|---|
| ← → / A D | Rotate |
| ↑ / W | Thrust |
| Space | Fire |
| Shift / H | Hyperspace |
| P / Esc | Pause |
| M | Mute |
| Gamepad | Stick to steer, A fire, B hyperspace, Start pause |

## Built with
HTML, CSS, JavaScript, Canvas 2D, Web Audio API, Web Crypto (password hashing), localStorage (accounts and scores).

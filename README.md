# Cade's Projects

This repo holds **three Asteroids-style arcade games**, **StockSight (MarketMag)**, a full-stack stock prediction web app, and a **presentation on vibe coding** that uses two of the games as its case study. Each folder has its own README explaining what it is, why it exists, and how to run it.

## What's in here

| Folder | What it is | Purpose | Run it |
|---|---|---|---|
| [`asteroids-games/`](asteroids-games/) | Three versions of a space rock-shooter, from simple to advanced | A progression showing the same game idea built at three levels of complexity | Open any game's `index.html` in a browser |
| ↳ [`1-shard-drift-simple/`](asteroids-games/1-shard-drift-simple/) | **Shard Drift**: a compact, classic version (~420 lines) | The starting point: core mechanics only | `index.html` |
| ↳ [`2-voidshard-detailed/`](asteroids-games/2-voidshard-detailed/) | **VOIDSHARD**: a feature-rich version with saucers, power-ups, accounts, leaderboards and settings (~2,500 lines) | The "full game" version, polished and expanded | `index.html` |
| ↳ [`3-negative-space-hyperbolic/`](asteroids-games/3-negative-space-hyperbolic/) | **Negative Space**: the game played on a curved, hyperbolic surface | An experiment in non-Euclidean geometry: real hyperbolic math, not a visual effect | `index.html` |
| [`stocksight/`](stocksight/) | **MarketMag**: AI stock prediction app (Python FastAPI backend + React frontend) | Shows live market data and publishes daily AI price forecasts. For education only, not financial advice | Double-click `stocksight/START_HERE.bat` |
| [`vibe-coding-presentation/`](vibe-coding-presentation/) | **Vibe Coding: Let AI Write Your Prompts**, a slide deck (web, PowerPoint and PDF) | Teaches a method for getting better results from AI coding tools, using Shard Drift (hand-written prompt) vs VOIDSHARD (AI-written prompts) as the experiment | Open `index.html`, or the `.pptx` / `.pdf` |

## Quick start

- **Games:** no install needed. Download the repo (green **Code** button → **Download ZIP**) and double-click any `index.html`.
- **StockSight:** needs [Python 3.11 or 3.12](https://python.org) and [Node.js](https://nodejs.org). On Windows, double-click `stocksight/START_HERE.bat`; it installs everything and opens the app at http://localhost:5173. See [`stocksight/README.md`](stocksight/README.md) for details.

## Tech at a glance

| Project | Built with |
|---|---|
| Asteroids games | Plain HTML, CSS and JavaScript, Canvas 2D, Web Audio. No frameworks, no build step |
| StockSight | Python (FastAPI, scikit-learn, yfinance, SQLite) + TypeScript (React, Vite, Tailwind) |

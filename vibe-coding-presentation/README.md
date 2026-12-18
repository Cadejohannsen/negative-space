# Vibe Coding: Let AI Write Your Prompts

**What it is:** a presentation on *vibe coding*, building software by describing what you want to an AI. Its main point is that the prompt is the bottleneck, so you should let the AI help write the prompt too.

**Purpose:** it shows a real experiment. The same game idea was built twice: once from a prompt written by hand, and once from prompts the AI wrote. It compares the results and gives a step-by-step method you can use yourself.

## What's covered
1. **The prompt is the bottleneck:** why the AI is often your best prompt writer
2. **The loop:** have the AI interview you → turn the answers into a build prompt → have the AI critique it → split the work into small prompts → let the AI write your bug reports → save what works in a rules file
3. **Which one when:** picking the right technique, and why you still own the result
4. **One game, two ways:** the side-by-side experiment
   - **Game A: Shard Drift**, from a prompt written by hand → [`../asteroids-games/1-shard-drift-simple/`](../asteroids-games/1-shard-drift-simple/)
   - **Game B: VOIDSHARD**, from prompts the AI wrote, split up and refined with a rules file → [`../asteroids-games/2-voidshard-detailed/`](../asteroids-games/2-voidshard-detailed/)
5. **What's actually inside:** a feature-by-feature comparison of the two games
6. **What I learned**, and one prompt to start with tomorrow

## Files

| File | What it is |
|---|---|
| `index.html` | **The live slide deck.** Open it in a browser and use the arrow keys to move between slides |
| `Let AI Write Your Prompts.pptx` | PowerPoint version |
| `Vibe Coding - Let AI Write Your Prompts.pdf` | PDF version, for sharing or printing |
| `games/` | Copies of the two demo games, so the deck's "play it" links work on their own |
| `img/` | Screenshots of both games used on the slides |

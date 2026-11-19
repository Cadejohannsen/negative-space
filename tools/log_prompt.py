"""
Append a prompt to PROMPT_LOG.txt, dated, in the same style as the existing entries.

Run by a Claude Code "UserPromptSubmit" hook (see pulse-desk/.claude/settings.local.json),
which pipes JSON with a "prompt" field on stdin. Can also be run by hand:
    echo {"prompt": "hello"} | python tools/log_prompt.py
"""
import json
import re
import sys
import textwrap
from datetime import datetime
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "PROMPT_LOG.txt"
WIDTH = 78
RULE = "=" * WIDTH
STRIP = re.compile(r"<(ide_opened_file|ide_selection|system-reminder)>.*?</\1>", re.S)


def wrap(text: str, indent: str = "     ") -> list:
    out = []
    for para in text.split("\n"):
        if not para.strip():
            out.append("")
            continue
        lead = re.match(r"\s*", para).group(0)
        out.extend(textwrap.wrap(para.strip(), WIDTH - len(indent) - len(lead),
                                 initial_indent=indent + lead, subsequent_indent=indent + lead,
                                 break_long_words=False) or [indent])
    while out and not out[-1].strip():
        out.pop()
    return out


def main() -> None:
    data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    text = STRIP.sub("", str(data.get("prompt", ""))).strip()
    if not text:
        return
    now = datetime.now()

    lines = LOG.read_text(encoding="utf-8").splitlines() if LOG.exists() else [
        "MARKETMAG - RECORD OF MY PROMPTS TO CLAUDE", RULE,
        "Every message I sent Claude while building MarketMag, oldest first.",
        "Times are local time. Wording is exactly as typed.", ""]

    # Drop the footer ("=====" / "Last updated ..."); it is re-added at the end.
    while lines and (not lines[-1].strip() or lines[-1].startswith("Last updated")):
        lines.pop()
    if lines and lines[-1] == RULE:
        lines.pop()
    while lines and not lines[-1].strip():
        lines.pop()

    numbers = [int(m.group(1)) for line in lines if (m := re.match(r"\s*(\d+)\. \d", line))]
    number = (max(numbers) if numbers else 0) + 1
    heading = f"{now:%A, %B} {now.day}, {now.year}".upper()
    if heading not in lines:
        lines += ["", "", heading, "-" * len(heading)]
    hour = now.strftime("%I:%M %p").lstrip("0")
    lines += ["", f"{number:>2}. {hour}"] + wrap(text)

    # Keep the count in the header line current.
    for i, line in enumerate(lines[:8]):
        if re.match(r"\d+ prompts from ", line):
            start = line.split(" from ", 1)[1].split(" to ")[0]
            lines[i] = f"{number} prompts from {start} to {now:%B} {now.day}, {now.year}."

    lines += ["", "", RULE, f"Last updated {now:%B} {now.day}, {now.year}.", ""]
    LOG.write_text("\n".join(lines), encoding="utf-8", newline="\r\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # never block the user's prompt because logging failed
        print(f"log_prompt: {e}", file=sys.stderr)

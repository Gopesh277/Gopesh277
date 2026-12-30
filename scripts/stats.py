"""Draw the profile's two figure cards from GitHub's own public data.

Run by .github/workflows/stats.yml every day. Only public repositories are counted;
forks and this profile repository are left out. If any figure can't be read, the
script stops and the last good cards stay as they are.
"""
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

USER = "Gopesh277"
OUT = Path(__file__).resolve().parent.parent / "assets"
COLOURS = {"Python": "#3572A5", "JavaScript": "#D9B400", "HTML": "#E34C26", "CSS": "#8A63D2", "Dockerfile": "#2E8B9A",
           "Java": "#B07219", "C++": "#F34B7D", "C": "#777777", "TypeScript": "#3178C6"}
STYLE = """<style>
text{font-family:-apple-system,'Segoe UI',Ubuntu,Helvetica,Arial,sans-serif;fill:#1f2328}
.bg{fill:#f6f8fa}.t{font-size:17px;font-weight:600}.n{font-size:27px;font-weight:700}
.l,.s{fill:#59636e}.l{font-size:13px}.s{font-size:11px}.g{font-size:13px}
@media (prefers-color-scheme:dark){text{fill:#f0f6fc}.bg{fill:#151b23}.l,.s{fill:#9198a1}}
</style>"""


def get(url: str) -> str:
    headers = {"User-Agent": "profile-stats"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode()


def api(path: str):
    return json.loads(get("https://api.github.com/" + path))


def card(title: str, body: str, note: str, label: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="440" height="210" viewBox="0 0 440 210" role="img" '
            f'aria-label="{escape(label)}">{STYLE}<rect class="bg" width="440" height="210" rx="12"/>'
            f'<text class="t" x="24" y="36">{escape(title)}</text>{body}'
            f'<text class="s" x="24" y="192">{escape(note)}</text></svg>\n')


def main():
    repos, page = [], 1
    while batch := api(f"users/{USER}/repos?per_page=100&page={page}"):
        repos += batch
        page += 1
    repos = [r for r in repos if not r["fork"] and r["name"] != USER]

    languages: dict[str, int] = {}
    for r in repos:
        for name, size in api(f"repos/{USER}/{r['name']}/languages").items():
            languages[name] = languages.get(name, 0) + size

    found = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", get(f"https://github.com/users/{USER}/contributions"))
    if not found or not languages:
        raise SystemExit("A figure could not be read from GitHub; the cards were not changed.")

    figures = [
        (found[1], "Contributions, last year"),
        (f'{api(f"search/commits?q=author:{USER}&per_page=1")["total_count"]:,}', "Commits in public repos"),
        (f"{len(repos):,}", "Public projects"),
        (f'{api(f"search/issues?q=author:{USER}+type:pr&per_page=1")["total_count"]:,}', "Public pull requests"),
    ]
    today = datetime.now(timezone.utc)
    note = f"Public GitHub data, updated {today.day} {today:%B %Y}"

    body = "".join(f'<text class="n" x="{24 + i % 2 * 208}" y="{80 + i // 2 * 60}">{n}</text>'
                   f'<text class="l" x="{24 + i % 2 * 208}" y="{99 + i // 2 * 60}">{escape(t)}</text>'
                   for i, (n, t) in enumerate(figures))
    stats = card("GitHub in numbers", body, note, ", ".join(f"{t}: {n}" for n, t in figures))

    total = sum(languages.values())
    top = sorted(languages.items(), key=lambda kv: -kv[1])[:6]
    x, bar, legend = 24.0, "", ""
    for i, (name, size) in enumerate(top):
        colour, width = COLOURS.get(name, "#8b949e"), 392 * size / total
        bar += f'<rect x="{x:.1f}" y="56" width="{width:.1f}" height="12" fill="{colour}"/>'
        x += width
        lx, ly = 24 + i % 2 * 208, 98 + i // 2 * 27
        legend += (f'<circle cx="{lx + 5}" cy="{ly - 4}" r="5" fill="{colour}"/>'
                   f'<text class="g" x="{lx + 18}" y="{ly}">{escape(name)} {100 * size / total:.1f}%</text>')
    langs = card("Languages by code size", bar + legend, f"{len(repos)} public projects, forks not counted",
                 ", ".join(f"{n} {100 * s / total:.1f}%" for n, s in top))

    OUT.mkdir(exist_ok=True)
    (OUT / "stats.svg").write_text(stats, encoding="utf-8")
    (OUT / "languages.svg").write_text(langs, encoding="utf-8")
    print(figures, top)


if __name__ == "__main__":
    main()

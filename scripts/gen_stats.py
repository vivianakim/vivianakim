"""GitHub 통계 카드(SVG)를 만든다. GitHub Actions에서 하루 한 번 실행된다."""
import json, os, urllib.request
from html import escape

LOGIN = os.environ.get("GH_LOGIN", "vivianakim")
TOKEN = os.environ["GH_TOKEN"]

ACCENT = "#5B8BB8"   # 제목
TEXT = "#7A8194"     # 본문 (라이트·다크 모두 읽히는 회색)
SHADES = ["#4F7FAE", "#6690BC", "#7BA3CC", "#A3C1E0", "#C9DBEE"]
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"

QUERY = """
query($login:String!){
  user(login:$login){
    contributionsCollection{
      totalCommitContributions totalPullRequestContributions totalIssueContributions
      contributionCalendar{ totalContributions }
    }
    repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){
      totalCount
      nodes{ stargazerCount languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name } } } }
    }
  }
}"""

def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(body["errors"])
    return body["data"]["user"]

def stats_svg(u):
    c = u["contributionsCollection"]
    rows = [
        ("Contributions (last year)", c["contributionCalendar"]["totalContributions"]),
        ("Commits", c["totalCommitContributions"]),
        ("Pull Requests", c["totalPullRequestContributions"]),
        ("Issues", c["totalIssueContributions"]),
        ("Public Repos", u["repositories"]["totalCount"]),
        ("Stars", sum(n["stargazerCount"] for n in u["repositories"]["nodes"])),
    ]
    h = 56 + len(rows) * 26
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="{h}" viewBox="0 0 400 {h}">',
           f'<text x="24" y="36" font-family="{FONT}" font-size="18" font-weight="700" fill="{ACCENT}">GitHub Stats</text>']
    for i, (label, val) in enumerate(rows):
        y = 70 + i * 26
        out.append(f'<circle cx="30" cy="{y-5}" r="4" fill="{SHADES[i % 3]}"/>')
        out.append(f'<text x="44" y="{y}" font-family="{FONT}" font-size="14" fill="{TEXT}">{escape(label)}</text>')
        out.append(f'<text x="376" y="{y}" text-anchor="end" font-family="{FONT}" font-size="14" font-weight="700" fill="{ACCENT}">{val:,}</text>')
    out.append("</svg>")
    return "\n".join(out)

def langs_svg(u):
    sizes = {}
    for n in u["repositories"]["nodes"]:
        for e in n["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    top = sorted(sizes.items(), key=lambda x: -x[1])[:5]
    total = sum(s for _, s in top) or 1
    h = 212  # stats 카드와 높이를 맞춘다
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="400" height="{h}" viewBox="0 0 400 {h}">',
           f'<text x="24" y="36" font-family="{FONT}" font-size="18" font-weight="700" fill="{ACCENT}">Top Languages</text>',
           '<clipPath id="bar"><rect x="24" y="52" width="352" height="10" rx="5"/></clipPath><g clip-path="url(#bar)">']
    x = 24.0
    for i, (_, s) in enumerate(top):
        w = 352 * s / total
        out.append(f'<rect x="{x:.1f}" y="52" width="{w + 0.5:.1f}" height="10" fill="{SHADES[i]}"/>')
        x += w
    out.append("</g>")
    for i, (name, s) in enumerate(top):
        cx, y = 24 + (i % 2) * 180, 92 + (i // 2) * 26
        out.append(f'<circle cx="{cx+6}" cy="{y-5}" r="5" fill="{SHADES[i]}"/>')
        out.append(f'<text x="{cx+18}" y="{y}" font-family="{FONT}" font-size="14" fill="{TEXT}">{escape(name)} <tspan font-weight="700" fill="{ACCENT}">{100*s/total:.1f}%</tspan></text>')
    out.append("</svg>")
    return "\n".join(out)

if __name__ == "__main__":
    u = fetch()
    os.makedirs("assets", exist_ok=True)
    with open("assets/stats.svg", "w", encoding="utf-8") as f:
        f.write(stats_svg(u))
    with open("assets/top-langs.svg", "w", encoding="utf-8") as f:
        f.write(langs_svg(u))
    print("generated assets/stats.svg, assets/top-langs.svg")

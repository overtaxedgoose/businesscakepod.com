"""Build businesscakepod.com from the podcast's public RSS feed.

    python -I build.py            # fetch the feed and rebuild
    python -I build.py feed.xml   # rebuild from a saved copy of the feed

Writes index.html and episodes/index.html. Everything else (css/, img/) is
static. A scheduled GitHub Action runs this daily so new episodes appear
without anyone touching the site.
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FEED_URL = "https://bild-network.s3.amazonaws.com/public/podcast-rss-feed/bild-podcast.xml"
SITE = "https://businesscakepod.com"
APPLE = "https://podcasts.apple.com/us/podcast/businesscake/id1772328085"
SPOTIFY = "https://open.spotify.com/show/2lxX6n3QRc96jrM6bSVq72"
BILD = "https://bildnetwork.org/"
ITUNES = {"itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]
HOME_COUNT = 6


def esc(s):
    return html.escape(s or "", quote=True)


def plain(s):
    """Feed text with any markup removed and whitespace collapsed."""
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def nice_date(raw):
    """'Fri, 07 March 2025 ...' -> 'March 7, 2025'. The feed's dates are hand
    typed and not always valid RFC 822, so read them leniently."""
    m = re.search(r"(\d{1,2})\s+([A-Za-z]{3})[a-z]*\s+(\d{4})", raw or "")
    if not m:
        return ""
    month = next((x for x in MONTHS if x.lower().startswith(m.group(2).lower())), "")
    return f"{month} {int(m.group(1))}, {m.group(3)}" if month else ""


def nice_duration(raw):
    parts = [int(p) for p in (raw or "").split(":") if p.isdigit()]
    if not parts:
        return ""
    while len(parts) < 3:
        parts.insert(0, 0)
    h, m, s = parts[-3:]
    m += 1 if s >= 30 else 0
    if m == 60:
        h, m = h + 1, 0
    return f"{h} hr {m} min" if h else f"{m} min"


def load_episodes(source):
    if source:
        data = Path(source).read_bytes()
    else:
        req = urllib.request.Request(FEED_URL, headers={"User-Agent": "businesscakepod-build"})
        data = urllib.request.urlopen(req, timeout=60).read()
    channel = ET.fromstring(data).find("channel")
    episodes = []
    for item in channel.findall("item"):
        title = plain(item.findtext("title"))
        m = re.match(r"(S\d+\s*E\d+)\s*[:\-–]?\s*(.*)", title)
        enclosure = item.find("enclosure")
        episodes.append({
            "code": re.sub(r"\s+", " ", m.group(1)) if m else "",
            "season": int(re.match(r"S(\d+)", m.group(1)).group(1)) if m else 0,
            "title": m.group(2) if m and m.group(2) else title,
            "date": nice_date(item.findtext("pubDate")),
            "duration": nice_duration(item.findtext("itunes:duration", namespaces=ITUNES)),
            "summary": plain(item.findtext("description")),
            "audio": enclosure.get("url") if enclosure is not None else "",
        })
    return plain(channel.findtext("description")), episodes


def episode_html(ep, clamp):
    meta = " · ".join(x for x in (ep["date"], ep["duration"]) if x)
    summary = f'<p class="ep-summary{" clamp" if clamp else ""}">{esc(ep["summary"])}</p>' if ep["summary"] else ""
    audio = (f'<audio controls preload="none" src="{esc(ep["audio"])}">'
             f'<a href="{esc(ep["audio"])}">Play this episode</a></audio>') if ep["audio"] else ""
    return f"""      <article class="ep">
        <div class="ep-code">{esc(ep["code"])}</div>
        <div class="ep-body">
          <h3>{esc(ep["title"])}</h3>
          <p class="ep-meta">{esc(meta)}</p>
          {summary}
          {audio}
        </div>
      </article>
"""


def listen_buttons(root, extra=""):
    return f"""<div class="buttons{extra}">
          <a class="btn" href="{APPLE}">Apple Podcasts</a>
          <a class="btn" href="{SPOTIFY}">Spotify</a>
          <a class="btn btn-line" href="{FEED_URL}">RSS feed</a>
        </div>"""


def page(root, path, title, description, body):
    url = f"{SITE}/{path}"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/img/businesscake-cover.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{root}img/icon-180.png">
<link rel="apple-touch-icon" href="{root}img/icon-180.png">
<link rel="alternate" type="application/rss+xml" title="BusinessCake" href="{FEED_URL}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{root}css/site.css">
</head>
<body>
<header class="top">
  <div class="wrap top-in">
    <a class="mark" href="{root or './'}">BusinessCake</a>
    <nav aria-label="Main">
      <a href="{root}episodes/">Episodes</a>
      <a href="{root or './'}#about">About</a>
      <a class="btn btn-small" href="{root or './'}#listen">Subscribe</a>
    </nav>
  </div>
</header>
<main>
{body}</main>
<footer class="foot">
  <div class="wrap foot-in">
    <span>© Bild Network</span>
    <span>BusinessCake is a <a href="{BILD}">/bild/</a> podcast.</span>
  </div>
</footer>
</body>
</html>
"""


def home(description, episodes):
    latest = "".join(episode_html(ep, True) for ep in episodes[:HOME_COUNT])
    body = f"""  <section class="hero">
    <div class="wrap hero-in">
      <div class="hero-text">
        <p class="label">A podcast with Patrick &amp; Will</p>
        <h1>Business<wbr>Cake</h1>
        <p class="lede">{esc(description)}</p>
        {listen_buttons("")}
      </div>
      <div class="hero-art">
        <img src="img/businesscake-hosts.jpg" width="1400" height="1070" alt="Patrick and Will eating cake with their hands, a lit light bulb standing in the cake like a candle">
      </div>
    </div>
  </section>

  <section class="band" id="episodes">
    <div class="wrap">
      <div class="band-head">
        <h2>Latest episodes</h2>
        <a class="more" href="episodes/">All {len(episodes)} episodes</a>
      </div>
{latest}      <p class="center"><a class="btn btn-line" href="episodes/">View all episodes</a></p>
    </div>
  </section>

  <section class="band band-dark" id="about">
    <div class="wrap about">
      <img src="img/businesscake-cover.jpg" width="800" height="800" alt="BusinessCake cover art" loading="lazy">
      <div>
        <h2>About the show</h2>
        <p>{esc(description)}</p>
        <p>BusinessCake is a <a href="{BILD}">/bild/</a> podcast.</p>
      </div>
    </div>
  </section>

  <section class="band band-blue" id="listen">
    <div class="wrap center">
      <h2>Listen and subscribe</h2>
      {listen_buttons("", " buttons-center")}
    </div>
  </section>
"""
    return page("", "", "BusinessCake — a podcast with Patrick & Will", description, body)


def archive(description, episodes):
    seasons = sorted({ep["season"] for ep in episodes}, reverse=True)
    blocks = ""
    for season in seasons:
        rows = "".join(episode_html(ep, False) for ep in episodes if ep["season"] == season)
        heading = f"Season {season}" if season else "More episodes"
        blocks += f'      <h2 class="season">{heading}</h2>\n{rows}'
    body = f"""  <section class="page-head">
    <div class="wrap">
      <p class="label">{len(episodes)} episodes</p>
      <h1>Episodes</h1>
    </div>
  </section>
  <section class="band">
    <div class="wrap">
{blocks}    </div>
  </section>
  <section class="band band-blue" id="listen">
    <div class="wrap center">
      <h2>Listen and subscribe</h2>
      {listen_buttons("../", " buttons-center")}
    </div>
  </section>
"""
    return page("../", "episodes/", "Episodes — BusinessCake", f"Every episode of BusinessCake. {description}", body)


def main():
    description, episodes = load_episodes(sys.argv[1] if len(sys.argv) > 1 else None)
    if not episodes:
        sys.exit("The feed has no episodes; leaving the site as it is.")
    (ROOT / "index.html").write_text(home(description, episodes), encoding="utf-8", newline="\n")
    (ROOT / "episodes").mkdir(exist_ok=True)
    (ROOT / "episodes" / "index.html").write_text(archive(description, episodes), encoding="utf-8", newline="\n")
    print(f"Built {len(episodes)} episodes; latest: {episodes[0]['code']} {episodes[0]['title']}")


if __name__ == "__main__":
    main()

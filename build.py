"""Build businesscakepod.com from the podcast's public RSS feed.

    python -I build.py            # fetch the feed and rebuild
    python -I build.py feed.xml   # rebuild from a saved copy of the feed

Writes index.html, episodes/index.html and a page for each listener form
that has a link in forms.json. Everything else (css/, img/) is
static. A scheduled GitHub Action runs this daily so new episodes appear
without anyone touching the site.
"""
import html
import json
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
REDDIT = "https://www.reddit.com/r/businesscake/"
# The two listener forms. Each is sent by Web3Forms to the inbox behind its
# access key in forms.json (the key is public by design). A form with no key
# is left off the site entirely.
WEB3FORMS = "https://api.web3forms.com/submit"
YES_NO = ("Yes", "No")
FORMS = {
    "nominate": {
        "dir": "nominate", "title": "Nominate a guest",
        "intro": "Know someone who should be on BusinessCake? Tell us who they are and why.",
        "card": "Know someone who should be on the show? Tell us who and why.",
        "subject": "BusinessCake guest nomination",
        "button": "Send nomination",
        "thanks": "Your nomination is in. Patrick and Will read every one.",
        "fields": [
            ("name", "Your name", "text", True, "", "name"),
            ("email", "Your email", "email", True, "", "email"),
            ("Nominee", "Who are you nominating?", "text", True, "", ""),
            ("What they do", "What do they do?", "text", False, "Company, role or project", ""),
            ("Why", "Why would they be a great guest?", "textarea", True, "", ""),
            ("How to reach them", "How can we reach them?", "text", False, "An email, website or social link", ""),
            ("Nominee knows", "Do they know you are nominating them?", "radio", False, "", ""),
        ],
    },
    "ask": {
        "dir": "ask", "title": "Ask the hosts",
        "intro": "Send Patrick and Will a question to answer on the pod. Give us the context: "
                 "what you are working on, and what is behind the question.",
        "card": "Send a question for Patrick and Will to answer on the pod, with the context behind it.",
        "subject": "BusinessCake listener question",
        "button": "Send question",
        "thanks": "Your question is in. Listen for it on an upcoming episode.",
        "fields": [
            ("Question", "Your question", "textarea", True, "", ""),
            ("Context", "The context", "textarea", True,
             "What are you working on, and what is behind the question? The more we know, the better the answer.", ""),
            ("name", "Your name", "text", False, "Optional", "name"),
            ("email", "Your email", "email", False, "Optional, in case we have a follow-up question", "email"),
            ("OK to say name on the show", "OK to say your name on the show?", "radio", False, "", ""),
        ],
    },
}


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


def load_forms():
    """FORMS entries that have a Web3Forms access key in forms.json."""
    cfg = json.loads((ROOT / "forms.json").read_text(encoding="utf-8"))
    return {key: dict(form, key=cfg[key]["access_key"].strip())
            for key, form in FORMS.items() if cfg.get(key, {}).get("access_key", "").strip()}


def field_html(prefix, index, field):
    name, label, kind, required, hint, auto = field
    fid = f"{prefix}-{index}"
    req = " required" if required else ""
    mark = "" if required or kind == "radio" or "Optional" in hint else ' <span class="opt">optional</span>'
    hint_html = f'<p class="hint" id="{fid}-hint">{esc(hint)}</p>' if hint else ""
    described = f' aria-describedby="{fid}-hint"' if hint else ""
    autoc = f' autocomplete="{auto}"' if auto else ""
    if kind == "radio":
        options = "".join(
            f'<label class="choice"><input type="radio" name="{esc(name)}" value="{v}"> {v}</label>' for v in YES_NO)
        return f'        <fieldset class="field"><legend>{esc(label)}</legend><div class="choices">{options}</div></fieldset>\n'
    if kind == "textarea":
        control = f'<textarea id="{fid}" name="{esc(name)}" rows="5"{req}{described}></textarea>'
    else:
        control = f'<input id="{fid}" type="{kind}" name="{esc(name)}"{req}{described}{autoc}>'
    return (f'        <div class="field"><label for="{fid}">{esc(label)}{mark}</label>'
            f'{hint_html}{control}</div>\n')


def ask_feature(forms):
    """The home page's call to send the hosts a question."""
    if "ask" not in forms:
        return ""
    return """  <section class="feature" id="ask">
    <div class="wrap feature-in">
      <div>
        <p class="label">Ask the hosts</p>
        <h2>Got a question for Patrick &amp; Will?</h2>
        <p>Send it in with the context behind it, and they will answer it on the pod.</p>
      </div>
      <a class="btn btn-bulb" href="ask/">Ask your question</a>
    </div>
  </section>

"""


def involved_band(root, forms):
    cards = "".join(
        f"""        <a class="card" href="{root}{f["dir"]}/">
          <h3>{esc(f["title"])}</h3>
          <p>{esc(f["card"])}</p>
          <span class="card-go">Open the form</span>
        </a>
""" for f in forms.values())
    cards += f"""        <a class="card" href="{REDDIT}">
          <h3>Join the subreddit</h3>
          <p>Talk about episodes with other listeners on r/businesscake.</p>
          <span class="card-go">Go to Reddit</span>
        </a>
"""
    return f"""  <section class="band band-tint" id="involved">
    <div class="wrap">
      <h2>Get involved</h2>
      <div class="cards cards-{len(forms) + 1}">
{cards}      </div>
    </div>
  </section>
"""


def form_page(form):
    fields = "".join(field_html(form["dir"], n, f) for n, f in enumerate(form["fields"]))
    body = f"""  <section class="page-head">
    <div class="wrap">
      <p class="label">Get involved</p>
      <h1>{esc(form["title"])}</h1>
      <p class="lede">{esc(form["intro"])}</p>
    </div>
  </section>
  <section class="band">
    <div class="wrap">
      <form class="pod-form" action="{WEB3FORMS}" method="POST" data-thanks="{esc(form["thanks"])}">
        <input type="hidden" name="access_key" value="{esc(form["key"])}">
        <input type="hidden" name="subject" value="{esc(form["subject"])}">
        <input type="hidden" name="from_name" value="businesscakepod.com">
        <input type="checkbox" name="botcheck" class="trap" tabindex="-1" autocomplete="off" aria-hidden="true">
{fields}        <button class="btn" type="submit">{esc(form["button"])}</button>
        <p class="form-status" role="status" aria-live="polite"></p>
      </form>
    </div>
  </section>
  <script src="../js/forms.js"></script>
"""
    return page("../", form["dir"] + "/", f'{form["title"]} — BusinessCake', form["intro"], body)


def listen_buttons(root, extra=""):
    return f"""<div class="buttons{extra}">
          <a class="btn" href="{APPLE}">Apple Podcasts</a>
          <a class="btn" href="{SPOTIFY}">Spotify</a>
          <a class="btn btn-line" href="{REDDIT}">Reddit</a>
          <a class="btn btn-line" href="{FEED_URL}">RSS feed</a>
        </div>"""


def page(root, path, title, description, body, ask=True):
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
      <a href="{root or './'}#involved">Get involved</a>{f"""
      <a class="nav-ask" href="{root}ask/">Ask the hosts</a>""" if ask else ""}
      <a class="btn btn-small" href="{root or './'}#listen">Subscribe</a>
    </nav>
  </div>
</header>
<main>
{body}</main>
<footer class="foot">
  <div class="wrap foot-in">
    <span>© Bild Network</span>
    <span><a href="{REDDIT}">r/businesscake</a> · BusinessCake is a <a href="{BILD}">/bild/</a> podcast.</span>
  </div>
</footer>
</body>
</html>
"""


def home(description, episodes, forms):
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
        <div class="bulb" aria-hidden="true"><b></b><i style="--a:-80deg;--d:70px;--t:1.5s;--w:0s"></i><i style="--a:-30deg;--d:90px;--t:1.9s;--w:0.4s"></i><i style="--a:15deg;--d:60px;--t:1.3s;--w:0.9s"></i><i style="--a:60deg;--d:85px;--t:1.7s;--w:0.2s"></i><i style="--a:110deg;--d:65px;--t:1.6s;--w:1.1s"></i><i style="--a:160deg;--d:90px;--t:2.0s;--w:0.6s"></i><i style="--a:-150deg;--d:75px;--t:1.4s;--w:1.4s"></i><i style="--a:-115deg;--d:95px;--t:1.8s;--w:0.8s"></i><i style="--a:-55deg;--d:55px;--t:1.2s;--w:1.7s"></i><i style="--a:85deg;--d:100px;--t:2.1s;--w:1.3s"></i></div>
      </div>
    </div>
  </section>

{ask_feature(forms)}  <section class="band" id="episodes">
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

{involved_band("", forms)}
  <section class="band band-blue" id="listen">
    <div class="wrap center">
      <h2>Listen and subscribe</h2>
      {listen_buttons("", " buttons-center")}
    </div>
  </section>
"""
    ep = episodes[0]
    body += f"""  <aside class="now" id="now" aria-label="Latest episode">
    <div class="wrap now-in">
      <p class="now-title"><span class="now-label">Latest episode</span> {esc(ep["code"])} {esc(ep["title"])}</p>
      <audio id="now-audio" controls preload="metadata" src="{esc(ep["audio"])}"></audio>
      <button class="now-close" type="button" aria-label="Close the player">×</button>
    </div>
  </aside>
  <script src="js/player.js"></script>
"""
    return page("", "", "BusinessCake — a podcast with Patrick & Will", description, body, "ask" in forms)


def archive(description, episodes, forms):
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
    return page("../", "episodes/", "Episodes — BusinessCake", f"Every episode of BusinessCake. {description}", body,
                "ask" in forms)


def main():
    description, episodes = load_episodes(sys.argv[1] if len(sys.argv) > 1 else None)
    if not episodes:
        sys.exit("The feed has no episodes; leaving the site as it is.")
    forms = load_forms()
    (ROOT / "index.html").write_text(home(description, episodes, forms), encoding="utf-8", newline="\n")
    for form in forms.values():
        (ROOT / form["dir"]).mkdir(exist_ok=True)
        (ROOT / form["dir"] / "index.html").write_text(form_page(form), encoding="utf-8", newline="\n")
    (ROOT / "episodes").mkdir(exist_ok=True)
    (ROOT / "episodes" / "index.html").write_text(archive(description, episodes, forms), encoding="utf-8", newline="\n")
    print(f"Built {len(episodes)} episodes; latest: {episodes[0]['code']} {episodes[0]['title']}")


if __name__ == "__main__":
    main()

"""Post BusinessCake episodes that are not yet on the subreddit.

    python -I reddit_post.py                 # dry run: print what would be posted
    python -I reddit_post.py --post          # post the missing episodes
    python -I reddit_post.py --post --max 1  # post at most one (the oldest missing)

Reads the episodes from the podcast feed (via build.py) and the subreddit's
existing posts from Reddit, and posts each episode whose code (for example
"S2 E9") is in no existing post title, oldest first. Reddit itself is the
record of what has been posted, so running this twice never posts twice.

Credentials come from the environment (GitHub Actions secrets), never from a
file in this repo: REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USERNAME,
REDDIT_PASSWORD. Without them a dry run still works but cannot see what is
already posted, so it lists every episode.
"""
import argparse
import base64
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))   # so -I can still find build.py
import build  # noqa: E402

SUBREDDIT = "businesscake"
SITE_EPISODES = "https://businesscakepod.com/episodes/"
GAP_SECONDS = 180          # pause between posts, so a backfill is not a burst
ENV = ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_USERNAME", "REDDIT_PASSWORD")


def code_key(text):
    """'S2 E9', 's02e09', 'Season 2 Episode 9' -> (2, 9); None when there is no code."""
    m = re.search(r"\bS(?:eason)?\s*0*(\d+)\s*[,:\-–|]?\s*E(?:p(?:isode)?)?\.?\s*0*(\d+)\b", text or "", re.I)
    return (int(m.group(1)), int(m.group(2))) if m else None


def loose(text):
    return re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).strip()


def post_title(ep):
    return f'{ep["code"]}: {ep["title"]}' if ep["code"] else ep["title"]


def post_body(ep):
    meta = " · ".join(x for x in (ep["date"], ep["duration"]) if x)
    parts = [ep["summary"], f"*{meta}*" if meta else "",
             f"**Listen:** [businesscakepod.com]({SITE_EPISODES}) · [Apple Podcasts]({build.APPLE}) · "
             f"[Spotify]({build.SPOTIFY}) · [MP3]({ep['audio']})",
             "What did you take from this one?"]
    return "\n\n".join(p for p in parts if p)


class Reddit:
    def __init__(self, env):
        self.agent = f"script:businesscakepod.com:v1 (by /u/{env['REDDIT_USERNAME']})"
        basic = base64.b64encode(f"{env['REDDIT_CLIENT_ID']}:{env['REDDIT_CLIENT_SECRET']}".encode()).decode()
        data = urllib.parse.urlencode({"grant_type": "password", "username": env["REDDIT_USERNAME"],
                                       "password": env["REDDIT_PASSWORD"]}).encode()
        reply = self._send("https://www.reddit.com/api/v1/access_token", data, {"Authorization": f"Basic {basic}"})
        if "access_token" not in reply:
            sys.exit(f"Reddit sign-in failed: {reply.get('error', reply)}")
        self.token = reply["access_token"]

    def _send(self, url, data=None, headers=None):
        req = urllib.request.Request(url, data=data, headers={"User-Agent": self.agent, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            sys.exit(f"Reddit answered {err.code} for {url.split('?')[0]}: {err.read(300).decode(errors='replace')}")

    def call(self, path, data=None):
        body = urllib.parse.urlencode(data).encode() if data else None
        return self._send("https://oauth.reddit.com" + path, body, {"Authorization": f"Bearer {self.token}"})

    def titles(self):
        """Titles of every post on the subreddit (Reddit lists up to 1,000)."""
        found, after = [], ""
        while True:
            page = self.call(f"/r/{SUBREDDIT}/new?limit=100&raw_json=1&after={after}")["data"]
            found += [child["data"]["title"] for child in page["children"]]
            after = page.get("after") or ""
            if not after:
                return found

    def submit(self, title, text):
        reply = self.call("/api/submit", {"sr": SUBREDDIT, "kind": "self", "title": title, "text": text,
                                          "api_type": "json", "resubmit": "true", "sendreplies": "false"})
        errors = reply.get("json", {}).get("errors")
        if errors:
            sys.exit(f"Reddit refused '{title}': {errors}")
        return reply["json"]["data"]["url"]


def main():
    parser = argparse.ArgumentParser(description="Post missing BusinessCake episodes to the subreddit.")
    parser.add_argument("--post", action="store_true", help="really post (the default is a dry run)")
    parser.add_argument("--max", type=int, default=0, help="post at most this many (0 = all missing)")
    parser.add_argument("--feed", help="read episodes from a saved copy of the feed")
    args = parser.parse_args()

    env = {name: os.environ.get(name, "").strip() for name in ENV}
    have_login = all(env.values())
    if args.post and not have_login:
        sys.exit("Missing Reddit credentials: set " + ", ".join(n for n in ENV if not env[n]))

    _, episodes = build.load_episodes(args.feed)
    episodes.reverse()                       # oldest first
    reddit = Reddit(env) if have_login else None
    titles = reddit.titles() if reddit else []
    print(f"r/{SUBREDDIT} has {len(titles)} post(s)." if reddit
          else "No Reddit credentials: cannot see what is already posted, so every episode is listed.")
    posted_codes = {code_key(t) for t in titles} - {None}
    posted_loose = [loose(t) for t in titles]

    def is_posted(ep):
        if code_key(ep["code"]) in posted_codes:
            return True
        name = loose(ep["title"])
        return len(name) >= 8 and any(name in t for t in posted_loose)

    missing = [ep for ep in episodes if not is_posted(ep)]
    print(f"{len(episodes) - len(missing)} of {len(episodes)} episode(s) already posted; {len(missing)} missing.")
    if args.max:
        missing = missing[:args.max]
    for n, ep in enumerate(missing):
        title = post_title(ep)
        if not args.post:
            print(f"\nWOULD POST: {title}\n{post_body(ep)}")
            continue
        if n:
            time.sleep(GAP_SECONDS)
        print(f"Posted: {title} -> {reddit.submit(title, post_body(ep))}", flush=True)
    if not args.post and missing:
        print(f"\nDry run: nothing was posted. {len(missing)} post(s) would be made.")


if __name__ == "__main__":
    main()

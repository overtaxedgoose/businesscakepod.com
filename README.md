# businesscakepod.com

The site for the BusinessCake podcast, a /bild/ podcast with Patrick & Will.
Static files served by GitHub Pages from `main`.

- `build.py` reads the podcast's public RSS feed and writes `index.html`
  (latest six episodes) and `episodes/index.html` (all of them, by season).
  Run it with `python -I build.py`. Do not edit those two files by hand.
- `.github/workflows/episodes.yml` runs the build every day and commits the
  result when the feed has changed, so new episodes appear on their own.
- `css/site.css` holds the design; the colours come from the cover art.
- `img/` holds the cover art and the crop of it used in the hero.

## Listener forms

"Nominate a guest" (`nominate/`) and "Ask a question" (`ask/`) are built by
`build.py` from the `FORMS` table at its top: edit the fields there and run
the build. Submissions are sent by Web3Forms to the inbox behind each form's
access key in `forms.json`; those keys are public by design. A form with no
key is left off the site. `js/forms.js` sends the form without leaving the
page; the hidden `botcheck` box is Web3Forms' spam trap.

## Subreddit posts

`reddit_post.py` posts each episode that is not yet on r/businesscake (it
reads the subreddit to see what is there, so it never posts twice). Run it
from GitHub: Actions > "Post episodes to Reddit" > Run workflow. Leave
"Really post?" off for a dry run that only prints what it would post. Set the
repository variable `REDDIT_AUTOPOST` to `true` to have the daily run post
each new episode. It signs in with four repository secrets:
`REDDIT_CLIENT_ID`, `REDDIT_CLIENT_SECRET`, `REDDIT_USERNAME`,
`REDDIT_PASSWORD` (a Reddit "script" app; the account must not use
two-factor sign-in, or the password grant is refused).

## DNS (Namecheap)

- `A` records for `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153,
  185.199.111.153
- `CNAME` for `www`: `overtaxedgoose.github.io`

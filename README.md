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

## DNS (Namecheap)

- `A` records for `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153,
  185.199.111.153
- `CNAME` for `www`: `overtaxedgoose.github.io`

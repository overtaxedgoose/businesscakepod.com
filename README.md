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

"Nominate a guest" and "Ask a question" are Google Forms. Paste each form's
link (Send > link) into `forms.json` and run the build: that adds the form's
page (`nominate/`, `ask/`) and its card in the home page's Get involved
section. A form with no link is left off the site. `height` is the height of
the embedded form in pixels; raise it if the form scrolls inside its frame.

## DNS (Namecheap)

- `A` records for `@`: 185.199.108.153, 185.199.109.153, 185.199.110.153,
  185.199.111.153
- `CNAME` for `www`: `overtaxedgoose.github.io`

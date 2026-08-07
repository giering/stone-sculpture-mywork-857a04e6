# Gallery update toolkit

Scripts that refresh the two sculpture galleries from Instagram.

| Site | Repo | Content |
| :--- | :--- | :--- |
| [Saved sculpture gallery](https://giering.github.io/sculpture-gallery-1c98678a/) | `sculpture-gallery-1c98678a` | Instagram **saved** posts (other artists' work) |
| [My work](https://giering.github.io/stone-sculpture-mywork-857a04e6/) | `stone-sculpture-mywork-857a04e6` | Own Instagram posts + local photo folders |

Canonical media store for site 1: `/mnt/data/instagram_saved/`
(`<shortcode>.jpg`, `<shortcode>.mp4` for videos, `<shortcode>.txt` for the caption).
Dedupe reads this directory, so it must be updated before the repo.

Instagram session: `~/.config/instaloader/session-giering_stone_sculpture`
(created by `instaloader --login giering_stone_sculpture`).

---

## Procedure

Run these **one at a time**. Never in parallel — see rate limits below.

### Site 1 — saved posts

```bash
python3 enum3.py saved          # -> saved_new.json  (early-exit enumeration)
python3 download_saved.py       # -> /mnt/data/instagram_saved/, saved_downloaded.json
python3 update_sg1.py <repo> saved_downloaded.json
cd <repo> && git add -A && git commit -m "..." && git push
```

### Site 2 — own posts

```bash
python3 enum_own.py             # -> own_new.json   (cutoff date is set in the file)
python3 download_own.py         # -> own_media/, own_downloaded.json
python3 update_sg2.py <repo> own_media own_downloaded.json
cd <repo> && git add -A && git commit -m "..." && git push
```

GitHub Pages takes a few minutes to rebuild. Confirm with:

```bash
gh api repos/giering/<repo>/pages/builds/latest --jq '.status'   # "built"
```

---

## Hard-won details

**Never run two instaloader processes at once.** Instagram answers with a
429 on `api/v1/users/web_profile_info/` and instaloader then sits in a
30-minute backoff. Recovering from one costs far more time than running
sequentially ever would.

**`Profile.from_username()` is the endpoint that gets throttled.** Use
`Profile.own_profile(L.context)` instead — it goes through GraphQL and kept
working while `from_username` was blocked. Do not touch properties like
`.mediacount` on the result; they lazily trigger the throttled call.

**Own posts cannot use `Profile.get_posts()`** on instaloader 4.10.3. It calls
`_obtain_metadata()` (throttled endpoint), and its GraphQL timeline hash
`003056d32c2554def87228bc3fd9668a` now returns 400. `enum_own.py` bypasses both
by reading `api/v1/feed/user/{uid}/` directly.

**instaloader's own media downloader returns 400.** Media URLs captured during
enumeration (`display_url`, `video_url`) fetch fine over plain HTTP with a
browser User-Agent. That is why the download scripts do their own fetching and
make zero API calls.

**Shortcodes come in two lengths.** Instagram sometimes returns a long form
(`CUrvPO2ol16TyAeirHdlfcaoTSBJVv1df6GTp00`) for a post stored as
`CUrvPO2ol16.jpg`. Always compare `shortcode[:11]`, or duplicates get
re-downloaded and double-carded.

**Insert cards, never regenerate `index.html`.** Site 1 keeps marks and tags in
`localStorage` under key `igsg::v1`, keyed on each card's `data-orig`.
Regenerating risks orphaning them. `gallery_curator.py` also deletes cards
without deleting files, so rebuilding from the media directory would resurrect
anything curated out. Both update scripts insert in place and recompute the
year/tab/sidebar counts from the resulting DOM.

Both update scripts are idempotent: running with an empty input list reproduces
the file byte-for-byte.

---

## Facebook: closed, do not retry

Facebook has never contributed to either site, and it cannot.

- **Saved items carry no content.** Meta's export stores each save as
  `{title, timestamp}` — the artist's name and when it was saved. No image,
  no post ID.
- **The HTML export's `dyi/l/` links require a login.** Tested twice: a
  two-year-old token and a token issued minutes earlier both 302 to
  `login.php`. It is not an expiry problem.
- **Post media in the export is unrelated to sculpture.** The 2026-08-07 export
  held 12 photos (cooking, hammer throwing, hiking, pumpkin carving, a solar
  collector build, portraits) and 13 Facebook UI reaction icons. The 2024
  export held only a logo and a profile picture.

The only thing recoverable is the artist roster — as of Aug 2026: Ilker
Yardimci, Mark Stonestreet, Jackeagansculpture, Ashraf Hanna Ceramics & Glass,
Haven and Grain, Morgan Farr Ceramics, Nabil Helou, Ignace Wigman. The 2024
export lists 28 more going back to 2015. Those are names, not images; reaching
their work means going to the artists' own Instagram accounts, which is new
material rather than a restoration of what was saved.

---

## Capacity

Site 1 was 711 MB after the Aug 2026 update, against GitHub Pages' ~1 GB soft
limit. Video is ~256 MB of that and grows 40–90 MB/year, leaving roughly 3–4
years of headroom. If it ever matters, re-encoding the videos to a web bitrate
typically recovers 60–70% and needs no pruning.

---

## Update log

**2026-08-07** — Site 1: 330 → 477 cards (147 saved posts added, 135 images +
12 videos, spanning 2017–2026; only 25 were from 2026, so this was largely a
backfill of gaps left by earlier collections). Site 2: 307 → 320 images
(4 own posts since 2024-08; the three carousels contributed all of their
frames). Facebook: nothing added, see above.

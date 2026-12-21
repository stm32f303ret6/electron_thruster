# Prior disclosure (19 November 2020)

This folder records the author's first public presentation of the ionosphere-fed electron thruster concept: a public YouTube live stream on **19 November 2020** hosted by Open Space (Argentina) for team SPIN, a finalist of the First Open Space Challenge.

## Primary source and archive links

- **Live YouTube recording:** https://www.youtube.com/watch?v=_CVQFqC-lEg
- **Internet Archive (Wayback Machine) watch page, captured 3 October 2026:** https://web.archive.org/web/20261003171857/https://www.youtube.com/watch?v=_CVQFqC-lEg
- **Channel:** Open Space - The Youth Space Program (`https://www.youtube.com/channel/UCOltwxQXC14lC4AGhB371kQ`)
- **Title:** *Finalistas del Primer Desafío de Open Space - SPIN*
- **Speaker:** Ricardo Sebastián Casimiro (ORCID `0009-0008-5188-1326`), in Spanish
- **Duration:** `58:50` (relevant segments: `31:00–39:18` and `47:56–54:06`)

## Verified publication-date metadata

From YouTube's embedded metadata in the 3 October 2026 Wayback Machine capture ([`wayback_meta_tags.txt`](wayback_meta_tags.txt)) and the 2 October 2026 `yt-dlp` capture ([`openspace_webinar_2020-11-19_video_metadata.json`](openspace_webinar_2020-11-19_video_metadata.json)):

| Field | Value |
|---|---|
| `videoId` | `_CVQFqC-lEg` |
| `startDate` (live broadcast start) | `2020-11-19T21:32:38+00:00` |
| `endDate` (live broadcast end) | `2020-11-20T00:51:14+00:00` |
| `datePublished` / `uploadDate` | `2020-11-20T02:35:27-08:00` |
| `isLiveBroadcast` | `True` |
| `dateText` shown to viewers | `Streamed live on Nov 19, 2020` |
| `availability` | `public` |

![YouTube watch page captured 12 October 2026](youtube_page_screenshot_2026-10-12.png)

## Key timestamps in the video

Full auto-caption transcript: [`openspace_webinar_2020-11-19_transcript_ES.txt`](openspace_webinar_2020-11-19_transcript_ES.txt).
Speaker-checked Spanish and English excerpts: [`openspace_webinar_2020-11-19_key_passages_ES_EN.md`](openspace_webinar_2020-11-19_key_passages_ES_EN.md).

| Time (`mm:ss`) | What is presented |
|---|---|
| `31:14` | Electron thruster concept: electrons accelerated through a plate ("like an electron gun") produce thrust to translate or rotate a satellite. |
| `32:03` | Charge-depletion problem: a satellite can spare few electrons, and re-collecting its own beam gives zero net thrust. |
| `33:33` | Solution: collect ambient electrons from the LEO ionosphere (200–1000 km) and expel them through an electron gun for propulsion or attitude control. |
| `34:41` | Pulsed variant: store collected electrons in an on-board capacitor and discharge them in a short burst. |
| `35:41` | Collected current depends on spacecraft area and mainly on spacecraft potential. |
| `36:14` | Summary of continuous and pulsed electron-thruster modes. |
| `38:06` | Propellant-free operation using ambient ionospheric electrons (no finite propellant tank). |
| `48:37` | Application to LEO station keeping (drag compensation without running out of propellant). |
| `47:56–54:06` | The 2020 written report (`Informe_IET.pdf`, dated 28 July 2020 on its title page) is displayed and scrolled on screen: theory, Spindt field-emission arrays, positive conducting satellite surface collecting ambient electrons, IRI densities, 3U CubeSat station keeping at 500 km, orbit transfer and attitude control. |

## Files in this folder

| File | Description |
|---|---|
| [`openspace_webinar_2020-11-19_video_metadata.json`](openspace_webinar_2020-11-19_video_metadata.json) | Concise summary of YouTube and Wayback Machine metadata |
| [`openspace_webinar_2020-11-19_ytdlp_info.json`](openspace_webinar_2020-11-19_ytdlp_info.json) | Full `yt-dlp` metadata JSON retrieved on 2 October 2026 |
| [`wayback_meta_tags.txt`](wayback_meta_tags.txt) | Verbatim `<meta>` and broadcast-date lines extracted from the 3 October 2026 Wayback Machine HTML capture |
| [`openspace_webinar_2020-11-19_transcript_ES.txt`](openspace_webinar_2020-11-19_transcript_ES.txt) | Full Spanish transcript from YouTube automatic captions (entire 58:50 stream) |
| [`openspace_webinar_2020-11-19_key_passages_ES_EN.md`](openspace_webinar_2020-11-19_key_passages_ES_EN.md) | Speaker-checked Spanish passages and English translations for the technical segments |
| [`youtube_page_screenshot_2026-10-12.png`](youtube_page_screenshot_2026-10-12.png) | Unauthenticated screenshot of the live YouTube watch page captured on 12 October 2026 |

The 720p video archive (`openspace_webinar_2020-11-19_720p.mp4`, ~375 MB) exceeds GitHub's file-size limit and is kept offline rather than committed here. Its SHA-256 digest is:

```text
f50ab79aedfce381275083ef9900d2f8892de124a8044757876b899ad43d7daa  openspace_webinar_2020-11-19_720p.mp4
```

## Corroborating archive of the 2020 written report (GitLab, 21 December 2022)

The written report shown on screen at `47:56–54:06` (`Informe_IET.odt`, Spanish, plus two 2021 English revisions) is stored in the author's private GitLab repository `rsc99/eth21` (project `42024089`, single commit `0c98a82245b53b98c25ef9b606158450b9248dbc`, pushed `2022-12-21T03:54:10Z` GitLab server time). Because that repository was private, it is **not** a 2022 public disclosure; the public disclosure is the 19 November 2020 live stream above.

The repository was temporarily exposed on 3 October 2026 so the Internet Archive could capture GitLab's server-side timestamps and the three report files as independent corroboration that they existed unchanged on 21 December 2022:

- Project metadata (created `2022-12-21T03:52:23Z`): https://web.archive.org/web/20261003023213/https://gitlab.com/api/v4/projects/42024089
- Push event (commit `0c98a82245b53b98c25ef9b606158450b9248dbc` pushed `2022-12-21T03:54:10Z`): https://web.archive.org/web/20261003023216/https://gitlab.com/api/v4/projects/42024089/events
- Recursive file tree with git blob IDs: https://web.archive.org/web/20261003024214/https://gitlab.com/api/v4/projects/42024089/repository/tree?ref=0c98a82245b53b98c25ef9b606158450b9248dbc&recursive=true&per_page=100
- `Informe_IET.odt`: https://web.archive.org/web/20261003023407/https://gitlab.com/rsc99/eth21/-/raw/0c98a82245b53b98c25ef9b606158450b9248dbc/Informe_IET.odt
- `Informe_IET_english.odt`: https://web.archive.org/web/20261003024111/https://gitlab.com/rsc99/eth21/-/raw/0c98a82245b53b98c25ef9b606158450b9248dbc/Informe_IET_english.odt
- `Informe_IET_english2.odt`: https://web.archive.org/web/20261003023421/https://gitlab.com/rsc99/eth21/-/raw/0c98a82245b53b98c25ef9b606158450b9248dbc/Informe_IET_english2.odt

## Relation to this repository

The 2020 webinar and report are an early, approximate concept study. In particular, the 2020 report contained a physics error — proposing a one-off static anode charge without continuous power — and referred loosely to LEO ionospheric plasma as "solar wind". That error was corrected in the powered supply architecture analysed in this repository (negative cathode at `-V` relative to the conducting body, drawing continuous beam-supply power `P = V * I`), which provides the first self-consistent particle-in-cell characterisation and mission model of the concept.

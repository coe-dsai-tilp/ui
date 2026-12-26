# Changelog

All notable changes to this repository. The format is
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the versions follow
[Semantic Versioning](https://semver.org/). The newest version is first.

## [1.0.0] - 2026-12-27

First version. The web UI of the platform, in `src/ui`, in SvelteKit and Tailwind.
It runs on stub data by default. In live mode it talks to the Core API, and a
learner can sign in, enrol, search inside lessons and finish a course. Screens
outside these flows still run on stub data, and say so in live mode.

### Added

- The grey-box prototype of every screen of the scenarios, on in-memory stub data,
  checked against the docs of `commons`, with the fixes of the UI audit and the
  claims audit.
- Live mode (`npm run dev:api`, or `VITE_API_URL` at build time): sign-in and
  on-boarding, the catalogue, course and run pages, enrolling, My learning with
  progress, completing and withdrawing, and the staff pages of runs (edit with
  `If-Match`, submit, approve, send back, archive, take down, restore). The API
  decides every rule; the UI shows its answer.
- The lesson search page, `/search`, on `POST /api/v1/search` of the search service.
  It shows sample results until `VITE_SEARCH_MOCK=0`, and nothing at all when search
  is unavailable.
- Development sign-in in a built copy, with `VITE_DEV_AUTH_BUILD=1`, for a demo
  behind a password page. Every page then shows a warning.
- Checks: `npm run check`, `npm run smoke` (60 page checks), five browser suites on stub
  data, `scripts/live-check.py` and `scripts/live-edge-check.py` on a real API, and
  `scripts/search-check.py`.

[1.0.0]: https://github.com/coe-dsai-tilp/ui/releases/tag/v1.0.0

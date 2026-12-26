# ui

The web UI of the platform. The app is in [src/ui](src/ui/README.md), in SvelteKit
and Tailwind. It runs on stub data by default, and on the Core API in live mode.
The design it follows is in the `commons` repository; audit and verification notes
are in [docs/](docs/).

The version is in [VERSION](VERSION), what changed in [CHANGELOG.md](CHANGELOG.md), and
what is left to do in [HANDOVER.md](HANDOVER.md).

```sh
cd src/ui
npm ci
npm run dev        # stub data
npm run dev:api    # live mode, with the API on http://localhost:8080
```

# Manifest

**Project:** Shelf for Two

**Purpose:** Two people read a book a day each, swap one lesson at dinner, and keep every book on one shared shelf. One free web page, open source, MIT License.

**As of:** December 27, 2026, branch `shared-shelf`, [pull request 2](https://github.com/ashktx/shelf-for-two/pull/2)

**Live page:** https://ashktx.github.io/shelf-for-two/ serves `main`, which does not have sharing or login yet.

## Files

| File | What it is |
|---|---|
| `index.html` | The whole app: styles, logic (`<script id="core">`), screens (`<script id="ui">`), fonts and two covers |
| `sw.js` | Keeps the page and seen covers working offline |
| `manifest.webmanifest`, `icon.png` | Name and icon for the Home Screen |
| `sample/` (8 images) | Covers for the sample shelf: `frankenstein`, `moby-dick`, `pride-and-prejudice`, `the-art-of-war`, `the-great-gatsby`, `the-souls-of-black-folk`, `the-wealth-of-nations`, `walden` (`.jpg`) |
| `fonts/HankenGrotesk-OFL.txt`, `fonts/YoungSerif-OFL.txt` | Font licenses. The fonts are inside `index.html` |
| `server/worker.js` | The mailbox: passes locked records between two phones |
| `server/wrangler.jsonc`, `server/package.json` | Cloudflare settings for the mailbox |
| `tools/seal.mjs` | Updates the page's security policy after a script edit |
| `test/core.test.mjs` | Logic tests |
| `test/server.test.mjs`, `test/mailbox.mjs` | Mailbox tests, and the local mailbox they run against |
| `test/kit.py` | Shared helpers for the three browser tests |
| `test/two_phones.py` | A full day by message, on two simulated phones |
| `test/shared.py` | Invite, join, login and sharing, on several simulated phones |
| `test/attacks.py` | Bad networks, damaged messages, hostile text, a year of books |
| `package.json`, `package-lock.json` | Test commands and test-only dependencies |
| `README.md` | For users, and for people running their own copy |
| `CLAUDE.md` | Working rules, commands and the security gate |
| `LICENSE`, `.gitignore`, `MANIFEST.md` | License, ignored files, this list |

## Run and test

Open `index.html` in a browser. Nothing needs installing or building.

```
npm install                    # test tools only
npm test                       # logic and mailbox
python3 test/shared.py         # sharing and login
python3 test/two_phones.py     # a day by message
python3 test/attacks.py        # attempts to break it
```

The Python tests also need Chrome and `pip install playwright pillow`.

## Finished

- The daily flow, book covers, animations, sample shelf, Goodreads import, backup and offline use. Live.
- Prompts and answer reading for ChatGPT, Claude, Gemini, Grok or any other AI. Live.
- Sharing by invite link, login by Face ID, fingerprint or screen lock, and the mailbox behind them. Built and tested in simulation, in pull request 2.

## Open

1. **Set up the mailbox.** Deploy `server/` to Cloudflare, put its address in `const SYNC` in `index.html`, run `npm run seal`, and check it from the live page. Until then `SYNC` is empty, and sharing and login stay hidden.
2. **Merge pull request 2** after step 1. The README already describes sharing as working.
3. **Change the settings on Cloudflare and GitHub.** The checklist is below.
4. **Try it on real iPhones.** Safari, the Home Screen app and Face ID have only been tested in simulated Chrome.
5. **Try live answers** from all four AIs. The tests use saved and scrambled examples.
6. **Move storage to IndexedDB** before a shelf is about a year old on iPhone. The app warns when space runs low.

## Settings checklist, once pull request 2 is ready

- [ ] Cloudflare, the Worker's build settings: set the root directory to `server`.
- [ ] Cloudflare, same page: check that the production branch is `main`. If it is, merging pull request 2 deploys the mailbox.
- [ ] GitHub, after the merge: switch the default branch from `build/v0.1` to `main`. Keep `build/v0.1`.
- [ ] GitHub: confirm the repo stays public, or make it private. On a free GitHub plan, going private takes the live page down.

## Left out on purpose

- `node_modules/`, `.shots/` (test screenshots) and `__pycache__/`: rebuilt by the commands above.
- Design explorations, early history and working files: kept privately, not needed to run or change the app.
- Secrets: there are none. The app has no API keys, and each shelf's key exists only on its readers' devices.

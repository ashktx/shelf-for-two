# Shelf for Two

One static page, `index.html`, plus `sw.js`, which keeps it working offline. No build, no runtime dependencies. `server/worker.js` is an optional mailbox on Cloudflare that passes locked records between two phones.

## Commands
- `npm test`: logic and mailbox tests. They read the script out of `index.html` and run the mailbox in Cloudflare's local simulator.
- `npm run seal`: rewrite the CSP script hashes and the mailbox address. Run after every script edit or the page will not start.
- `npm install && python3 test/two_phones.py`: full run as two phones, with accessibility scans and text contrast measured from the pixels.
- `python3 test/shared.py`: the shared shelf and login on several phones.
- `python3 test/attacks.py`: dead networks, odd names, old browsers, midnight, strangers, hostile messages and backups, a year of books. Add a case here for every bug found.

## Rules
- Text from an AI, a message, a backup or Open Library goes through `Core.cleanEntry` and enters the page through `h()` as text. Never use innerHTML.
- The message format is `{v:1, from, to, entry, results}`. Old messages and backups must keep opening.
- Never use the class name `back` outside `.face`. Buttons inside `.book` must not scale when pressed: Chrome drops the click.
- The light behind each screen comes from the book's cover. Its brightness is capped in the shader so white text stays readable. If you raise it, rerun the contrast check.
- Size books with `--w` and `--px`, never fixed pixels, so the main button stays in view on short phones.
- Change screens through `go()`, which carries books from one screen to the next. Everything that moves must stop when reduced motion is on.
- US English, no em dashes, WCAG 2.2 AA.
- `const SYNC` is the mailbox address. Empty hides sharing and login, and the app must work fully that way.
- The shelf's secret lives only in `s.sync.secret`, the `#join=` link, a login and a backup file. The mailbox sees the token made from it, never the secret. Never log or send it.
- Each reader writes only their own records. For your own records the shelf's version wins, or two devices of one reader overwrite each other forever.
- A link never joins a shelf without a tap. Only a login opens one directly.

- AI answers are never trusted to be valid JSON. `Core.parseAnswer` reads them loosely, and an unreadable one offers `Core.fixPrompt`. New junk from any AI goes into the parser tests first.
- Store cover numbers, never images.
- Browser storage holds about a year for two people on iPhone (`shortcut:` note at `save()`). Move to IndexedDB before the in-app warning shows.

## Security gate
No secrets. `npm audit` clean. CSP allows only hashed scripts, plus Open Library for covers and search, the mailbox, and `sw.js` from the same address. Known and accepted: anyone who has seen a message can read it and could copy its sender id. GitHub Pages cannot set HSTS, X-Content-Type-Options or frame headers; set them if the page moves to another host.

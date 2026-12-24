# Shelf for Two

One static page, `index.html`, plus `sw.js`, which keeps it working offline. No build, no server, no runtime dependencies.

## Commands
- `npm test`: logic tests. They read the script out of `index.html`.
- `npm run seal`: rewrite the CSP script hashes. Run after every script edit or the page will not start.
- `npm install && python3 test/two_phones.py`: full run as two phones, with accessibility scans and text contrast measured from the pixels.
- `python3 test/attacks.py`: dead networks, odd names, old browsers, midnight, strangers, hostile messages and backups, a year of books. Add a case here for every bug found.

## Rules
- Text from an AI, a message, a backup or Open Library goes through `Core.cleanEntry` and enters the page through `h()` as text. Never use innerHTML.
- The message format is `{v:1, from, to, entry, results}`. Old messages and backups must keep opening.
- Never use the class name `back` outside `.face`. Buttons inside `.book` must not scale when pressed: Chrome drops the click.
- The light behind each screen comes from the book's cover. Its brightness is capped in the shader so white text stays readable. If you raise it, rerun the contrast check.
- Size books with `--w` and `--px`, never fixed pixels, so the main button stays in view on short phones.
- Change screens through `go()`, which carries books from one screen to the next. Everything that moves must stop when reduced motion is on.
- US English, no em dashes, WCAG 2.2 AA.

- AI answers are never trusted to be valid JSON. `Core.parseAnswer` reads them loosely, and an unreadable one offers `Core.fixPrompt`. New junk from any AI goes into the parser tests first.
- Store cover numbers, never images.
- Browser storage holds about a year for two people on iPhone (`shortcut:` note at `save()`). Move to IndexedDB before the in-app warning shows.

## Security gate
No secrets. `npm audit` clean. CSP allows only hashed scripts, plus Open Library for covers and search, and `sw.js` from the same address. Known and accepted: anyone who has seen a message can read it and could copy its sender id. GitHub Pages cannot set HSTS, X-Content-Type-Options or frame headers; set them if the page moves to another host.

# Shelf for Two

Two people read a book a day each, teach it to each other at dinner, and keep every book on one shelf.

Shelf for Two is one web page. It uses the AI you already have (ChatGPT, Claude, Gemini, Grok or any other), and it is free.

## Start

Open the page, type two names, and send your partner the invite link. They tap it once, and from then on the books you each read show up on both phones. To see how it feels first, choose "Look around a sample shelf".

Save your login when the app offers it. It uses Face ID, a fingerprint or your screen lock, so there is no email and no password. On a new phone, tap Sign in and your whole shelf comes back.

On iPhone, open the page in Safari, tap Share, then Add to Home Screen. Open the app from there and tap Sign in, because iPhone keeps the Safari shelf and the Home Screen shelf apart.

## A day

1. **Pick a book.** Read two different books, or the same one. Flick through the covers and choose the edition you like.
2. **Have your AI research it.** The app writes the prompt. You send it in your own chat and paste the answer back. If the answer comes back in the wrong shape, the app gives you a message to paste that asks for it again.
3. **Keep one lesson and wrap the book.** Say why, and what might work for the other person.
4. **Send it.** The book goes to your shared shelf and stays wrapped until the other person finishes theirs.
5. **Unwrap and guess.** Slide the paper band off, guess which lesson they kept, then talk through three questions. Lay the phone flat and each of you can read them.

The next day asks two questions about the book you were taught. Older books come back from the shelf so you can teach them again.

## Bring your Goodreads list

On a computer, open Goodreads, then My Books, Import and export, Export Library. On the Shelf page, choose that file. Your Want to Read books then appear when you pick a book.

## Who can see your books

Only the two of you. Every pair has its own shelf, and strangers who use the same page each get their own.

- Your books are stored on your phones. A small mailbox on Cloudflare passes them between you.
- Your phone locks each book before it leaves, and the key is only in your invite link and your logins. The mailbox cannot read titles, notes, names or dates. It can see when a phone connects, from which internet address, and how large a record is.
- Keep the invite link and your backup files private. Anyone who has one can open your shelf.
- Stop sharing, on the Shelf page, deletes the shared copy. You both keep the books already on your phones. A shelf that nobody has added to for two years is deleted from the mailbox.
- If you lose your phones, logins, link and backups, nobody can recover the shelf.

Covers are not stored: the app keeps the number of each cover and loads the picture from [Open Library](https://openlibrary.org), which also answers title searches. After the first visit the page opens without a connection, and books cross over when it returns.

Pages published from one GitHub account share a web address, so another page of yours on GitHub Pages could read the shelf. If you publish other people's code there, give this app its own domain.

## Run your own copy

Fork the repo, then turn on GitHub Pages under Settings, Pages, using the `main` branch. That is all: your copy uses the same mailbox as this one.

To run your own mailbox too, you need a free Cloudflare account:

1. [![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/ashktx/shelf-for-two/tree/main/server)
2. Copy the address it gives you, which ends in `workers.dev`, into `const SYNC = ''` in `index.html`.
3. Run `npm run seal`.

Cloudflare's free plan allows 100,000 requests a day. Past that, sharing pauses until the next day and nothing is charged.

With `SYNC` left empty there is no mailbox and no login. Each book then travels inside a normal chat message, and anyone who has the message can read it. This also works if you download the repo and double-click `index.html`.

## Change it

`index.html` holds everything: styles, logic (`<script id="core">`) and screens (`<script id="ui">`). After editing a script, run `npm run seal`, which updates the page's security policy, then `npm test`. `python3 test/two_phones.py` plays a full day by message, `python3 test/shared.py` plays one on a shared shelf, and `python3 test/attacks.py` tries to break the app. The mailbox is `server/worker.js`.

## Credits

Covers and titles from Open Library. Covers on the welcome screen and the sample shelf from [Standard Ebooks](https://standardebooks.org), dedicated to the public domain under CC0. Typefaces: Hanken Grotesk and Young Serif, under the SIL Open Font License (see `fonts/`). Code under the MIT License.

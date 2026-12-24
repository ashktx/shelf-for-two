# Shelf for Two

Two people read a book a day each, teach it to each other at dinner, and keep every book on one shelf.

Shelf for Two is one web page. It uses the AI you already have (ChatGPT, Claude, Gemini, Grok or any other), and it is free.

## Start

Open the page, type two names, and pick a book. To see how it feels first, choose "Look around a sample shelf".

To run your own copy, download this repo and double-click `index.html`. To put your own copy online, fork the repo, then turn on GitHub Pages under Settings, Pages, using the `main` branch.

Both of you need to use the same web address, because each address keeps its own shelf.

On iPhone, open the page in Safari, tap Share, then Add to Home Screen, and start from there.

## A day

1. **Pick a book.** Read two different books, or the same one. Flick through the covers and choose the edition you like.
2. **Have your AI research it.** The app writes the prompt. You send it in your own chat and paste the answer back. If the answer comes back in the wrong shape, the app gives you a message to paste that asks for it again.
3. **Keep one lesson and wrap the book.** Say why, and what might work for the other person.
4. **Send it.** The book travels inside a normal chat message and stays wrapped until the other person finishes theirs.
5. **Unwrap and guess.** Slide the paper band off, guess which lesson they kept, then talk through three questions. Lay the phone flat and each of you can read them.

The next day asks two questions about the book you were taught. Older books come back from the shelf so you can teach them again.

## Bring your Goodreads list

On a computer, open Goodreads, then My Books, Import and export, Export Library. On the Shelf page, choose that file. Your Want to Read books then appear when you pick a book.

## Where your notes live

Your shelf is stored in your browser, and there is no server or account. Covers are not stored either: the app keeps the number of each cover and loads the picture from Open Library. A book without a cover gets one later, once its exact title is known. After the first visit the page also opens without a connection.

The message you send contains that day's book and your notes, so anyone who has the message can read it. The app contacts one outside service, [Open Library](https://openlibrary.org), to look up titles and covers. Use Save a backup on the Shelf page before you change phones or clear your browser. The app asks for one about once a month.

Pages published from one GitHub account share a web address, so another page of yours on GitHub Pages could read the shelf. If you publish other people's code there, give this app its own domain.

## Change it

`index.html` holds everything: styles, logic (`<script id="core">`) and screens (`<script id="ui">`). After editing a script, run `npm run seal`, which updates the page's security policy, then `npm test`. `python3 test/two_phones.py` plays a full day on two phones, and `python3 test/attacks.py` tries to break the app.

## Credits

Covers and titles from Open Library. Covers on the welcome screen and the sample shelf from [Standard Ebooks](https://standardebooks.org), dedicated to the public domain under CC0. Typefaces: Hanken Grotesk and Young Serif, under the SIL Open Font License (see `fonts/`). Code under the MIT License.

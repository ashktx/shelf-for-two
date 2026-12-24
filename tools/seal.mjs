// Rewrites the script hashes and the allowed addresses in the Content-Security-Policy. Run after editing any <script> in index.html.
import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

export function seal(html) {
  const hashes = [...html.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g)]
    .map(m => `'sha256-${createHash('sha256').update(m[1]).digest('base64')}'`);
  const mailbox = html.match(/const SYNC = '([^']*)'/)?.[1];
  return html.replace(/script-src [^;]*;/, `script-src ${hashes.join(' ')};`).replace(/connect-src [^;]*;/, `connect-src https://openlibrary.org${mailbox ? ' ' + new URL(mailbox).origin : ''};`);
}

if (process.argv[1] === new URL(import.meta.url).pathname) {
  const file = new URL('../index.html', import.meta.url);
  writeFileSync(file, seal(readFileSync(file, 'utf8')));
}

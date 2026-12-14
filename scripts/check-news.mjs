#!/usr/bin/env node
// Checks the news files before they are published:  npm run check:news
//  - every item has a -ja and an -en file;
//  - the ja file's title and summary are written in Japanese;
//  - the category is one of the fixed list (src/data/news-sectors.ts);
//  - duplicateOf points at an item that exists;
//  - warns about likely duplicates (same source link, or the same date
//    and many shared words) that are not marked with duplicateOf.
// Exits 1 on an error; warnings alone exit 0.
import { readdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const dir = 'src/content/news';
const sectorsSrc = readFileSync('src/data/news-sectors.ts', 'utf8');
const canonical = [...sectorsSrc.matchAll(/^\s+(?:'([^']+)'|(\w+)):\s+'[^']*',$/gm)].map((m) => m[1] ?? m[2]);
const aliases = [...sectorsSrc.matchAll(/^\s+(?:'([^']+)'|([^\s:]+)):\s+'([^']+)',$/gm)]
  .filter((m) => canonical.includes(m[3]))
  .map((m) => m[1] ?? m[2]);

const fm = (text) => {
  const m = text.match(/^---\n([\s\S]*?)\n---/);
  const out = {};
  if (!m) return out;
  for (const line of m[1].split('\n')) {
    const kv = line.match(/^(\w+):\s*(.*)$/);
    if (kv) out[kv[1]] = kv[2].replace(/^["']|["']$/g, '').replace(/\\"/g, '"');
  }
  return out;
};
const jaChars = (s) => (s.match(/[぀-ヿ一-鿿]/g) ?? []).length;
const latinChars = (s) => (s.match(/[A-Za-z]/g) ?? []).length;

const errors = [];
const warns = [];
const files = readdirSync(dir).filter((f) => f.endsWith('.md'));
const items = new Map();
for (const f of files) {
  const m = f.match(/^(.*)-(ja|en)\.md$/);
  if (!m) {
    errors.push(`${f}: file name must end in -ja.md or -en.md`);
    continue;
  }
  const data = fm(readFileSync(join(dir, f), 'utf8'));
  const it = items.get(m[1]) ?? {};
  it[m[2]] = data;
  items.set(m[1], it);
  if (data.lang !== m[2]) errors.push(`${f}: lang is "${data.lang}", file name says ${m[2]}`);
  if (!canonical.includes(data.sector) && !aliases.includes(data.sector))
    errors.push(`${f}: unknown sector "${data.sector}" (use one of: ${canonical.join(', ')})`);
  if (m[2] === 'ja') {
    for (const k of ['title', 'summary']) {
      const v = data[k] ?? '';
      if (jaChars(v) < 4 || latinChars(v) > jaChars(v) * 1.5) errors.push(`${f}: ${k} is not in Japanese: "${v.slice(0, 60)}"`);
    }
  }
}
for (const [slug, it] of items) {
  if (!it.ja) errors.push(`${slug}: missing -ja.md`);
  if (!it.en) errors.push(`${slug}: missing -en.md`);
  for (const l of ['ja', 'en']) {
    const d = it[l]?.duplicateOf;
    if (d && !items.has(d)) errors.push(`${slug}-${l}: duplicateOf "${d}" does not exist`);
  }
}

// Likely duplicates among items not already marked.
const live = [...items].filter(([, it]) => it.en && !it.en.duplicateOf);
const words = (s) => new Set((s.toLowerCase().match(/[a-z0-9.]{3,}/g) ?? []).filter((w) => !['the', 'and', 'for', 'with', 'from'].includes(w)));
const byUrl = new Map();
for (const [slug, it] of live) {
  const u = it.en.externalUrl;
  if (u && !/threads\.(net|com)\/@[^/]+\/?$/.test(u)) {
    if (byUrl.has(u)) warns.push(`same source link: ${byUrl.get(u)} and ${slug}`);
    else byUrl.set(u, slug);
  }
}
for (let i = 0; i < live.length; i++) {
  for (let j = i + 1; j < live.length; j++) {
    const [a, A] = live[i];
    const [b, B] = live[j];
    const days = Math.abs(new Date(A.en.date) - new Date(B.en.date)) / 864e5;
    if (days > 3) continue;
    const wa = words(`${A.en.title} ${A.en.summary}`);
    const wb = words(`${B.en.title} ${B.en.summary}`);
    const shared = [...wa].filter((w) => wb.has(w)).length;
    const score = shared / Math.min(wa.size, wb.size);
    if (score >= 0.6) warns.push(`possible duplicate (${Math.round(score * 100)}% shared words): ${a} and ${b}`);
  }
}

for (const w of warns) console.warn(`warning: ${w}`);
for (const e of errors) console.error(`error: ${e}`);
console.log(`${items.size} items checked: ${errors.length} errors, ${warns.length} warnings`);
process.exit(errors.length ? 1 : 0);

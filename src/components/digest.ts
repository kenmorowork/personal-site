// Helpers for the morning and evening digest editions.
import { getCollection, type CollectionEntry } from 'astro:content';
import type { Lang } from '../data/site';
import { newsSlug } from './labels';

export const digestSlug = (id: string) => id.replace(/-(ja|en)$/, '');
export const digestHref = (id: string, lang: Lang) => `/${lang}/news/digest/${digestSlug(id)}/`;
export const slotLabel = (slot: 'am' | 'pm', lang: Lang) =>
  lang === 'ja' ? (slot === 'am' ? '朝のまとめ' : '夕方のまとめ') : slot === 'am' ? 'Morning briefing' : 'Evening briefing';
/** Path of the link-card picture the generator writes for an edition. */
export const digestOgImage = (id: string) => `/og/digest/${id}.png`;

/** Editions in one language, newest first (evening before morning on the same day). */
export async function digestEditions(lang: Lang) {
  const all = await getCollection('digest', ({ data }) => data.lang === lang);
  return all.sort((a, b) => b.data.date.valueOf() - a.data.date.valueOf() || (a.data.slot === 'pm' ? -1 : 1));
}

/** The news entries an edition points at, in order. Unknown slugs are skipped. */
export async function digestItems(ed: CollectionEntry<'digest'>) {
  const news = await getCollection('news', ({ data }) => data.lang === ed.data.lang);
  const bySlug = new Map(news.map((n) => [newsSlug(n.id), n]));
  return ed.data.items
    .map((it) => {
      let n = bySlug.get(it.slug);
      // If an item was later marked as a duplicate, show the original instead.
      if (n?.data.duplicateOf) n = bySlug.get(n.data.duplicateOf);
      return n ? { entry: n, why: it.why } : null;
    })
    .filter((x): x is { entry: CollectionEntry<'news'>; why: string } => x !== null);
}

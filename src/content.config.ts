import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';
import { CANONICAL, toCanonicalSector } from './data/news-sectors';

// Content collections — the site's publishing layer.
// Every item is ONE Markdown file with frontmatter; pages render from
// these collections automatically. See AGENTS.md for the full rules.
//
// `lang` separates the Japanese and English trees: each item exists as
// a ja file and an en file, and each language's pages only show items
// in their own language.

const lang = z.enum(['ja', 'en']);

const news = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/news' }),
  schema: z.object({
    title: z.string(),
    date: z.coerce.date(),
    // One of the fixed categories in src/data/news-sectors.ts (old spellings
    // are mapped onto it). An unknown category fails the build.
    sector: z.string().transform((s, ctx) => {
      const c = toCanonicalSector(s);
      if (!c) {
        ctx.addIssue({ code: 'custom', message: `Unknown news sector "${s}". Use one of: ${CANONICAL.join(', ')}` });
        return z.NEVER;
      }
      return c;
    }),
    summary: z.string(),
    externalUrl: z.string(),
    lang,
    // Slug (without -ja/-en) of the earlier item this one repeats. A
    // duplicate is kept as a redirect to the original and left out of lists.
    duplicateOf: z.string().optional(),
  }),
});

// Morning and evening digest editions: 5-6 picked news items, each with a
// one-line "why it matters". Built by scripts/make-digest.mjs.
const digest = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/digest' }),
  schema: z.object({
    title: z.string(),
    date: z.coerce.date(),
    slot: z.enum(['am', 'pm']),
    lead: z.string(),
    items: z
      .array(z.object({ slug: z.string(), why: z.string() }))
      .min(3)
      .max(6),
    lang,
  }),
});

const reports = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/reports' }),
  schema: z.object({
    title: z.string(),
    company: z.string(),
    ticker: z.string(),
    sector: z.string(),
    date: z.coerce.date(),
    type: z.enum(['initiation', 'update']),
    externalUrl: z.string(),
    lang,
    // J-Core publishes no ratings or target prices (see /ja/policy/).
  }),
});

const portfolio = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/portfolio' }),
  schema: z.object({
    title: z.string(),
    date: z.coerce.date(),
    kind: z.string(),
    summary: z.string(),
    externalUrl: z.string(),
    lang,
  }),
});

const fieldnotes = defineCollection({
  loader: glob({ pattern: '**/*.md', base: './src/content/fieldnotes' }),
  schema: z.object({
    title: z.string(),
    titleEn: z.string().optional(),
    no: z.number(),
    group: z.enum(['industrials', 'materials', 'energy']),
    date: z.coerce.date(),
    lang,
  }),
});

export const collections = { news, digest, reports, portfolio, fieldnotes };

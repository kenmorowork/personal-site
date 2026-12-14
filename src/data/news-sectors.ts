// The one list of news categories. Every news file's `sector` must be one
// of CANONICAL, or an alias below that maps onto one. Anything else fails
// the build, so a new spelling can never create a new category by accident.
// To add a category, add it here with its Japanese label.

export const NEWS_SECTORS = {
  Semiconductors: '半導体',
  'AI & Data Centres': 'AI・データセンター',
  'Power & Energy': '電力・エネルギー',
  'Machinery & Heavy Industry': '機械・重工',
  'Materials & Chemicals': '素材・化学',
  'Macro & Policy': 'マクロ・政策',
  Markets: '市場',
  'China & Taiwan': '中国・台湾',
  'Consumer & Services': '消費・サービス',
  Technology: 'テクノロジー',
} as const;

export type NewsSector = keyof typeof NEWS_SECTORS;
export const CANONICAL = Object.keys(NEWS_SECTORS) as NewsSector[];

/** Older or alternative spellings, mapped onto the canonical list. */
export const SECTOR_ALIASES: Record<string, NewsSector> = {
  'AIDC / Neocloud': 'AI & Data Centres',
  AIDC: 'AI & Data Centres',
  'AI data centres': 'AI & Data Centres',
  'AI Data Centres': 'AI & Data Centres',
  AIデータセンター: 'AI & Data Centres',
  AIインフラ: 'AI & Data Centres',
  AI: 'AI & Data Centres',
  'AI & Semiconductors': 'AI & Data Centres',
  'Power & Optics': 'Power & Energy',
  Energy: 'Power & Energy',
  Machinery: 'Machinery & Heavy Industry',
  'Heavy Equipment': 'Machinery & Heavy Industry',
  'Machine tools': 'Machinery & Heavy Industry',
  'Machine Tools': 'Machinery & Heavy Industry',
  Robotics: 'Machinery & Heavy Industry',
  ロボティクス: 'Machinery & Heavy Industry',
  Space: 'Machinery & Heavy Industry',
  Construction: 'Machinery & Heavy Industry',
  Steel: 'Materials & Chemicals',
  Chemicals: 'Materials & Chemicals',
  Materials: 'Materials & Chemicals',
  Macro: 'Macro & Policy',
  Economy: 'Macro & Policy',
  Bonds: 'Macro & Policy',
  Earnings: 'Markets',
  'China / Taiwan': 'China & Taiwan',
  Services: 'Consumer & Services',
  'Services & Travel': 'Consumer & Services',
  'Consumer & Retail': 'Consumer & Services',
  Consumer: 'Consumer & Services',
  Retail: 'Consumer & Services',
  'Telecom & Media': 'Consumer & Services',
  Internet: 'Consumer & Services',
  Financials: 'Consumer & Services',
};

export const toCanonicalSector = (s: string): NewsSector | null => {
  const t = s.trim();
  if ((CANONICAL as string[]).includes(t)) return t as NewsSector;
  return SECTOR_ALIASES[t] ?? null;
};

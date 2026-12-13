// Brand tokens + frame geometry shared by every teaching reel. Scene code uses these, never ad-hoc colors.
// Palette: Memora's violet→blue brand pair is the primary "ink" of every diagram; amber is the one contrast accent
// (the thing that changed / the answer); red is reserved for "wrong" or "error"; green for "correct".
export const FPS = 30;
export const FRAME = { w: 1080, h: 1920 };
// Instagram overlays its own UI: keep text out of the top ~220 px and bottom ~330 px (caption, buttons, username),
// and out of the right-hand button column (x > 960) below y ≈ 1100.
export const SAFE = { top: 220, bottom: 1590, left: 60, right: 1020 };
export const C = {
  bg: '#070b18', ground: 'ground.jpg',   // the navy ground (public/ground.jpg, tools/make_ground.py); bg under it
  grid: '#1c2744', gridAxis: '#454b5c', line: '#2a3350',   // scaffolding: low value or low saturation, so fill_check never counts it
  text: '#fafafa', textSoft: '#e4e4e7', muted: '#a1a1aa', faint: '#52525b',
  violet: '#8b5cf6', violetL: '#a78bfa', blue: '#3b82f6', blueL: '#60a5fa',
  amber: '#fbbf24', red: '#f87171', green: '#34d399',
};
export const GRAD = `linear-gradient(90deg, ${C.violetL}, ${C.blueL})`;
export const FONT = 'Geist, sans-serif';
/** Titles, kicker and subtitle: Newsreader (OFL, public/newsreader*.woff2), the book voice of the look (FORMAT.md "The look"). */
export const SERIF = 'Newsreader, Georgia, serif';
// Type scale (px at 1080 wide). Nothing under 28 px: it's unreadable on a phone.
export const TYPE = { title: 76, kicker: 30, subtitle: 44, caption: 58, math: 72, label: 40, small: 32 };
// Layout bands (y, px). The title block (kicker, title, subtitle) starts at `title`; the diagram owns the stage under it;
// the caption sits below it, as in the format brief.
export const BAND = { title: 250, stage: { top: 520, bottom: 1330 }, caption: 1400, mark: 1525 };

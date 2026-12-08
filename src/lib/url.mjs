// サイト内リンクを base（GitHub Pages では /ATHENA/）付きで作る。
const BASE = (import.meta.env?.BASE_URL ?? '/').replace(/\/$/, '');

export function href(path = '/') {
  const p = path.startsWith('/') ? path : `/${path}`;
  return `${BASE}${p}` || '/';
}

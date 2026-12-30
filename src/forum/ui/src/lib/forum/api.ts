// One set of calls for every screen. Live mode (VITE_FORUM_API_URL set) asks the
// forum service; otherwise the stub answers, with the same rules.
import { live, liveApi } from './live.ts';
import { stubApi } from './stub.svelte.ts';

export const api = live ? liveApi : stubApi;
export { live };

// The platform UI, for links back (a Run page, the lesson, the catalogue).
export const PLATFORM = String(import.meta.env.VITE_PLATFORM_URL ?? 'http://localhost:5173').replace(/\/+$/, '');

export const errorText = (e: unknown) => (e instanceof Error ? e.message : String(e));

const fmt = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' });
const day = new Intl.DateTimeFormat('en-IN', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'Asia/Kolkata' });
export const when = (iso: string | null) => (iso ? fmt.format(new Date(iso)) : '');
export const date = (iso: string | null) => (iso ? day.format(new Date(iso)) : '');

// "3 hours ago", for lists.
export function ago(iso: string): string {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return 'just now';
  const units: [number, string][] = [[86400 * 30, 'month'], [86400, 'day'], [3600, 'hour'], [60, 'minute']];
  for (const [n, name] of units) if (s >= n) {
    const v = Math.floor(s / n);
    return v > 3 && name === 'day' && s > 86400 * 14 ? date(iso) : `${v} ${name}${v === 1 ? '' : 's'} ago`;
  }
  return 'just now';
}

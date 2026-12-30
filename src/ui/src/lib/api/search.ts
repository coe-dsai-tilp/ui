// Lesson search: POST /api/v1/search of the search service (the search repo,
// docs/api.md). It searches inside lessons; GET /courses still lists courses.
//
// VITE_SEARCH_URL is the base the service answers under, for example /api/v1.
// The service sends no CORS headers, so in development the Vite proxy forwards
// /api/v1/search to it (vite.config.ts). Without VITE_SEARCH_URL the API base is
// used, as in a deployment where both sit behind one host.
//
// VITE_SEARCH_MOCK=1 answers with sample results in the same shape, for building
// the page before the service runs. They never come from the service.
import { API, ApiError, authSnapshot, currentAuth } from './client.ts';

export const SEARCH = String(import.meta.env.VITE_SEARCH_URL ?? API).replace(/\/+$/, '');
export const mockSearch = import.meta.env.VITE_SEARCH_MOCK === '1';

export const MAX_QUESTION = 500;
const TIMEOUT_MS = 15000;

export type Anchor =
  | { page_start: number; page_end: number }
  | { slide: number }
  | { sheet: string; range: string }
  | { t_start: number; t_end: number }
  | null;

export type SearchMatch = { anchor: Anchor; snippet: string };

export type SearchItem = {
  course: { id: string; short?: string; code?: string; title: string };
  run: { id: string; short: string; name: string };
  item_id: string;
  title: string;
  kind: string;
  read: { allowed: boolean; via?: string; href?: string; expires_at?: string | null; reason?: string };
  matches: SearchMatch[];
};

export type SearchReply = { items: SearchItem[]; next_cursor: string | null };

// A place in a lesson, in words. One of the four anchor kinds, or the whole lesson.
export function anchorLabel(a: Anchor): string {
  if (!a) return 'Whole lesson';
  if ('page_start' in a) return a.page_start === a.page_end ? `Page ${a.page_start}` : `Pages ${a.page_start} to ${a.page_end}`;
  if ('slide' in a) return `Slide ${a.slide}`;
  if ('sheet' in a) return `Sheet ${a.sheet}, ${a.range}`;
  if ('t_start' in a) return `${clock(a.t_start)} to ${clock(a.t_end)}`;
  return 'Whole lesson';
}

function clock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = String(s % 60).padStart(2, '0');
  return h ? `${h}:${String(m).padStart(2, '0')}:${r}` : `${m}:${r}`;
}

// The question as the service checks it: trimmed, 1 to 500 characters.
export function checkQuestion(q: string): string {
  const t = q.trim();
  if (!t) return 'Write what to search for.';
  if ([...t].length > MAX_QUESTION) return `At most ${MAX_QUESTION} characters.`;
  return '';
}

export type Viewer = { signedIn: boolean; staff: boolean };

// run: optional, search in one run only (filter.run, by id or short form).
// Without it the body is exactly {filter: {q}, limit}.
export async function searchLessons(q: string, viewer: Viewer, limit = 10, run = ''): Promise<SearchReply> {
  const filter: { q: string; run?: string } = { q: q.trim() };
  if (run) filter.run = run;
  const body = { filter, limit };
  if (mockSearch) return sample(filter.q, viewer, limit, run);

  const auth = authSnapshot();
  const headers: Record<string, string> = { Accept: 'application/json', 'Content-Type': 'application/json' };
  if (auth.token) headers.Authorization = `Bearer ${auth.token}`;
  const timer = new AbortController();
  const stop = setTimeout(() => timer.abort(), TIMEOUT_MS);
  let res: Response;
  let text: string;
  try {
    res = await fetch(`${SEARCH}/search`, { method: 'POST', headers, body: JSON.stringify(body), cache: 'no-store', signal: timer.signal });
    text = await res.text();
  } catch {
    if (!currentAuth(auth)) throw superseded();
    if (timer.signal.aborted) throw new ApiError(0, { title: 'Search timed out', detail: `No answer from the search service within ${TIMEOUT_MS / 1000} seconds.` });
    throw new ApiError(0, { title: 'Search service not reachable', detail: `Could not connect to ${SEARCH}/search. Is the search service running?` });
  } finally {
    clearTimeout(stop);
  }
  if (!currentAuth(auth)) throw superseded();
  let data: unknown = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { title: text.slice(0, 200) };
    }
  }
  if (!res.ok) {
    const problem = new ApiError(res.status, (data as Record<string, unknown>) ?? {});
    const retry = res.headers.get('Retry-After');
    if (retry) problem.problem.retry_after = retry;
    throw problem;
  }
  const reply = data as SearchReply | null;
  if (!reply || !Array.isArray(reply.items)) throw new ApiError(0, { title: 'Unexpected answer', detail: 'The search service did not return a list of lessons.' });
  return reply;
}

const superseded = () => new ApiError(0, { title: 'Request superseded', detail: 'The account changed while the search was running.' });

// What a page shows for a problem of the search service (docs/api.md, Errors).
// It branches on `type`, never on the title.
export function searchError(e: unknown): string {
  if (!(e instanceof ApiError)) return String(e);
  switch (e.type) {
    case 'core-unavailable':
      return 'Search is unavailable right now, because Core did not answer. No results are shown.';
    case 'unauthenticated':
      return 'Your sign-in is no longer valid. Sign in again to search.';
    case 'user-suspended':
      return 'Your account is suspended, so you cannot search.';
    case 'onboarding-required':
      return 'Finish onboarding before you search.';
    case 'email-not-allowed':
    case 'user-erased':
      return e.detail || e.title;
    case 'rate-limited': {
      const after = e.problem.retry_after;
      return after ? `Too many searches. Try again in ${after} seconds.` : 'Too many searches. Try again in a minute.';
    }
    case 'validation': {
      const errors = (e.problem.errors as { message?: string }[] | undefined) ?? [];
      return errors[0]?.message ?? (e.detail || 'The question is not valid.');
    }
    default:
      return e.message;
  }
}

// Sample results for VITE_SEARCH_MOCK=1, in the shape of docs/api.md. A visitor
// gets the public lessons, a signed-in learner also the enrolled ones, and staff
// also the hidden one, as in the demonstration plan (pgdb#17).
type Sample = SearchItem & { audience: 'public' | 'enrolled' | 'staff' };
const course = { id: '00000000-0000-4000-8000-000000000001', short: 'intro-signals', code: 'a3f', title: 'Introduction to Signals (sample)' };
const run = { id: '00000000-0000-4000-8000-000000000002', short: 'a3f-0b2', name: 'January 2027 (sample)' };
const item = (n: string, title: string, kind: string, audience: Sample['audience'], via: string, matches: SearchMatch[]): Sample => ({
  course, run, item_id: `a3f-0b2-${n}`, title, kind, audience, matches,
  read: { allowed: true, via, href: `/api/v1/runs/a3f-0b2/items/a3f-0b2-${n}`, expires_at: null }
});
const SAMPLES: Sample[] = [
  item('01', 'What a signal is', 'pdf', 'public', 'public', [
    { anchor: { page_start: 1, page_end: 2 }, snippet: 'A signal is a quantity that changes with time, such as a voltage or a sound.' }
  ]),
  item('03', 'Sampling a signal', 'slides', 'public', 'preview', [
    { anchor: { slide: 4 }, snippet: 'Sampling takes the value of a signal at equal steps of time.' }
  ]),
  item('07', 'Sampling theorem', 'video', 'enrolled', 'gated', [
    { anchor: { t_start: 870, t_end: 960 }, snippet: 'When the rate is too low, the copies of the spectrum overlap, and that is aliasing.' },
    { anchor: { t_start: 1210, t_end: 1265 }, snippet: 'Sample at more than twice the highest frequency to avoid overlap.' }
  ]),
  item('08', 'Signal grades sheet', 'sheet', 'enrolled', 'gated', [
    { anchor: { sheet: 'Grades', range: 'A1:F40' }, snippet: 'Marks for the sampling exercises of each week.' }
  ]),
  item('09', 'Answers to the sampling quiz', 'pdf', 'staff', 'staff', [
    { anchor: null, snippet: 'Worked answers for the staff, hidden from learners.' }
  ])
];

async function sample(q: string, viewer: Viewer, limit: number, inRun = ''): Promise<SearchReply> {
  await new Promise((r) => setTimeout(r, 150));
  const words = q.toLowerCase().split(/\W+/).filter((w) => w.length > 2);
  const sees = (s: Sample) => s.audience === 'public' || (s.audience === 'enrolled' && viewer.signedIn) || (s.audience === 'staff' && viewer.staff);
  // A run that does not exist, or that the caller may not see, gives an empty list.
  if (inRun && inRun !== run.short && inRun !== run.id) return { items: [], next_cursor: null };
  const hits = SAMPLES.filter(sees).filter((s) => {
    const text = `${s.title} ${s.matches.map((m) => m.snippet).join(' ')}`.toLowerCase();
    return words.some((w) => text.includes(w));
  });
  return { items: hits.slice(0, limit).map(({ audience: _, ...rest }) => rest), next_cursor: null };
}

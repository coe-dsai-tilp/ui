// Links from the platform UI to the forum's own app (src/forum/ui), as
// docs/forum/ui.md ("Links from the platform UI") asks: a Run's discussions, a
// content report for a lesson, and the grievance form. Live mode only: set
// VITE_FORUM_UI_URL (for example http://localhost:5174, the forum UI's dev
// server). Without it the links are not shown. Stub mode keeps its own links.
export const FORUM_UI = String(import.meta.env.VITE_FORUM_UI_URL ?? '').replace(/\/+$/, '');

export const forumLinks = {
  discussion: (run: { short: string }) => `${FORUM_UI}/runs/${encodeURIComponent(run.short)}/discussions`,
  problem: (run: { short: string }, item: string) => `${FORUM_UI}/report-problem?run=${encodeURIComponent(run.short)}&item=${encodeURIComponent(item)}`,
  grievance: `${FORUM_UI}/grievances/new`
};

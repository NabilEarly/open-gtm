import raw from "../data/data.json";

export type Missing = { available: false; why: string };
export type Tally = { answers: number; judged: number; named: number; cited: number; pulled: number; recommended: number; first: number };
export type AiWeek = { week: string; total: Tally; engines: Record<string, Tally>; cost_usd: number };
export type AiMark = { named: boolean; cited: boolean; recommended: boolean; position: number | null; judged: boolean };
export type AiQuestion = { key: string; question: string; engines: Record<string, AiMark>; recommended_by: number; judged_by: number; instead: string[] };
export type Ai = {
  available: true; own: string; source: string; read: string; engine_names: Record<string, string>; weeks: AiWeek[];
  questions: AiQuestion[]; instead: { name: string; count: number }[]; share_of_voice: { name: string; count: number; share: number }[]; open_ground: number;
};
export type Apps = { available: true; source: string; read: string; runs: { run: string; scored: string; engines: Record<string, { recommended: number; of: number }> }[] };
export type Brave = { available: true; source: string; read: string; questions: { id: string; question: string; rank: number | null; previous: number | null }[] };
export type Metric = { now: number | null; before: number | null };
export type Search = { available: true; source: string; read: string; latest: Record<string, Metric>; history: ({ date: string } & Record<string, number | null>)[] };
export type SignupWeek = { week: string; signups: number; activated: number; by_source: Record<string, number> };
export type Signups = { available: true; source: string; read: string; sources: string[]; weeks: SignupWeek[] };
export type Task = { task: string; last: string; status: string; detail: string; runs: number };
export type Runs = { available: true; source: string; read: string; tasks: Task[]; days: { date: string; count: number }[] };
export type Gate = { channel: string; tracking: string; passed_on: string | null; closes_on: string | null; open: boolean };
export type Hold = { hold: string; owner: string; expires: string; expired: boolean };
export type Data = {
  version: number; sample: boolean; generated: string; company: { name: string; website: string; timezone: string };
  ai: Ai | Missing; apps: Apps | Missing; brave: Brave | Missing; search: Search | Missing; signups: Signups | Missing; runs: Runs | Missing;
  gates: Gate[]; holds: Hold[];
};

export const data = raw as unknown as Data;

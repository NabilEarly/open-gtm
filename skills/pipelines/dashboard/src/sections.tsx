import { ArrowRight, AtSign, CalendarClock, Gauge as GaugeIcon, Link2, ListChecks, MousePointerClick, ShieldCheck, Sparkles, TrendingUp, Trophy, UserPlus } from "lucide-react";
import type { ReactNode } from "react";
import { ActivityHeatmap } from "./components/arc/activity-heatmap/activity-heatmap";
import { Badge, type BadgeTone } from "./components/arc/badge/badge";
import { DonutChart } from "./components/arc/donut-chart/donut-chart";
import { Gauge } from "./components/arc/gauge/gauge";
import { LineChart } from "./components/arc/line-chart/line-chart";
import { SortableDataTable } from "./components/arc/sortable-data-table/sortable-data-table";
import { Sparkline } from "./components/arc/sparkline/sparkline";
import type { Ai, Apps, Brave, Data, Missing as MissingData, Runs, Search, Signups } from "./data";
import { change, day, dayShort, num, share, short, weekOf } from "./format";
import { Bar, Card, Delta, Missing } from "./ui";
import styles from "./app.module.css";

const SERIES = ["var(--series-1)", "var(--series-2)", "var(--series-3)", "var(--series-4)", "var(--series-5)"];
const OTHER = "var(--text-muted)";
const ENGINE_ORDER = ["openai", "anthropic", "perplexity", "gemini"];
const APP_NAMES: Record<string, string> = { chatgpt: "ChatGPT", "google-ai-mode": "Google AI Mode", copilot: "Copilot", perplexity: "Perplexity", claude: "Claude", gemini: "Gemini" };
const AI_SOURCES = /chatgpt|openai|claude|anthropic|perplexity|gemini|copilot/;

const ready = <T extends { available: boolean }>(section: T | MissingData): section is T => section.available;
const engines = (ai: Ai) => Object.keys(ai.engine_names).sort((a, b) => rank(a) - rank(b));
const rank = (engine: string) => (ENGINE_ORDER.indexOf(engine) + 1 || 99);
const colorOf = (ai: Ai, engine: string) => SERIES[engines(ai).indexOf(engine) % SERIES.length]!;
const appName = (key: string) => APP_NAMES[key] ?? key.replace(/-/g, " ");

function Kpi({ icon, label, value, sub, delta, better, trend, labels, foot, href }: {
  icon: ReactNode; label: string; value: string; sub: string; delta?: string; better?: "up" | "down";
  trend?: number[]; labels?: string[]; foot: string; href: string;
}) {
  return (
    <article className={styles.kpi}>
      <div className={styles.kpiHead}><span aria-hidden="true">{icon}</span>{label}</div>
      <div className={styles.kpiRow}>
        <div className={styles.kpiNumbers}>
          <div className={styles.kpiLine}><strong className={styles.kpiValue}>{value}</strong>{delta && <Delta text={delta} better={better} />}</div>
          <p className={styles.kpiSub}>{sub}</p>
        </div>
        {trend && trend.length > 1 && <div className={styles.kpiSpark}><Sparkline data={trend} labels={labels} label={`${trend.length} weeks`} change="" height={56} width={150} /></div>}
      </div>
      <a className={styles.kpiFoot} href={href}><span>{foot}</span><ArrowRight size={15} strokeWidth={1.75} aria-hidden="true" /></a>
    </article>
  );
}

export function Kpis({ data }: { data: Data }) {
  const { ai, search, signups } = data;
  const cards: ReactNode[] = [];
  if (ready(ai)) {
    const weeks = ai.weeks, now = weeks[weeks.length - 1]!.total, before = weeks[weeks.length - 2]?.total;
    const rate = share(now.recommended, now.judged), was = before ? share(before.recommended, before.judged) : null;
    cards.push(<Kpi key="rec" icon={<Sparkles size={15} strokeWidth={1.75} />} label="Recommended by AI" value={`${rate}%`}
      sub={`${now.recommended} of ${now.judged} answers, ${weekOf(ai.read, "week")}`} delta={change(rate, was, " pts")}
      trend={weeks.map(w => share(w.total.recommended, w.total.judged))} labels={weeks.map(w => weekOf(w.week))} foot="AI answer panel" href="#ai" />);
    const cited = share(now.cited, now.answers), citedBefore = before ? share(before.cited, before.answers) : null;
    cards.push(<Kpi key="cited" icon={<Link2 size={15} strokeWidth={1.75} />} label="Answers citing your site" value={`${cited}%`}
      sub={`${now.cited} of ${now.answers} answers link to you`} delta={change(cited, citedBefore, " pts")}
      trend={weeks.map(w => share(w.total.cited, w.total.answers))} labels={weeks.map(w => weekOf(w.week))} foot="AI answer panel" href="#ai" />);
  } else {
    cards.push(<Kpi key="rec" icon={<Sparkles size={15} strokeWidth={1.75} />} label="Recommended by AI" value="not read" sub={ai.why} foot="AI answer panel" href="#ai" />);
  }
  if (ready(search)) {
    const clicks = search.latest.clicks;
    cards.push(<Kpi key="clicks" icon={<MousePointerClick size={15} strokeWidth={1.75} />} label="Google clicks, 7 days" value={num(clicks?.now)}
      sub={`${num(search.latest.impressions?.now)} impressions`} delta={change(clicks?.now, clicks?.before)}
      trend={search.history.map(h => Number(h.clicks ?? 0))} labels={search.history.map(h => day(h.date))} foot="Search Console" href="#search" />);
  } else {
    cards.push(<Kpi key="clicks" icon={<MousePointerClick size={15} strokeWidth={1.75} />} label="Google clicks, 7 days" value="not read" sub={search.why} foot="Search Console" href="#search" />);
  }
  if (ready(signups)) {
    const weeks = signups.weeks, now = weeks[weeks.length - 1]!, before = weeks[weeks.length - 2];
    cards.push(<Kpi key="signups" icon={<UserPlus size={15} strokeWidth={1.75} />} label="Signups last week" value={num(now.signups)}
      sub={`${now.activated} activated, ${weekOf(now.week, "week")}`} delta={change(now.signups, before?.signups)}
      trend={weeks.map(w => w.signups)} labels={weeks.map(w => weekOf(w.week))} foot="Signups by first touch" href="#signups" />);
  } else {
    cards.push(<Kpi key="signups" icon={<UserPlus size={15} strokeWidth={1.75} />} label="Signups last week" value="not read" sub={signups.why} foot="Signups by first touch" href="#signups" />);
  }
  return <div id="overview" className={styles.kpis}>{cards}</div>;
}

export function AiAnswers({ ai, apps }: { ai: Ai | MissingData; apps: Apps | MissingData }) {
  if (!ready(ai)) return <Card id="ai" icon={<Sparkles size={16} strokeWidth={1.75} />} title="AI answers" wide><Missing why={ai.why} /></Card>;
  const week = ai.weeks[ai.weeks.length - 1]!;
  const rate = share(week.total.recommended, week.total.judged);
  const runs = ready(apps) ? apps.runs : [];
  const app = runs[runs.length - 1], appBefore = runs[runs.length - 2];
  return (
    <Card id="ai" icon={<Sparkles size={16} strokeWidth={1.75} />} title="AI answers" meta={weekOf(week.week)} source={ai.source} wide>
      <div className={styles.aiGrid}>
        <div className={styles.gaugeWrap}>
          <Gauge value={rate} label="Recommended" detail={`${week.total.recommended} of ${week.total.judged} answers`} />
        </div>
        <div className={styles.engines}>
          <div className={styles.engineHead}>
            <span>Named <strong>{week.total.named}</strong></span>
            <span>Cited <strong>{week.total.cited}</strong></span>
            <span>Recommended first <strong>{week.total.first}</strong></span>
          </div>
          {engines(ai).map(engine => {
            const t = week.engines[engine]!;
            return (
              <div key={engine} className={styles.engine}>
                <div className={styles.engineLine}>
                  <span className={styles.engineName}><i style={{ background: colorOf(ai, engine) }} />{ai.engine_names[engine]}</span>
                  <span className={styles.engineCounts}>
                    <span title="Answers that name you"><AtSign size={13} strokeWidth={1.75} aria-label="named" />{t.named}</span>
                    <span title="Answers that cite your site"><Link2 size={13} strokeWidth={1.75} aria-label="cited" />{t.cited}</span>
                    <span className={styles.engineRec}>{t.recommended} of {t.judged}</span>
                  </span>
                </div>
                <Bar value={t.recommended} of={t.judged} color={colorOf(ai, engine)} />
              </div>
            );
          })}
        </div>
      </div>
      {app && (
        <div className={styles.apps}>
          <span className={styles.appsLabel}>In the apps buyers use, {day(app.scored)}</span>
          {Object.entries(app.engines).map(([key, v]) => {
            const prev = appBefore?.engines[key];
            return (
              <span key={key} className={styles.app}>
                {appName(key)} <strong>{v.recommended} of {v.of}</strong>
                {prev && <Delta text={change(v.recommended, prev.recommended)} />}
              </span>
            );
          })}
        </div>
      )}
    </Card>
  );
}

const SEARCH_ROWS: { key: string; label: string; better: "up" | "down" }[] = [
  { key: "clicks", label: "Clicks, 7 days", better: "up" },
  { key: "impressions", label: "Impressions, 7 days", better: "up" },
  { key: "position", label: "Average position", better: "down" },
  { key: "indexed", label: "Pages indexed", better: "up" },
  { key: "discovered", label: "Discovered, not indexed", better: "down" },
  { key: "not_indexed", label: "Not indexed", better: "down" },
];

export function SearchCard({ search }: { search: Search | MissingData }) {
  if (!ready(search)) return <Card id="search" icon={<TrendingUp size={16} strokeWidth={1.75} />} title="Search"><Missing why={search.why} /></Card>;
  return (
    <Card id="search" icon={<TrendingUp size={16} strokeWidth={1.75} />} title="Search" meta={day(search.read)} source={search.source}>
      <dl className={styles.rows}>
        {SEARCH_ROWS.filter(r => search.latest[r.key]).map(r => {
          const m = search.latest[r.key]!;
          return (
            <div key={r.key} className={styles.row}>
              <dt>{r.label}</dt>
              <dd><strong>{num(m.now)}</strong><Delta text={change(m.now, m.before)} better={r.better} /></dd>
            </div>
          );
        })}
      </dl>
    </Card>
  );
}

export function AiTrend({ ai }: { ai: Ai | MissingData }) {
  if (!ready(ai)) return null;
  const data = ai.weeks.map(w => ({
    key: w.week, label: weekOf(w.week), axisLabel: dayShort(w.week),
    values: Object.fromEntries(engines(ai).map(e => [e, w.engines[e] ? share(w.engines[e]!.recommended, w.engines[e]!.judged) : undefined])),
  }));
  const series = engines(ai).map(e => ({ key: e, label: ai.engine_names[e]!, color: colorOf(ai, e), area: false }));
  return (
    <Card icon={<GaugeIcon size={16} strokeWidth={1.75} />} title="Recommended, by engine" meta="Share of answers, weekly" source={`gtm/aeo/panel/, ${ai.weeks.length} weeks`} wide>
      <LineChart label="Share of answers that recommend you" data={data} series={series} unit="%" height={330}
        formatValue={v => `${v}%`} formatTick={v => `${v}%`} />
    </Card>
  );
}

export function Instead({ ai }: { ai: Ai | MissingData }) {
  if (!ready(ai)) return null;
  let next = 1;
  const donut = ai.share_of_voice.map(v => ({
    key: v.name, label: v.name, value: v.count,
    color: v.name === ai.own ? "var(--accent)" : SERIES[next++ % SERIES.length],
  }));
  return (
    <Card icon={<Trophy size={16} strokeWidth={1.75} />} title="Who AI recommends" meta="This week" source={ai.source}>
      <DonutChart data={donut} label="Recommendations by product" totalLabel="Recommendations" size={180} thickness={22} legendAction="select" />
      {ai.instead.length > 0 && (
        <p className={styles.note}>
          Recommended where you were not: {ai.instead.slice(0, 3).map(i => `${i.name} (${i.count})`).join(", ")}.
          {ai.open_ground > 0 && ` ${ai.open_ground} answers recommended no product at all.`}
        </p>
      )}
    </Card>
  );
}

export function SignupsCard({ signups }: { signups: Signups | MissingData }) {
  if (!ready(signups)) return <Card id="signups" icon={<UserPlus size={16} strokeWidth={1.75} />} title="Signups by first touch" wide><Missing why={signups.why} /></Card>;
  const weeks = signups.weeks, now = weeks[weeks.length - 1]!, before = weeks[weeks.length - 2];
  const fromAi = (w: typeof now) => Object.entries(w.by_source).filter(([s]) => AI_SOURCES.test(s)).reduce((a, [, c]) => a + c, 0);
  const noSource = (w: typeof now) => w.by_source["(no source)"] ?? 0;
  const color = (s: string, i: number) => (s === "other" || s === "(no source)" ? OTHER : SERIES[i % SERIES.length]!);
  const data = weeks.map(w => ({ key: w.week, label: weekOf(w.week), axisLabel: dayShort(w.week), values: { ...w.by_source } }));
  const series = signups.sources.map((s, i) => ({ key: s, label: s, color: color(s, i), area: false }));
  const stats = [
    { label: "Signups", value: now.signups, delta: change(now.signups, before?.signups), better: "up" as const },
    { label: "Activated", value: now.activated, delta: change(now.activated, before?.activated), better: "up" as const },
    { label: "From AI assistants", value: fromAi(now), delta: before ? change(fromAi(now), fromAi(before)) : "", better: "up" as const },
    { label: "No source recorded", value: noSource(now), delta: before ? change(noSource(now), noSource(before)) : "", better: "down" as const },
  ];
  return (
    <Card id="signups" icon={<UserPlus size={16} strokeWidth={1.75} />} title="Signups by first touch" meta={weekOf(now.week)} source={signups.source} read={signups.read} wide>
      <div className={styles.stats}>
        {stats.map(s => (
          <div key={s.label} className={styles.stat}>
            <span>{s.label}</span>
            <div><strong>{short(s.value)}</strong><Delta text={s.delta} better={s.better} /></div>
          </div>
        ))}
      </div>
      <LineChart label="Signups by first-touch source" data={data} series={series} height={330} />
    </Card>
  );
}

type QuestionRow = { id: string; question: string; marks: string; recommended: number; instead: string; brave: number };

export function Questions({ ai, brave }: { ai: Ai | MissingData; brave: Brave | MissingData }) {
  if (!ready(ai)) return null;
  const ranks = new Map(ready(brave) ? brave.questions.map(q => [q.id, q]) : []);
  const order = engines(ai);
  const rows: QuestionRow[] = ai.questions.map(q => ({
    id: q.key, question: q.question, marks: q.key, recommended: q.recommended_by,
    instead: q.instead.slice(0, 2).join(", ") || "no product", brave: ranks.get(q.key)?.rank ?? 99,
  }));
  const byKey = new Map(ai.questions.map(q => [q.key, q]));
  return (
    <Card id="questions" icon={<ListChecks size={16} strokeWidth={1.75} />} title="Buyer questions" meta={`${rows.length} questions`}
      source={`${ai.source}${ready(brave) ? `; Brave ranks from ${brave.source}, read ${day(brave.read)}` : ""}`} full>
      <div className={styles.tableScroll}>
        <SortableDataTable<QuestionRow> rows={rows} rowKey="id" caption="Buyer questions and who answers them" itemName={{ one: "question", other: "questions" }}
          defaultSort={{ key: "recommended", direction: "desc" }}
          columns={[
            { key: "question", label: "Question", sortable: true, render: v => <span className={styles.question}>{String(v)}</span> },
            { key: "marks", label: "Engines", width: 120, render: v => (
              <span className={styles.marks}>
                {order.map(e => {
                  const m = byKey.get(String(v))?.engines[e];
                  const state = !m ? "none" : m.recommended ? "recommended" : m.cited ? "cited" : m.named ? "named" : "none";
                  return <i key={e} data-state={state} style={{ color: colorOf(ai, e) }} title={`${ai.engine_names[e]}: ${state === "none" ? "not named" : state}`} />;
                })}
              </span>
            ) },
            { key: "recommended", label: "Recommended by", numeric: true, sortable: true, width: 130, render: (v, row) => `${v} of ${byKey.get(row.id)?.judged_by ?? 0}` },
            { key: "instead", label: "Picked instead", render: v => <span className={styles.muted}>{String(v)}</span> },
            { key: "brave", label: "Brave rank", numeric: true, sortable: true, width: 110, render: (v, row) => {
              const r = ranks.get(row.id);
              if (!r) return <span className={styles.muted}>not read</span>;
              if (r.rank == null) return <span className={styles.muted}>not in top 10</span>;
              return <span className={styles.rank}>{r.rank}{r.previous != null && <Delta text={change(r.rank, r.previous)} better="down" />}</span>;
            } },
          ]} />
      </div>
      <p className={styles.legend}>
        <span><i data-state="recommended" /> recommended</span><span><i data-state="cited" /> cited, not recommended</span>
        <span><i data-state="named" /> named only</span><span><i data-state="none" /> not named</span>
      </p>
    </Card>
  );
}

const STATUS: Record<string, BadgeTone> = { done: "success", stopped: "warning", failed: "danger", running: "info", unknown: "neutral" };

export function RunsCard({ runs }: { runs: Runs | MissingData }) {
  if (!ready(runs)) return <Card id="pipelines" icon={<CalendarClock size={16} strokeWidth={1.75} />} title="Scheduled runs" full><Missing why={runs.why} /></Card>;
  return (
    <Card id="pipelines" icon={<CalendarClock size={16} strokeWidth={1.75} />} title="Scheduled runs" meta={`${runs.tasks.length} tasks`} source={`Run records in ${runs.source}`} read={runs.read} full>
      <div className={styles.runsGrid}>
        <div className={styles.heatmap}>
          <ActivityHeatmap days={runs.days} label="Scheduled runs per day" period="the last 26 weeks" unit={{ one: "run", other: "runs" }} weekStartsOn={1} locale="en-GB" />
        </div>
        <ul className={styles.tasks}>
          {runs.tasks.map(t => (
            <li key={t.task}>
              <span className={styles.taskName}>{t.task}</span>
              <span className={styles.muted}>{dayShort(t.last)} {t.last.slice(11)}</span>
              <Badge tone={STATUS[t.status] ?? "neutral"} size="sm" dot title={t.detail}>{t.status}</Badge>
            </li>
          ))}
        </ul>
      </div>
    </Card>
  );
}

export function Gates({ data }: { data: Data }) {
  const today = data.generated;
  return (
    <Card icon={<ShieldCheck size={16} strokeWidth={1.75} />} title="Tracking gates and holds" meta={`${data.gates.filter(g => g.open).length} of ${data.gates.length} open`} source="gtm/profile.md" read={today}>
      <ul className={styles.gates}>
        {data.gates.map(g => (
          <li key={g.channel}>
            <span>{g.channel}</span>
            {g.open
              ? <Badge tone={g.closes_on && g.closes_on <= addDays(today, 7) ? "warning" : "success"} size="sm" dot>open until {dayShort(g.closes_on!)}</Badge>
              : <Badge tone="neutral" size="sm" dot>{g.tracking === "passed" ? "re-test due" : "test not passed"}</Badge>}
          </li>
        ))}
      </ul>
      {data.holds.length > 0 && (
        <ul className={styles.holds}>
          {data.holds.map(h => <li key={h.hold}><strong>{h.hold}</strong> <span className={styles.muted}>{h.owner}, {h.expired ? "expired" : "until"} {h.expires ? day(h.expires) : "lifted"}</span></li>)}
        </ul>
      )}
    </Card>
  );
}

function addDays(iso: string, days: number) {
  const d = new Date(`${iso}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

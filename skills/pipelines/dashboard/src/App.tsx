import { useEffect, useState } from "react";
import { CalendarClock, LayoutDashboard, ListChecks, Moon, Sparkles, Sun, TrendingUp, UserPlus } from "lucide-react";
import { data } from "./data";
import { day } from "./format";
import { AiAnswers, AiTrend, Gates, Instead, Kpis, Questions, RunsCard, SearchCard, SignupsCard } from "./sections";
import styles from "./app.module.css";

const NAV = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "ai", label: "AI answers", icon: Sparkles },
  { id: "search", label: "Search", icon: TrendingUp },
  { id: "signups", label: "Signups", icon: UserPlus },
  { id: "questions", label: "Buyer questions", icon: ListChecks },
  { id: "pipelines", label: "Scheduled runs", icon: CalendarClock },
];

export function App() {
  const [theme, setTheme] = useState<"dark" | "light">(() => (new URLSearchParams(window.location.search).get("theme") === "light" ? "light" : "dark"));
  const [active, setActive] = useState("overview");
  useEffect(() => { document.documentElement.dataset.theme = theme; }, [theme]);
  useEffect(() => {
    const seen = new Map<string, boolean>();
    const observer = new IntersectionObserver(entries => {
      for (const e of entries) seen.set(e.target.id, e.isIntersecting);
      const first = NAV.find(n => seen.get(n.id));
      if (first) setActive(first.id);
    }, { rootMargin: "-20% 0px -60% 0px" });
    for (const n of NAV) { const el = document.getElementById(n.id); if (el) observer.observe(el); }
    return () => observer.disconnect();
  }, []);
  const name = data.company.name || "Your company";
  const site = (data.company.website || "").replace(/^https?:\/\//, "").replace(/\/$/, "");

  return (
    <div className={styles.shell}>
      <aside className={styles.sidebar}>
        <div className={styles.brand}>
          <span className={styles.logo} aria-hidden="true">{name.slice(0, 1)}</span>
          <span><strong>{name}</strong>{site && <small>{site}</small>}</span>
        </div>
        <nav className={styles.nav} aria-label="Sections">
          {NAV.map(({ id, label, icon: Icon }) => (
            <a key={id} href={`#${id}`} aria-current={active === id ? "true" : undefined} onClick={() => setActive(id)}>
              <Icon size={17} strokeWidth={1.75} aria-hidden="true" />{label}
            </a>
          ))}
        </nav>
        <div className={styles.sideFoot}>
          {data.sample && <p className={styles.sample}>Sample data for a made-up company. Your own numbers replace it on the first build.</p>}
          <p>Built from the files in <code>gtm/</code> on {day(data.generated)}. Nothing here is estimated.</p>
          <p>Made with open-gtm. Charts from Arc UI.</p>
        </div>
      </aside>

      <main className={styles.main}>
        <header className={styles.top}>
          <div>
            <h1>Go-to-market</h1>
            <p>Where buyers find {name}: AI answers, search and signups, in one place.</p>
          </div>
          <div className={styles.topTools}>
            <span className={styles.updated}>Updated {day(data.generated)}</span>
            <button type="button" className={styles.theme} onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
              {theme === "dark" ? <Sun size={16} strokeWidth={1.75} aria-hidden="true" /> : <Moon size={16} strokeWidth={1.75} aria-hidden="true" />}
            </button>
          </div>
        </header>

        <Kpis data={data} />
        <div className={styles.grid}>
          <AiAnswers ai={data.ai} apps={data.apps} />
          <SearchCard search={data.search} />
          <AiTrend ai={data.ai} />
          <Instead ai={data.ai} />
          <SignupsCard signups={data.signups} />
          <Gates data={data} />
          <Questions ai={data.ai} brave={data.brave} />
          <RunsCard runs={data.runs} />
        </div>
      </main>
    </div>
  );
}

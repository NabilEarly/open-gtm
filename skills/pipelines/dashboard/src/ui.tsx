import type { ReactNode } from "react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import { day } from "./format";
import styles from "./app.module.css";

export function Card({ id, icon, title, meta, children, source, read, wide, full }: {
  id?: string; icon: ReactNode; title: string; meta?: ReactNode; children: ReactNode; source?: string; read?: string; wide?: boolean; full?: boolean;
}) {
  return (
    <section id={id} className={[styles.card, wide && styles.wide, full && styles.full].filter(Boolean).join(" ")} aria-label={title}>
      <header className={styles.cardHead}>
        <span className={styles.cardIcon} aria-hidden="true">{icon}</span>
        <h2>{title}</h2>
        {meta && <span className={styles.cardMeta}>{meta}</span>}
      </header>
      <div className={styles.cardBody}>{children}</div>
      {source && <footer className={styles.cardFoot}>{source}{read ? `, read ${day(read)}` : ""}</footer>}
    </section>
  );
}

export function Delta({ text, better = "up" }: { text: string; better?: "up" | "down" }) {
  if (!text) return null;
  const up = text.startsWith("+"), down = text.startsWith("-");
  const good = (up && better === "up") || (down && better === "down");
  const tone = !up && !down ? "flat" : good ? "good" : "bad";
  const Icon = up ? ArrowUpRight : down ? ArrowDownRight : Minus;
  return (
    <span className={styles.delta} data-tone={tone}>
      <Icon size={13} strokeWidth={2} aria-hidden="true" />
      {text}
    </span>
  );
}

export function Missing({ why }: { why: string }) {
  return <p className={styles.missing}>Not read yet: {why}.</p>;
}

export function Bar({ value, of, color }: { value: number; of: number; color: string }) {
  const width = of ? Math.max(value ? 3 : 0, (value / of) * 100) : 0;
  return (
    <span className={styles.bar} role="img" aria-label={`${value} of ${of}`}>
      <span style={{ width: `${width}%`, background: color }} />
    </span>
  );
}

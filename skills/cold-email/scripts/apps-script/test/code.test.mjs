// Offline tests for Code.gs: run with `node --test`. No network, no Google account.
import { test } from "node:test";
import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const SOURCE = fs.readFileSync(path.join(here, "..", "Code.gs"), "utf8");
const ME = "maya@ledgerloop.example";
const HEADER = ["Sent", "Status", "Name", "Company", "Work email", "Subject", "Email 1", "Email 2 (follow-up)", "Sent on", "Follow-up on", "Reply", "Order", "Evidence"];
const DRAFT_HEADER = ["Work email", "Subject", "Email 1", "Email 2 (follow-up)", "Evidence"];

function formatDate(date, tz, pattern) {
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en-US", {
    timeZone: tz, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false, weekday: "short",
  }).formatToParts(date).map((p) => [p.type, p.value]));
  const hour = parts.hour === "24" ? "00" : parts.hour;
  if (pattern === "H") return String(Number(hour));
  if (pattern === "m") return String(Number(parts.minute));
  if (pattern === "u") return String({ Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6, Sun: 7 }[parts.weekday]);
  return pattern.replace("yyyy", parts.year).replace("MM", parts.month).replace("dd", parts.day).replace("HH", hour).replace("mm", parts.minute);
}

function decodeMime(raw) {
  const mime = Buffer.from(raw, "base64url").toString("utf8");
  const [head] = mime.split("\r\n\r\n");
  const header = (name) => (head.match(new RegExp(`^${name}: (.*)$`, "mi")) || [])[1] || "";
  const subject = header("Subject").replace(/=\?UTF-8\?B\?(.*)\?=/, (_, b) => Buffer.from(b, "base64").toString("utf8"));
  const plain = mime.split("Content-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: base64\r\n\r\n")[1].split("\r\n--")[0];
  return { to: header("To"), from: header("From"), subject, inReplyTo: header("In-Reply-To"), unsubscribe: header("List-Unsubscribe"),
    text: Buffer.from(plain.replace(/\r\n/g, ""), "base64").toString("utf8") };
}

function world({ prospects = [], drafts = null, start = "2026-12-08T12:00:00Z", config = {} } = {}) {
  const w = { now: new Date(start), sent: [], digests: [], threads: new Map(), props: {}, ui: [], ids: 0 };
  const sheets = new Map();
  sheets.set("Prospects", [HEADER.slice(), ...prospects.map((p, i) => HEADER.map((h) => (h === "Order" ? p[h] ?? i + 1 : p[h] ?? "")))]);
  if (drafts) sheets.set("Drafts", [DRAFT_HEADER.slice(), ...drafts]);
  w.sheets = sheets;
  const sheetApi = (name) => {
    const data = () => sheets.get(name);
    return {
      getDataRange: () => ({ getValues: () => data().map((r) => r.slice()) }),
      getRange: (r, c, nr = 1) => ({
        setValue: (v) => { const d = data(); while (d.length < r) d.push([]); const row = d[r - 1]; while (row.length < c) row.push(""); row[c - 1] = v; },
        clearContent: () => { const d = data(); for (let i = r - 1; i < r - 1 + nr; i++) if (d[i]) d[i] = d[i].map(() => ""); },
      }),
      appendRow: (row) => data().push(row),
      getLastRow: () => data().filter((r) => r.some((c) => c !== "")).length,
      deleteRows: (s, n) => data().splice(s - 1, n),
    };
  };
  const message = (m) => ({
    getFrom: () => m.from, getTo: () => m.to || "", getPlainBody: () => m.body || "", getSubject: () => m.subject || "",
    getDate: () => new Date(m.date || w.now), getHeader: (h) => (m.headers || {})[h] || "", getThread: () => thread(m.threadId),
  });
  const thread = (id) => (w.threads.has(id) ? { getId: () => id, getMessages: () => w.threads.get(id).map(message) } : null);
  const addMessage = (threadId, m) => {
    if (!w.threads.has(threadId)) w.threads.set(threadId, []);
    w.threads.get(threadId).push({ ...m, threadId, date: m.date || new Date(w.now) });
  };
  w.reply = (threadId, m) => addMessage(threadId, m);
  w.newThread = (m) => { const id = `t${++w.ids}`; addMessage(id, m); return id; };
  const sandbox = {
    console: { log: () => {} },
    Utilities: {
      formatDate, Charset: { UTF_8: "UTF-8" }, getUuid: () => crypto.randomUUID(),
      base64Encode: (s) => Buffer.from(s, "utf8").toString("base64"),
      base64EncodeWebSafe: (s) => Buffer.from(s, "utf8").toString("base64url"),
    },
    Session: { getEffectiveUser: () => ({ getEmail: () => ME }) },
    LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
    PropertiesService: { getScriptProperties: () => ({
      getProperty: (k) => (k in w.props ? w.props[k] : null), setProperty: (k, v) => { w.props[k] = String(v); },
      deleteProperty: (k) => { delete w.props[k]; }, getProperties: () => ({ ...w.props }),
    }) },
    SpreadsheetApp: {
      flush: () => {},
      getUi: () => ({ alert: (t) => w.ui.push(t) }),
      getActiveSpreadsheet: () => ({
        getSheetByName: (n) => (sheets.has(n) ? sheetApi(n) : null),
        insertSheet: (n) => { sheets.set(n, []); return sheetApi(n); },
      }),
    },
    ScriptApp: { getProjectTriggers: () => [], newTrigger: () => ({ timeBased: () => ({ everyMinutes: () => ({ create: () => {} }) }) }) },
    Gmail: { Users: { Messages: { send: (msg) => {
      const d = decodeMime(msg.raw);
      const threadId = msg.threadId || `t${++w.ids}`;
      addMessage(threadId, { from: `Maya R <${ME}>`, to: d.to, subject: d.subject, body: d.text, headers: { "Message-ID": `<m${w.ids}-${w.sent.length}@ledgerloop.example>` } });
      w.sent.push({ ...d, threadId });
      return { id: `m${w.sent.length}`, threadId };
    } } } },
    GmailApp: {
      getThreadById: (id) => thread(id),
      search: (query) => {
        const out = [];
        for (const [id, msgs] of w.threads) {
          if (/mailer-daemon/.test(query) && msgs.some((m) => /mailer-daemon|postmaster/i.test(m.from))) out.push(thread(id));
          const from = query.match(/^from:([^\s(]+) after:(\S+)/);
          if (from && msgs.some((m) => m.from.toLowerCase().includes(from[1]) && new Date(m.date) >= new Date(from[2].replace(/\//g, "-")))) out.push(thread(id));
        }
        return out;
      },
      createDraft: (to, subject, body) => ({ send: () => {
        const id = w.newThread({ from: `Maya R <${ME}>`, to, subject, body });
        w.digests.push({ subject, body, threadId: id });
        return { getThread: () => thread(id) };
      } }),
    },
  };
  sandbox.globalThis = sandbox;
  const ctx = vm.createContext(sandbox);
  vm.runInContext(`${SOURCE}
;now_ = function () { return new Date(__w.now.getTime()); };
globalThis.api = { tick, parseApproval_, ownWords_, isOptOut_, loadRows_, CONFIG, sendDigestNow, importDraftsNow, sendTestToMe, showStatus, dailyCap_ };`,
    Object.assign(ctx, { __w: w }));
  Object.assign(ctx.api.CONFIG, { postalAddress: "100 Example Street, Springfield", ...config });
  w.api = ctx.api;
  w.at = (iso) => { w.now = new Date(iso); };
  w.tick = (iso) => { if (iso) w.at(iso); w.api.tick(); };
  w.row = (email) => {
    const rows = sheets.get("Prospects");
    const r = rows.find((x) => x[HEADER.indexOf("Work email")] === email);
    return Object.fromEntries(HEADER.map((h, i) => [h, r[i]]));
  };
  w.log = () => (sheets.get("Sending log") || []).slice(1).map((r) => `${r[1]}: ${r[6]}`);
  return w;
}

const person = (n, domain, extra = {}) => ({
  Name: `Person ${n}`, Company: domain.split(".")[0], "Work email": `p${n}@${domain}`, Subject: `Your invoices ${n}`,
  "Email 1": `Hey Person ${n},\n\nSaw your billing job post.\n\nWant the list?\n\nMaya`, "Email 2 (follow-up)": "Still happy to send it.",
  Evidence: `Evidence: job post for a billing coordinator, ${domain}/careers, 2026-12-01`, Status: "Hold", ...extra,
});

test("the reply grammar", () => {
  const { api } = world();
  const p = (t, n = 10) => JSON.parse(JSON.stringify(api.parseApproval_(t, n)));
  assert.deepEqual(p("send 1-4, 7"), { send: [1, 2, 3, 4, 7], hold: [], reject: [] });
  assert.deepEqual(p("send 1–3").send, [1, 2, 3]);
  assert.deepEqual(p("send 1 to 3 and 5").send, [1, 2, 3, 5]);
  assert.deepEqual(p("Send #2 and #4").send, [2, 4]);
  assert.deepEqual(p("send all", 3).send, [1, 2, 3]);
  assert.deepEqual(p("all except 3", 5), { send: [1, 2, 4, 5], hold: [3], reject: [] });
  assert.deepEqual(p("send all but 2-3, 5", 6), { send: [1, 4, 6], hold: [2, 3, 5], reject: [] });
  assert.deepEqual(p("don't send 2"), { send: [], hold: [2], reject: [] });
  assert.deepEqual(p("Don't send 3. Send 1-2"), { send: [1, 2], hold: [3], reject: [] });
  assert.deepEqual(p("send 1-4 and not 2"), { send: [1, 3, 4], hold: [2], reject: [] });
  assert.deepEqual(p("send 1. Also 3").send, [1, 3]);
  assert.deepEqual(p("send 1, 3, thanks all").send, [1, 3]);
  assert.deepEqual(p("reject 5, send 1"), { send: [1], hold: [], reject: [5] });
  assert.deepEqual(p("yes 1-2").send, [1, 2]);
  assert.deepEqual(p("1-2, 4").send, [1, 2, 4]);
  assert.deepEqual(p("thanks, looks good"), { send: [], hold: [], reject: [] });
  assert.deepEqual(p("no thanks"), { send: [], hold: [], reject: [] });
  assert.deepEqual(p("send 12, 3", 5).send, [3]);
});

test("only your own words count, never the quoted digest", () => {
  const { api } = world();
  assert.equal(api.ownWords_("send 2\n\nOn Tue, Dec 8, 2026 Maya wrote:\n> send all"), "send 2");
  assert.equal(api.ownWords_("send 1\n-- open-gtm digest --\n1. Person"), "send 1");
  assert.equal(api.ownWords_("send 3\r\nFrom: Maya R\r\nSent: Tuesday\r\nReply \"send all\""), "send 3");
  assert.equal(api.ownWords_("> quoted\nkeep"), "keep");
  assert.ok(api.isOptOut_("No, thanks"));
  assert.ok(api.isOptOut_("please remove me from your list"));
  assert.ok(!api.isOptOut_(api.ownWords_("Sounds useful, send it.\n\nOn Tue Maya wrote:\n> Not relevant? Reply \"no thanks\"")));
});

test("drafts, digest, approval, then one email per tick inside the window", () => {
  const w = world({
    prospects: [person(1, "acme.example"), person(2, "acme.example"), person(3, "beta.example"), person(4, "gamma.example"), { ...person(5, "delta.example"), Evidence: "seems like a fit" }],
    drafts: [["p3@beta.example", "New subject 3", "New email 3", "New follow-up 3", "Evidence: pricing page lists net 60 terms, 2026-12-02"]],
  });
  w.tick("2026-12-08T12:00:00Z");
  assert.equal(w.row("p3@beta.example").Subject, "New subject 3");
  assert.equal(w.digests.length, 0, "no digest before 07:40");
  w.tick("2026-12-08T12:45:00Z");
  assert.equal(w.digests.length, 1);
  const digest = w.digests[0].body;
  assert.match(digest, /1\. Person 1, acme/);
  assert.doesNotMatch(digest, /Person 2/, "one person per company per digest");
  assert.doesNotMatch(digest, /Person 5/, "no evidence, no email");
  assert.match(digest, /follow-up 3 days later/);
  w.tick("2026-12-08T12:50:00Z");
  assert.equal(w.digests.length, 1, "one digest a day");
  w.reply(w.digests[0].threadId, { from: `Maya R <${ME}>`, body: "send all except 2\n\nOn Tue Maya wrote:\n> send all" });
  w.tick("2026-12-08T13:00:00Z");
  assert.equal(w.row("p1@acme.example").Status, "Ready");
  assert.equal(w.row("p3@beta.example").Status, "Hold");
  assert.equal(w.row("p4@gamma.example").Status, "Ready");
  assert.equal(w.sent.length, 0, "nothing before 09:00");
  w.tick("2026-12-08T14:00:00Z");
  w.tick("2026-12-08T14:05:00Z");
  w.tick("2026-12-08T14:10:00Z");
  assert.deepEqual(w.sent.map((s) => s.to), ["p1@acme.example", "p4@gamma.example"]);
  assert.equal(w.row("p1@acme.example").Sent, String.fromCharCode(0x2611));
  const first = w.sent[0];
  assert.match(first.from, /^Maya R </);
  assert.match(first.text, /Maya R\nFounder, Ledgerloop/);
  assert.match(first.text, /100 Example Street/);
  assert.match(first.unsubscribe, /^<mailto:/);
  w.tick("2026-12-08T22:00:00Z");
  assert.equal(w.sent.length, 2, "nothing after the window");
});

test("a later reply corrects an earlier one, and reject keeps a row out for good", () => {
  const w = world({ prospects: [person(1, "a.example"), person(2, "b.example"), person(3, "c.example")] });
  w.tick("2026-12-08T12:45:00Z");
  const t = w.digests[0].threadId;
  w.reply(t, { from: ME, body: "send 1-3" });
  w.tick("2026-12-08T12:50:00Z");
  w.reply(t, { from: ME, body: "actually don't send 2, and reject 3" });
  w.tick("2026-12-08T12:55:00Z");
  assert.equal(w.row("p1@a.example").Status, "Ready");
  assert.equal(w.row("p2@b.example").Status, "Hold");
  assert.equal(w.row("p3@c.example").Status, "Rejected");
  w.tick("2026-12-09T12:45:00Z");
  assert.doesNotMatch(w.digests[1].body, /Person 3/);
  assert.match(w.digests[1].body, /Person 2/);
});

test("follow-up goes in the same thread after 3 days, unless anyone at the company replied", () => {
  const w = world({ prospects: [person(1, "a.example", { Status: "Ready" }), person(2, "b.example", { Status: "Ready" })] });
  w.tick("2026-12-08T14:00:00Z");
  w.tick("2026-12-08T14:05:00Z");
  assert.equal(w.sent.length, 2);
  w.newThread({ from: "Colleague <ops@b.example>", body: "Please stop emailing our team.", date: "2026-12-09T15:00:00Z" });
  w.newThread({ from: "Person 1 <p1@a.example>", subject: "Automatic reply: Out of office", body: "Back Monday", headers: { "Auto-Submitted": "auto-replied" }, date: "2026-12-09T15:00:00Z" });
  w.tick("2026-12-11T14:10:00Z");
  w.tick("2026-12-11T14:15:00Z");
  const followUps = w.sent.slice(2);
  assert.equal(followUps.length, 1, "only the one with no human reply");
  assert.equal(followUps[0].to, "p1@a.example");
  assert.equal(followUps[0].threadId, w.sent[0].threadId);
  assert.match(followUps[0].subject, /^Re: /);
  assert.ok(followUps[0].inReplyTo);
  assert.match(w.row("p2@b.example").Reply, /^Opted out/);
});

test("bounce stop counts only this script's bounces, per day, and marks the row", () => {
  const prospects = [1, 2, 3, 4, 5].map((n) => person(n, `c${n}.example`, { Status: "Ready" }));
  const w = world({ prospects });
  ["14:00", "14:05", "14:10", "14:15"].forEach((t) => w.tick(`2026-12-08T${t}:00Z`));
  assert.equal(w.sent.length, 4);
  w.newThread({ from: "Mail Delivery Subsystem <mailer-daemon@mail.example>", body: "Delivery to someone@elsewhere.example failed", date: "2026-12-08T14:20:00Z" });
  for (const n of [1, 2, 3]) {
    w.newThread({ from: "Mail Delivery Subsystem <mailer-daemon@mail.example>", body: `Address not found: p${n}@c${n}.example`, date: "2026-12-08T14:20:00Z" });
  }
  w.tick("2026-12-08T14:25:00Z");
  assert.equal(w.sent.length, 4, "stopped at 3 bounces");
  assert.equal(w.row("p1@c1.example").Reply, "Bounced");
  assert.match(w.log().join("\n"), /3 bounces today/);
  w.tick("2026-12-11T14:30:00Z");
  assert.ok(!w.sent.slice(4).some((s) => /^p[123]@/.test(s.to)), "no follow-up to a bounced address");
});

test("per-company limit, ramp, rows stuck at sending, and the postal address rule", () => {
  const w = world({ prospects: [person(1, "a.example", { Status: "Ready" }), person(2, "a.example", { Status: "Ready" }),
    person(3, "b.example", { Status: "Ready", "Sent on": "sending 2026-12-07 10:00" })] });
  ["14:00", "14:05", "14:10"].forEach((t) => w.tick(`2026-12-08T${t}:00Z`));
  assert.deepEqual(w.sent.map((s) => s.to), ["p1@a.example"], "one per company per day, never a row stuck at sending");
  w.tick("2026-12-09T14:00:00Z");
  assert.deepEqual(w.sent.map((s) => s.to), ["p1@a.example", "p2@a.example"]);
  assert.equal(w.api.dailyCap_(new Date("2026-12-09T15:00:00Z")), 15);
  assert.equal(w.api.dailyCap_(new Date("2026-12-16T15:00:00Z")), 25);
  assert.equal(w.api.dailyCap_(new Date("2027-01-20T15:00:00Z")), 40);
  const quiet = world({ prospects: [person(1, "a.example", { Status: "Ready" })], config: { postalAddress: "" } });
  quiet.tick("2026-12-08T14:00:00Z");
  assert.equal(quiet.sent.length, 0);
  assert.match(quiet.log().join("\n"), /postalAddress/);
});

test("weekends send nothing", () => {
  const w = world({ prospects: [person(1, "a.example", { Status: "Ready" })] });
  w.tick("2026-12-12T15:00:00Z");
  assert.equal(w.sent.length, 0);
  assert.equal(w.digests.length, 0);
});

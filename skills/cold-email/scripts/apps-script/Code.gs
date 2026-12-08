/**
 * open-gtm cold email: sends approved, evidence-led emails from a Google Sheet.
 *
 * Every 5 minutes `tick` runs. It moves drafts from the Drafts tab onto Hold, reads your replies to the
 * morning digest, sends the digest once on send days, and, inside the sending window, sends at most one
 * email: a new one first, else a due follow-up in the same thread. Nothing goes out unless its row says
 * Ready, and only your digest reply (or you, by hand) sets Ready. Every action is written to the log tab.
 * Edit CONFIG, nothing else. See references/sheet-and-script.md for the columns and the deploy steps.
 */

const CONFIG = {
  tab: "Prospects",
  draftsTab: "Drafts",
  logTab: "Sending log",
  timeZone: "America/New_York",
  sendDays: [1, 2, 3, 4, 5],
  windowStart: "09:00",
  windowEnd: "12:30",
  ramp: [15, 25, 40],
  followUps: true,
  followUpAfterDays: 3,
  perCompanyPerDay: 1,
  bounceStopPerDay: 3,
  digestTime: "07:40",
  digestMaxItems: 20,
  digestReplyDays: 3,
  evidencePrefix: "Evidence:",
  sender: {
    name: "Maya R",
    title: "Founder",
    company: "Ledgerloop",
    site: "https://ledgerloop.example",
    logo: "",
  },
  optOutLine: "Not relevant? Reply \"no thanks\" and I won't email again.",
  postalAddress: "",
  allowMissingPostalAddress: false,
  freeMailDomains: ["gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com", "yahoo.com", "icloud.com",
    "me.com", "proton.me", "protonmail.com", "aol.com", "hey.com", "fastmail.com", "zoho.com", "gmx.com", "mail.com"],
  keepDaysOfState: 21,
};

const COLUMNS = {
  sent: "Sent", status: "Status", name: "Name", company: "Company", email: "Work email", subject: "Subject",
  email1: "Email 1", email2: "Email 2 (follow-up)", sentOn: "Sent on", followUpOn: "Follow-up on", reply: "Reply",
  order: "Order", evidence: "Evidence",
};
const SENT_MARK = String.fromCharCode(0x2611);
const DIGEST_MARKER = "-- open-gtm digest --";
const STATUS = { hold: "Hold", ready: "Ready", rejected: "Rejected" };

function now_() { return new Date(); }
function props_() { return PropertiesService.getScriptProperties(); }
function fmt_(date, pattern) { return Utilities.formatDate(date, CONFIG.timeZone, pattern); }
function dayKey_(date) { return fmt_(date, "yyyy-MM-dd"); }
function minutesOf_(hhmm) { const [h, m] = hhmm.split(":").map(Number); return h * 60 + m; }
function me_() { return Session.getEffectiveUser().getEmail().toLowerCase(); }
function book_() { return SpreadsheetApp.getActiveSpreadsheet(); }

// ---------- menu ----------

function onOpen() {
  SpreadsheetApp.getUi().createMenu("Cold email")
    .addItem("Send me a test of the next email", "sendTestToMe")
    .addItem("Show status", "showStatus")
    .addSeparator()
    .addItem("Pause sending", "pauseSending")
    .addItem("Resume sending", "resumeSending")
    .addSeparator()
    .addItem("Import drafts now", "importDraftsNow")
    .addItem("Send me the digest now", "sendDigestNow")
    .addSeparator()
    .addItem("Install the schedule (once)", "installSchedule")
    .addToUi();
}

function installSchedule() {
  ScriptApp.getProjectTriggers().filter((t) => t.getHandlerFunction() === "tick").forEach((t) => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger("tick").timeBased().everyMinutes(5).create();
  props_().deleteProperty("paused");
  ui_(`Schedule on: at most one email every 5 minutes, ${CONFIG.windowStart} to ${CONFIG.windowEnd} ${CONFIG.timeZone}, on send days.`);
}

function pauseSending() { props_().setProperty("paused", "1"); ui_("Paused. Nothing is sent until you resume."); }
function resumeSending() { props_().deleteProperty("paused"); ui_("Resumed."); }

function showStatus() {
  const now = now_();
  const rows = loadRows_();
  const ready = rows.filter((r) => canSendNew_(r)).length;
  const due = rows.filter((r) => followUpDue_(r, now)).length;
  const problem = complianceProblem_();
  ui_([
    props_().getProperty("paused") ? "Paused." : "Running.",
    problem ? `Not sending: ${problem}` : "",
    `Today: ${count_("sent", now)} of ${dailyCap_(now)} new emails, ${count_("followups", now)} follow-ups, ${count_("bounces", now)} bounces.`,
    `Ready to send: ${ready}. Follow-ups due: ${due}.`,
  ].filter(Boolean).join("\n"));
}

function sendTestToMe() {
  const pick = nextNew_(loadRows_(), now_());
  if (!pick) return ui_("No email is ready to send.");
  sendMime_({ to: me_(), subject: `[TEST for ${pick.name} <${pick.email}>] ${pick.subject}`, body: pick.email1 });
  ui_(`Sent you a test of the next email (${pick.name}). Nothing was marked.`);
}

function importDraftsNow() { ui_(`Moved ${importDrafts_(now_())} drafts onto Hold.`); }

function sendDigestNow() {
  const n = sendDigest_(now_(), true);
  ui_(n ? `Sent you a digest of ${n} emails.` : "Nothing is waiting for approval.");
}

function ui_(text) {
  try { SpreadsheetApp.getUi().alert(text); } catch (e) { console.log(text); }
}

// ---------- the schedule ----------

function tick() {
  const now = now_();
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) return;
  try {
    pruneState_(now);
    importDrafts_(now);
    readDigestReplies_(now);
    const minute = Number(fmt_(now, "H")) * 60 + Number(fmt_(now, "m"));
    const sendDay = CONFIG.sendDays.includes(Number(fmt_(now, "u")));
    if (sendDay && minute >= minutesOf_(CONFIG.digestTime)) sendDigest_(now, false);
    if (props_().getProperty("paused") || !sendDay) return;
    if (minute < minutesOf_(CONFIG.windowStart) || minute >= minutesOf_(CONFIG.windowEnd)) return;
    const problem = complianceProblem_();
    if (problem) return logOnce_(now, "not sending", problem);
    checkBounces_(now);
    if (count_("bounces", now) >= CONFIG.bounceStopPerDay) {
      return logOnce_(now, "stopped", `${count_("bounces", now)} bounces today from this script's emails; sending resumes tomorrow`);
    }
    const rows = loadRows_();
    if (count_("sent", now) < dailyCap_(now) && sendNew_(rows, now)) return;
    if (CONFIG.followUps && count_("followups", now) < dailyCap_(now)) sendFollowUp_(rows, now);
  } catch (e) {
    logOnce_(now, "error", String((e && e.message) || e).slice(0, 300));
  } finally {
    lock.releaseLock();
  }
}

function complianceProblem_() {
  if (!CONFIG.postalAddress.trim() && !CONFIG.allowMissingPostalAddress) {
    return "set CONFIG.postalAddress (US commercial email needs one), or set allowMissingPostalAddress to true if you know it does not apply to you";
  }
  if (!CONFIG.optOutLine.trim()) return "set CONFIG.optOutLine";
  if (!CONFIG.sender.name.trim()) return "set CONFIG.sender.name";
  return "";
}

function dailyCap_(now) {
  const start = props_().getProperty("startDay");
  if (!start) return CONFIG.ramp[0];
  const days = Math.floor((Date.parse(dayKey_(now)) - Date.parse(start)) / 86400000);
  return CONFIG.ramp[Math.min(Math.floor(days / 7), CONFIG.ramp.length - 1)];
}

function count_(kind, now) { return Number(props_().getProperty(`${kind}:${dayKey_(now)}`) || 0); }
function bump_(kind, now) { props_().setProperty(`${kind}:${dayKey_(now)}`, String(count_(kind, now) + 1)); }
function listFor_(kind, now) { return JSON.parse(props_().getProperty(`${kind}:${dayKey_(now)}`) || "[]"); }
function addTo_(kind, now, value) {
  const list = listFor_(kind, now);
  list.push(value);
  props_().setProperty(`${kind}:${dayKey_(now)}`, JSON.stringify(list));
}

function pruneState_(now) {
  const cutoff = dayKey_(new Date(now.getTime() - CONFIG.keepDaysOfState * 86400000));
  const all = props_().getProperties();
  for (const key of Object.keys(all)) {
    const m = key.match(/:(\d{4}-\d{2}-\d{2})$/);
    if (m && m[1] < cutoff) props_().deleteProperty(key);
  }
}

// ---------- the sheet ----------

function sheet_() {
  const sheet = book_().getSheetByName(CONFIG.tab);
  if (!sheet) throw new Error(`No "${CONFIG.tab}" tab`);
  return sheet;
}

function loadRows_() {
  const sheet = sheet_();
  const values = sheet.getDataRange().getValues();
  const headerAt = values.slice(0, 6).findIndex((row) => row.map(String).map((c) => c.trim()).includes(COLUMNS.email));
  if (headerAt < 0) throw new Error(`${CONFIG.tab}: no "${COLUMNS.email}" header in the first rows`);
  const header = values[headerAt].map((c) => String(c).trim());
  const col = {};
  for (const [key, title] of Object.entries(COLUMNS)) {
    col[key] = header.indexOf(title);
    if (col[key] < 0) throw new Error(`${CONFIG.tab}: no "${title}" column`);
  }
  const rows = [];
  for (let i = headerAt + 1; i < values.length; i++) {
    const v = values[i];
    const email = String(v[col.email] || "").trim().toLowerCase();
    if (!email) continue;
    const row = {
      line: i + 1, col,
      sent: v[col.sent] === SENT_MARK || v[col.sent] === true,
      status: String(v[col.status] || "").trim(),
      name: String(v[col.name] || "").trim(),
      company: String(v[col.company] || "").trim(),
      email, domain: (email.split("@")[1] || "").toLowerCase(),
      subject: String(v[col.subject] || "").trim(),
      email1: String(v[col.email1] || "").trim(),
      email2: String(v[col.email2] || "").trim(),
      sentOnRaw: v[col.sentOn],
      sentOn: asDate_(v[col.sentOn], now_()),
      followUpOn: String(v[col.followUpOn] || "").trim(),
      reply: String(v[col.reply] || "").trim(),
      order: Number(v[col.order]) || 999999,
      evidence: String(v[col.evidence] || "").trim(),
    };
    rows.push(row);
  }
  return rows;
}

function set_(row, key, value) { sheet_().getRange(row.line, row.col[key] + 1).setValue(value); }

function asDate_(value, now) {
  if (value instanceof Date) return value;
  const text = String(value || "").trim();
  if (!text || /^sending/i.test(text)) return null;
  let parsed = new Date(text);
  if (!/\b\d{4}\b/.test(text)) {
    parsed = new Date(`${text} ${now.getFullYear()}`);
    if (!isNaN(parsed) && parsed > now) parsed = new Date(`${text} ${now.getFullYear() - 1}`);
  }
  return isNaN(parsed) ? null : parsed;
}

function isValidEmail_(email) { return /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email); }
function isFreeMail_(domain) { return CONFIG.freeMailDomains.includes(domain); }
function hasEvidence_(row) { return !CONFIG.evidencePrefix || row.evidence.startsWith(CONFIG.evidencePrefix); }

function canSendNew_(row) {
  return row.status === STATUS.ready && !row.sent && !row.reply && !/^sending/i.test(String(row.sentOnRaw || "")) &&
    isValidEmail_(row.email) && row.subject && row.email1 && hasEvidence_(row);
}

function followUpDue_(row, now) {
  if (!CONFIG.followUps || !row.sent || !row.sentOn || row.followUpOn || row.reply || !row.email2) return false;
  return now - row.sentOn >= CONFIG.followUpAfterDays * 86400000;
}

// ---------- sending ----------

function contactedDomainsToday_(now) {
  const counts = {};
  for (const d of listFor_("domains", now)) counts[d] = (counts[d] || 0) + 1;
  return counts;
}

function nextNew_(rows, now) {
  const contacted = new Set(rows.filter((r) => r.sent || r.reply).map((r) => r.email));
  const repliedDomains = new Set(rows.filter((r) => r.reply && !isFreeMail_(r.domain)).map((r) => r.domain));
  const today = contactedDomainsToday_(now);
  return rows
    .filter((r) => canSendNew_(r) && !contacted.has(r.email) && !repliedDomains.has(r.domain))
    .filter((r) => isFreeMail_(r.domain) || (today[r.domain] || 0) < CONFIG.perCompanyPerDay)
    .sort((a, b) => a.order - b.order || a.line - b.line)[0] || null;
}

function sendNew_(rows, now) {
  const row = nextNew_(rows, now);
  if (!row) return false;
  set_(row, "sentOn", `sending ${fmt_(now, "yyyy-MM-dd HH:mm")}`);
  SpreadsheetApp.flush();
  const result = sendMime_({ to: row.email, subject: row.subject, body: row.email1 });
  set_(row, "sent", SENT_MARK);
  set_(row, "sentOn", now);
  props_().setProperty(`thread:${row.email}`, result.threadId);
  bump_("sent", now);
  addTo_("domains", now, row.domain);
  addTo_("sentto", now, row.email);
  if (!props_().getProperty("startDay")) props_().setProperty("startDay", dayKey_(now));
  log_(now, "first email", row, "sent");
  return true;
}

function sendFollowUp_(rows, now) {
  const due = rows.filter((r) => followUpDue_(r, now)).sort((a, b) => a.sentOn - b.sentOn);
  for (const row of due.slice(0, 5)) {
    const reply = findReply_(row);
    if (reply) {
      recordReply_(row, reply, now, "no follow-up");
      continue;
    }
    const threadId = props_().getProperty(`thread:${row.email}`);
    const original = threadId ? firstSentInThread_(threadId, row.email) : null;
    if (!original) {
      set_(row, "followUpOn", "No thread found");
      log_(now, "skipped", row, "follow-up: the first email's thread was not found");
      continue;
    }
    const subject = /^re:/i.test(row.subject) ? row.subject : `Re: ${row.subject}`;
    set_(row, "followUpOn", `sending ${fmt_(now, "yyyy-MM-dd HH:mm")}`);
    SpreadsheetApp.flush();
    sendMime_({ to: row.email, subject, body: row.email2, threadId, inReplyTo: original.getHeader("Message-ID") });
    set_(row, "followUpOn", now);
    bump_("followups", now);
    addTo_("sentto", now, row.email);
    log_(now, "follow-up", row, "sent");
    return true;
  }
  return false;
}

function firstSentInThread_(threadId, email) {
  const thread = GmailApp.getThreadById(threadId);
  if (!thread) return null;
  return thread.getMessages().find((m) => m.getTo().toLowerCase().indexOf(email) >= 0) || null;
}

// ---------- replies, opt-outs and bounces ----------

function ownWords_(text) {
  const lines = String(text || "").replace(/\r\n/g, "\n").split("\n");
  const out = [];
  for (const line of lines) {
    const t = line.trim();
    if (t === DIGEST_MARKER) break;
    if (/^On .+wrote:$/.test(t) || /^-{2,}\s*Original Message\s*-{2,}$/i.test(t) || /^(From|Sent|De|Von):\s/.test(t)) break;
    if (/^>/.test(t)) continue;
    out.push(line);
  }
  return out.join("\n").trim();
}

function isAutoReply_(message) {
  const subject = String(message.getSubject() || "");
  const auto = String(message.getHeader("Auto-Submitted") || "");
  return (auto && auto !== "no") || /^(automatic reply|auto:|out of (the )?office|autoreply)/i.test(subject);
}

function isOptOut_(text) {
  return /\b(no,? thanks|unsubscribe|remove me|take me off|stop (emailing|contacting|sending)|not interested|opt(ed)? out|don'?t (email|contact) (me|us))\b/i.test(text);
}

function findReply_(row) {
  const mine = me_();
  const threadId = props_().getProperty(`thread:${row.email}`);
  const candidates = [];
  if (threadId) {
    const thread = GmailApp.getThreadById(threadId);
    if (thread) candidates.push(...thread.getMessages().filter((m) => m.getFrom().toLowerCase().indexOf(mine) < 0));
  }
  if (!isFreeMail_(row.domain) && row.sentOn) {
    const after = fmt_(row.sentOn, "yyyy/MM/dd");
    for (const thread of GmailApp.search(`from:${row.domain} after:${after}`, 0, 10)) {
      candidates.push(...thread.getMessages().filter((m) => m.getFrom().toLowerCase().indexOf(`@${row.domain}`) >= 0));
    }
  }
  const human = candidates.filter((m) => !isAutoReply_(m));
  if (!human.length) return null;
  const latest = human.sort((a, b) => a.getDate() - b.getDate())[human.length - 1];
  return { from: latest.getFrom(), text: ownWords_(latest.getPlainBody()).slice(0, 2000) };
}

function recordReply_(row, reply, now, note) {
  const sameCompany = reply.from.toLowerCase().indexOf(row.email) < 0;
  const label = isOptOut_(reply.text) ? "Opted out" : sameCompany ? `Replied (${reply.from})` : "Replied";
  set_(row, "reply", label);
  log_(now, label.startsWith("Opted") ? "opted out" : "replied", row, note);
}

function checkBounces_(now) {
  const sentTo = new Set(listFor_("sentto", now).concat(listFor_("sentto", new Date(now.getTime() - 86400000))));
  if (!sentTo.size) return;
  const seen = new Set(listFor_("bounced", now));
  const threads = GmailApp.search("from:(mailer-daemon OR postmaster) newer_than:2d", 0, 50);
  const rows = loadRows_();
  for (const thread of threads) {
    for (const m of thread.getMessages()) {
      if (dayKey_(m.getDate()) !== dayKey_(now)) continue;
      const body = String(m.getPlainBody() || "").toLowerCase();
      const hit = [...sentTo].find((email) => body.indexOf(email) >= 0);
      if (!hit || seen.has(hit)) continue;
      seen.add(hit);
      addTo_("bounced", now, hit);
      bump_("bounces", now);
      const row = rows.find((r) => r.email === hit);
      if (row) {
        set_(row, "reply", "Bounced");
        log_(now, "bounced", row, "no follow-up");
      }
    }
  }
}

// ---------- drafts in ----------

function importDrafts_(now) {
  const staging = book_().getSheetByName(CONFIG.draftsTab);
  if (!staging || staging.getLastRow() < 2) return 0;
  const values = staging.getDataRange().getValues();
  const head = values[0].map((c) => String(c).trim());
  const at = (name) => head.indexOf(name);
  const H = { email: at(COLUMNS.email), subject: at(COLUMNS.subject), email1: at(COLUMNS.email1), email2: at(COLUMNS.email2), evidence: at(COLUMNS.evidence) };
  if (H.email < 0) return 0;
  const rows = loadRows_();
  const byEmail = new Map(rows.map((r) => [r.email, r]));
  let moved = 0;
  let done = 0;
  const started = Date.now();
  for (const v of values.slice(1)) {
    if (Date.now() - started > 200000) break;
    done++;
    const row = byEmail.get(String(v[H.email] || "").trim().toLowerCase());
    if (!row || row.reply || row.sent || row.status === STATUS.rejected) continue;
    set_(row, "subject", String(v[H.subject] || ""));
    set_(row, "email1", String(v[H.email1] || ""));
    if (H.email2 >= 0) set_(row, "email2", String(v[H.email2] || ""));
    if (H.evidence >= 0) set_(row, "evidence", String(v[H.evidence] || ""));
    set_(row, "status", STATUS.hold);
    moved++;
  }
  if (done >= values.length - 1) staging.getRange(2, 1, values.length - 1, head.length).clearContent();
  else if (done) staging.deleteRows(2, done);
  if (moved) log_(now, "drafts", null, `${moved} rows on Hold`);
  return moved;
}

// ---------- the digest and your reply ----------

function waitingRows_(rows) {
  return rows.filter((r) => r.status === STATUS.hold && !r.sent && !r.reply && isValidEmail_(r.email) && r.subject && r.email1 && hasEvidence_(r));
}

function sendDigest_(now, force) {
  const key = `digest:${dayKey_(now)}`;
  if (props_().getProperty(key) && !force) return 0;
  const rows = loadRows_();
  const shown = JSON.parse(props_().getProperty("shown") || "{}");
  const waiting = waitingRows_(rows).sort((a, b) => (shown[a.email] || 0) - (shown[b.email] || 0) || a.order - b.order || a.line - b.line);
  const picked = [];
  const companies = new Set();
  for (const row of waiting) {
    if (picked.length >= CONFIG.digestMaxItems) break;
    if (!isFreeMail_(row.domain) && companies.has(row.domain)) continue;
    companies.add(row.domain);
    picked.push(row);
  }
  if (!picked.length) return 0;
  const lines = picked.map((row, i) => [
    `${i + 1}. ${row.name}, ${row.company}: ${row.subject}`,
    `   ${row.evidence.replace(CONFIG.evidencePrefix, "").trim().slice(0, 200)}`,
  ].join("\n"));
  const followUpNote = CONFIG.followUps
    ? `Approving an email also sends its follow-up ${CONFIG.followUpAfterDays} days later, in the same thread, unless they reply.`
    : "No follow-ups are sent.";
  const body = [
    `Reply with what to send: "send 1-4, 7", "send all", "all except 3". "don't send 2" holds it; "reject 5" removes it for good. A later reply corrects an earlier one.`,
    followUpNote,
    `From: ${CONFIG.sender.name}. They go out ${CONFIG.windowStart} to ${CONFIG.windowEnd}, one every 5 minutes, at most ${CONFIG.perCompanyPerDay} per company a day.`,
    "",
    DIGEST_MARKER,
    "",
    ...lines,
  ].join("\n");
  const subject = `Emails to approve ${dayKey_(now)}: ${picked.length}`;
  const message = GmailApp.createDraft(me_(), subject, body).send();
  for (const row of picked) shown[row.email] = (shown[row.email] || 0) + 1;
  props_().setProperty("shown", JSON.stringify(shown));
  props_().setProperty(key, JSON.stringify({ threadId: message.getThread().getId(), items: picked.map((r) => ({ line: r.line, email: r.email })), seen: 0 }));
  log_(now, "digest", null, `${picked.length} emails sent for approval`);
  return picked.length;
}

/**
 * Reads a reply to the digest. Returns {send, hold, reject} as item numbers; a later clause overrides an
 * earlier one for the same item. Understands ranges with a hyphen, an en dash, "to" or "through", "all",
 * "all except 3", negations ("don't send 2", "skip 2", "hold 2") and "reject 5".
 */
function parseApproval_(text, count) {
  const clean = String(text || "").toLowerCase()
    .replace(/[\u2012\u2013\u2014\u2212]/g, "-")
    .replace(/#/g, "")
    .replace(/(\d)\s*(?:to|through|thru)\s*(\d)/g, "$1-$2");
  const all = Array.from({ length: count }, (_, i) => i + 1);
  const numbersIn = (s) => {
    const out = [];
    const re = /(\d+)\s*-\s*(\d+)|(\d+)/g;
    let m;
    while ((m = re.exec(s))) {
      if (m[1]) for (let n = Number(m[1]); n <= Number(m[2]); n++) out.push(n);
      else out.push(Number(m[3]));
    }
    return out.filter((n) => n >= 1 && n <= count);
  };
  const actionOf = (seg) => {
    if (/\b(reject|never|drop|remove|delete)\b/.test(seg)) return "reject";
    if (/\b(don'?t|do not|not|skip|hold|wait|leave)\b/.test(seg)) return "hold";
    if (/\b(send|approve|ok|okay|go|yes|ship)\b/.test(seg)) return "send";
    return null;
  };
  const hasAll = (seg) => /^\s*(all|everything)\b/.test(seg) ||
    /\b(send|approve|ok|okay|go|yes|ship|hold|skip|reject)\s+(them\s+|it\s+)?(all|everything)\b/.test(seg);
  const state = {};
  for (const clause of clean.split(/[.;!?\n]+/)) {
    const [main, ...exceptParts] = clause.split(/\b(?:except|but not|but|apart from|other than|besides)\b/);
    const excluded = new Set(numbersIn(exceptParts.join(" ")));
    let action = null;
    for (const seg of main.split(/,|&|\band\b|\balso\b|\bthen\b|\bplus\b/)) {
      action = actionOf(seg) || action;
      const whole = hasAll(seg);
      const targets = whole ? all : numbersIn(seg);
      for (const n of targets) if (!excluded.has(n)) state[n] = action || "send";
      if (whole && (action || "send") === "send") for (const n of excluded) state[n] = "hold";
    }
  }
  const result = { send: [], hold: [], reject: [] };
  for (const n of Object.keys(state).map(Number).sort((a, b) => a - b)) result[state[n]].push(n);
  return result;
}

function readDigestReplies_(now) {
  const mine = me_();
  const rows = loadRows_();
  const byLine = new Map(rows.map((r) => [r.line, r]));
  for (let back = 0; back < CONFIG.digestReplyDays; back++) {
    const day = dayKey_(new Date(now.getTime() - back * 86400000));
    const raw = props_().getProperty(`digest:${day}`);
    if (!raw) continue;
    const digest = JSON.parse(raw);
    const thread = GmailApp.getThreadById(digest.threadId);
    if (!thread) continue;
    const replies = thread.getMessages().slice(1).filter((m) => m.getFrom().toLowerCase().indexOf(mine) >= 0);
    if (replies.length <= digest.seen) continue;
    for (const message of replies.slice(digest.seen)) {
      const words = ownWords_(message.getPlainBody());
      const decision = parseApproval_(words, digest.items.length);
      const applied = [];
      for (const [action, numbers] of Object.entries(decision)) {
        for (const n of numbers) {
          const item = digest.items[n - 1];
          const row = byLine.get(item.line);
          if (!row || row.email !== item.email) { log_(now, "digest reply", null, `item ${n} moved in the sheet; not changed`); continue; }
          if (row.sent) { if (action !== "send") log_(now, "digest reply", row, `item ${n} was already sent; cannot ${action}`); continue; }
          const status = action === "send" ? STATUS.ready : action === "reject" ? STATUS.rejected : STATUS.hold;
          set_(row, "status", status);
          row.status = status;
          applied.push(`${n} ${action}`);
        }
      }
      log_(now, "digest reply", null, applied.length ? applied.join(", ") : `not understood: "${words.slice(0, 80)}"`);
    }
    digest.seen = replies.length;
    props_().setProperty(`digest:${day}`, JSON.stringify(digest));
  }
}

// ---------- the email ----------

function footerText_() {
  const s = CONFIG.sender;
  return [`\n\n${s.name}`, `${s.title}, ${s.company}`, s.site, "", CONFIG.optOutLine, CONFIG.postalAddress].filter((x) => x !== undefined).join("\n").trim();
}

function htmlOf_(body) {
  const esc = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const s = CONFIG.sender;
  const font = "font-family:Arial,Helvetica,sans-serif";
  const words = String(body).replace(/\r\n/g, "\n").trim().split(/\n{2,}/).map((p) => `<div>${esc(p).replace(/\n/g, "<br>")}</div>`).join("<div><br></div>");
  const logo = s.logo ? `<td style="padding:0 12px 0 0;vertical-align:middle"><img src="${esc(s.logo)}" width="36" height="36" alt="${esc(s.company)}" style="display:block;border:0;border-radius:8px"></td>` : "";
  const sig = `<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin-top:18px"><tr>${logo}` +
    `<td style="vertical-align:middle;${font};font-size:13px;line-height:18px;color:#222"><strong>${esc(s.name)}</strong><br>` +
    `<span style="color:#6b6b6b">${esc(s.title)}, ${esc(s.company)}</span></td></tr></table>`;
  const small = [CONFIG.optOutLine, CONFIG.postalAddress].filter(Boolean).map(esc).join("<br>");
  return `<div dir="ltr">${words}${sig}<div style="margin-top:14px;${font};font-size:11px;line-height:16px;color:#9a9a9a">${small}</div></div>`;
}

function sendMime_({ to, subject, body, threadId, inReplyTo }) {
  const from = me_();
  const boundary = `ogtm_${Utilities.getUuid().replace(/-/g, "")}`;
  const b64 = (c) => Utilities.base64Encode(c, Utilities.Charset.UTF_8).replace(/(.{76})/g, "$1\r\n");
  const part = (type, content) => [`--${boundary}`, `Content-Type: ${type}; charset=UTF-8`, "Content-Transfer-Encoding: base64", "", b64(content)].join("\r\n");
  const headers = [
    `From: ${CONFIG.sender.name} <${from}>`,
    `To: ${to}`,
    `Subject: =?UTF-8?B?${Utilities.base64Encode(subject, Utilities.Charset.UTF_8)}?=`,
    `List-Unsubscribe: <mailto:${from}?subject=unsubscribe>`,
    "MIME-Version: 1.0",
    `Content-Type: multipart/alternative; boundary="${boundary}"`,
  ];
  if (inReplyTo) headers.push(`In-Reply-To: ${inReplyTo}`, `References: ${inReplyTo}`);
  const mime = [headers.join("\r\n"), "", part("text/plain", `${body}\n\n${footerText_()}`), part("text/html", htmlOf_(body)), `--${boundary}--`, ""].join("\r\n");
  const message = { raw: Utilities.base64EncodeWebSafe(mime, Utilities.Charset.UTF_8) };
  if (threadId) message.threadId = threadId;
  return Gmail.Users.Messages.send(message, "me");
}

// ---------- the log ----------

function log_(now, kind, row, result) {
  let sheet = book_().getSheetByName(CONFIG.logTab);
  if (!sheet) {
    sheet = book_().insertSheet(CONFIG.logTab);
    sheet.appendRow([`When (${CONFIG.timeZone})`, "What", "Row", "Name", "Email", "Subject", "Result"]);
  }
  sheet.appendRow([fmt_(now, "yyyy-MM-dd HH:mm"), kind, row ? row.line : "", row ? row.name : "", row ? row.email : "", row ? row.subject : "", result]);
}

function logOnce_(now, kind, result) {
  const key = `logged:${kind}:${dayKey_(now)}`;
  if (props_().getProperty(key)) return;
  props_().setProperty(key, "1");
  log_(now, kind, null, result);
}

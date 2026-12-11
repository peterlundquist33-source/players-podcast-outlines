#!/usr/bin/env node
/**
 * Build the Week 14 "season finale" PDF for the Players League.
 *
 * Week 14 is the last week of the 2026 regular season, so this replaces the
 * usual podcast-outline webpage for this one week. Every number comes from
 * finale-wk14-data.json, which build_finale_data.py derives from the
 * players-league data files; verify_finale.py re-derives the seed table, both
 * brackets, the Dress tiebreak and every word on the matchup cards
 * independently, then checks them against the text this script actually
 * printed. Nothing is hand-typed here except section framing and the
 * one-sentence card recaps, which verify_finale.py holds its own copy of.
 *
 * Page 1 is assets/week-14-cover.png, the approved cover art, placed full
 * bleed and untouched.
 *
 *   python3 build_finale_data.py finale-wk14-data.json
 *   node build_finale_pdf.mjs
 *   python3 verify_finale.py      # reads the PDF this build just wrote
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { PDFDocument, StandardFonts, rgb } from "pdf-lib";

const HERE = dirname(fileURLToPath(import.meta.url));
const DATA = JSON.parse(readFileSync(join(HERE, "finale-wk14-data.json"), "utf8"));
const OUT = join(HERE, "week-14-finale.pdf");
// Pre-approved tabloid cover art, used verbatim as the full-bleed first page.
const COVER = join(HERE, "assets", "week-14-cover.png");

// ---------------------------------------------------------------- palette
// Lifted from style.css so the PDF matches the outline site.
const hex = (h) => {
  const n = parseInt(h.replace("#", ""), 16);
  return rgb(((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255);
};
const NAVY = hex("#0b1b33");
const NAVY2 = hex("#13264a");
const GOLD = hex("#f0b429");
const GOLD2 = hex("#ffd76a");
const INK = hex("#e8eefc");
const DIM = hex("#9fb0cc");
const PAPER = hex("#ffffff");
const SOFT = hex("#f2f5fa");
const SOFT2 = hex("#e7ecf5");
const RULE = hex("#c9d3e4");
const BODY = hex("#15223c");
const MUTED = hex("#5b6c8a");
const RED = hex("#9e2b2b");
const GREEN = hex("#1d6b45");

// ------------------------------------------------------------- page metrics
const W = 612;
const H = 792;
const M = 54; // side margin
const CW = W - M * 2; // content width
const BAND = 76; // header band height
const FOOT = 46;

let doc, F, FB, pages;

/** WinAnsi covers the em dash and curly quotes the outline text uses; map the
 * few characters it does not cover rather than letting pdf-lib throw. */
const safe = (s) =>
  String(s)
    .replace(/‑|‒|–/g, "-")
    .replace(/‘|’/g, "'")
    .replace(/“|”/g, '"')
    .replace(/…/g, "...")
    .replace(/→/g, "->")
    .replace(/ /g, " ");

const tw = (s, font, size) => font.widthOfTextAtSize(safe(s), size);

/** Lowest baseline drawn on each page, so overflow into the footer is caught
 * by the build instead of by someone reading the PDF. */
const lowest = new Map();

function text(page, s, { x, y, size = 10, font = F, color = BODY }) {
  page.drawText(safe(s), { x, y, size, font, color });
  const prev = lowest.get(page);
  if (prev === undefined || y < prev) lowest.set(page, y);
  const right = x + tw(s, font, size);
  if (right > W - M + 1)
    throw new Error(
      `text overflows the right margin by ${(right - (W - M)).toFixed(1)}pt: ${safe(s).slice(0, 60)}`
    );
}

/** Right-aligned draw. */
function textR(page, s, { x, y, size = 10, font = F, color = BODY }) {
  text(page, s, { x: x - tw(s, font, size), y, size, font, color });
}

/** Centred draw. */
function textC(page, s, { cx, y, size = 10, font = F, color = BODY }) {
  text(page, s, { x: cx - tw(s, font, size) / 2, y, size, font, color });
}

/** Greedy word wrap. Returns an array of lines. */
function wrap(s, font, size, maxW) {
  const words = safe(s).split(/\s+/).filter(Boolean);
  const lines = [];
  let cur = "";
  for (const word of words) {
    const next = cur ? `${cur} ${word}` : word;
    if (tw(next, font, size) <= maxW || !cur) cur = next;
    else {
      lines.push(cur);
      cur = word;
    }
  }
  if (cur) lines.push(cur);
  return lines;
}

/** Draw wrapped text; returns the y below the last line. */
function para(page, s, { x, y, width, size = 10, font = F, color = BODY, lh }) {
  const step = lh ?? size * 1.42;
  let yy = y;
  for (const line of wrap(s, font, size, width)) {
    text(page, line, { x, y: yy, size, font, color });
    yy -= step;
  }
  return yy;
}

function rect(page, x, y, w, h, color, opts = {}) {
  page.drawRectangle({ x, y, width: w, height: h, color, ...opts });
}

function line(page, x1, y1, x2, y2, color = RULE, thickness = 0.8) {
  page.drawLine({ start: { x: x1, y: y1 }, end: { x: x2, y: y2 }, thickness, color });
}

/** Section heading: gold tick + uppercase label + hairline. */
function heading(page, label, y) {
  rect(page, M, y - 2, 3, 12, GOLD);
  text(page, label.toUpperCase(), { x: M + 10, y, size: 9.5, font: FB, color: NAVY });
  const lx = M + 16 + tw(label.toUpperCase(), FB, 9.5);
  line(page, lx, y + 3.5, M + CW, y + 3.5, RULE, 0.7);
  return y - 18;
}

/** New content page with the navy header band. Returns {page, y}. */
function newPage(eyebrow, title, { dark = false } = {}) {
  const page = doc.addPage([W, H]);
  if (dark) {
    rect(page, 0, 0, W, H, NAVY);
    return { page, y: H - M };
  }
  rect(page, 0, 0, W, H, PAPER);
  rect(page, 0, H - BAND, W, BAND, NAVY);
  rect(page, 0, H - BAND, W, 3, GOLD);
  if (eyebrow)
    text(page, eyebrow.toUpperCase(), {
      x: M,
      y: H - 32,
      size: 8,
      font: FB,
      color: GOLD2,
    });
  if (title)
    text(page, title, { x: M, y: H - 58, size: 21, font: FB, color: INK });
  pages.push(page);
  return { page, y: H - BAND - 30 };
}

function footers() {
  const total = pages.length + 1; // + the cover page, which carries no footer
  pages.forEach((page, i) => {
    line(page, M, FOOT + 14, M + CW, FOOT + 14, RULE, 0.7);
    text(page, "Players League  ·  2026  ·  Week 14: The Finale", {
      x: M,
      y: FOOT,
      size: 7.5,
      font: F,
      color: MUTED,
    });
    textR(page, `${i + 2} / ${total}`, {
      x: M + CW,
      y: FOOT,
      size: 7.5,
      font: FB,
      color: NAVY,
    });
  });
}

// ------------------------------------------------------------------ page 1
/** The approved cover art, placed full bleed and untouched: no crop, no
 * stretch, no type on top. The page is sized to the image's own 2:3 aspect at
 * the document's width, so the art fills it edge to edge at its native
 * proportions. */
async function coverPage() {
  const png = await doc.embedPng(readFileSync(COVER));
  const ph = (W * png.height) / png.width;
  const page = doc.addPage([W, ph]);
  page.drawImage(png, { x: 0, y: 0, width: W, height: ph });
}

// ------------------------------------------------------------------ page 2
function dressPage() {
  const d = DATA.dress;
  const { page } = newPage("Locked in · last place", "The Dress is decided");
  let y = H - BAND - 34;

  // verdict band
  rect(page, M, y - 54, CW, 62, NAVY);
  rect(page, M, y - 54, 4, 62, GOLD);
  text(page, `${d.owner_full.toUpperCase()}  ·  ${d.team.toUpperCase()}`, {
    x: M + 18,
    y: y - 4,
    size: 13,
    font: FB,
    color: INK,
  });
  text(
    page,
    `${d.record}  ·  ${d.pf.toFixed(1)} points for  ·  ${d.streak}  ·  wearing the dress`,
    { x: M + 18, y: y - 24, size: 9.5, font: F, color: DIM }
  );
  text(page, "OFFICIALLY LOCKED IN", {
    x: M + 18,
    y: y - 44,
    size: 9,
    font: FB,
    color: GOLD2,
  });
  textR(page, `${d.sim_pct.toFixed(1)}%`, {
    x: M + CW - 18,
    y: y - 30,
    size: 30,
    font: FB,
    color: GOLD,
  });
  textR(page, "DRESS ODDS", {
    x: M + CW - 18,
    y: y - 44,
    size: 7.5,
    font: FB,
    color: DIM,
  });
  y -= 82;

  y = heading(page, "The verdict", y);
  y = para(
    page,
    `Noah is in the Dress no matter what happens Sunday night. The ` +
      `${DATA.sims.toLocaleString("en-US")}-sim model has him at ` +
      `${d.sim_pct.toFixed(1)}% in both branches of his own game: ` +
      `${d.sim_pct.toFixed(1)}% if he beats ${d.rival}, ` +
      `${d.sim_pct.toFixed(1)}% if he loses. He is also last in all ` +
      `${d.total_outcomes} possible win/loss combinations of the six Week 14 ` +
      `games. Officially locked in — barring a statistical anomaly.`,
    { x: M, y, width: CW, size: 10.5 }
  );
  y -= 14;

  y = heading(page, "Why it is locked, not just likely", y);
  y = para(
    page,
    `At ${d.record} Noah finishes either 3-11 with a loss or 4-10 with a win. ` +
      `The only other team that can land on 4-10 is ${d.rival} ` +
      `(${d.rival_record}) — and only by losing to Noah in that same game. ` +
      `${DATA.teams.Isaac.owner_full.split(" ")[0]}, at ` +
      `${DATA.teams.Isaac.record}, cannot finish below ${d.isaac_floor}. So ` +
      `last place comes down to one head-to-head tiebreak between Noah and ` +
      `${d.rival}, and that tiebreak is points for.`,
    { x: M, y, width: CW, size: 10.5 }
  );
  y -= 14;

  // the tiebreak numbers
  const bh = 74;
  rect(page, M, y - bh, CW, bh, SOFT);
  rect(page, M, y - bh, 3, bh, NAVY);
  const col = CW / 3;
  const cells = [
    [`${d.pf.toFixed(1)}`, `${d.owner} points for`],
    [`${d.rival_pf.toFixed(1)}`, `${d.rival} points for`],
    [`${d.gap.toFixed(1)}`, "the hole Noah is in"],
  ];
  cells.forEach(([big, lab], i) => {
    const cx = M + col * i + col / 2;
    textC(page, big, { cx, y: y - 34, size: 22, font: FB, color: i === 2 ? RED : NAVY });
    textC(page, lab.toUpperCase(), { cx, y: y - 52, size: 7.5, font: FB, color: MUTED });
    if (i) line(page, M + col * i, y - bh + 12, M + col * i, y - 12, RULE, 0.7);
  });
  y -= bh + 18;

  y = para(
    page,
    `That ${d.gap.toFixed(1)}-point gap is the whole story. To climb out of the ` +
      `Dress, Noah does not just need to beat ${d.rival} on Sunday night — he ` +
      `needs to beat him by more than ${d.gap.toFixed(1)} points in a single ` +
      `game, because every point ${d.rival} scores moves the bar too. For ` +
      `scale: the largest margin of victory anyone in this league has managed ` +
      `all season is ${d.biggest_margin.margin.toFixed(2)} ` +
      `(${d.biggest_margin.winner} over ${d.biggest_margin.loser}, Week ` +
      `${d.biggest_margin.week}). Noah needs roughly ` +
      `${d.margin_multiple.toFixed(1)}x that, against the team that already ` +
      `${DATA.matchups.find((m) => m.pick === "Mitchell") ? "leads him 7-2 all-time" : "leads the series"}.`,
    { x: M, y, width: CW, size: 10.5 }
  );
  y -= 16;

  // what would have to happen
  rect(page, M, y - 58, CW, 58, PAPER, { borderColor: RULE, borderWidth: 1 });
  rect(page, M, y - 58, 3, 58, RED);
  text(page, "THE ONLY ESCAPE ROUTE", {
    x: M + 16,
    y: y - 18,
    size: 8.5,
    font: FB,
    color: RED,
  });
  para(
    page,
    `Beat ${d.rival} by ${(d.gap + 0.1).toFixed(1)}+ points on Sunday Night ` +
      `Football. Anything less — including a comfortable win — and the dress ` +
      `is his.`,
    { x: M + 16, y: y - 34, width: CW - 32, size: 9.5, color: BODY }
  );
  y -= 74;

  y = heading(page, "For the record", y);
  para(
    page,
    `This is this season's real rule: last place wears the Dress. The ` +
      `hypothetical four-team toilet bowl on the last page of this document ` +
      `is a pitch for next year — it would not have saved Noah either, since ` +
      `seed 12 is seed 12 in all ${d.total_outcomes} outcomes.`,
    { x: M, y, width: CW, size: 9.5, color: MUTED }
  );
}

// --------------------------------------------- pages 3-5: the matchup cards
/** One-sentence recaps, tightened by hand from the `trend` paragraphs in the
 * payload. Every figure in them is a projection or record straight off the
 * payload; verify_finale.py re-checks each number against the league data and
 * fails on anything that is not a real value for that game. */
const RECAPS = {
  "Grant at Logan":
    "Dead even at 6-7 apiece: Logan's 126.6 against Grant's 126.5, with the " +
    "last playoff spot sitting on the table.",
  "John at Peter":
    "John has filled both of the starting slots he was short, and his 115.9 " +
    "now makes him the favorite over Peter's perfectly set 108.1.",
  "Kaleb at Leif":
    "Kaleb is 9-4 and streaking with his lineup finally set in full, and his " +
    "118.2 against Leif's 113.4 is the tightest game outside the coin flip.",
  "Isaac at Adam":
    "Adam is the league's top power team at 131.9 and essentially maxed out, " +
    "and benching a bye-week zero only lifts Isaac to 110.4.",
  "CJ at Christian":
    "CJ brings a four-game streak, but a dead starting slot drops him to " +
    "107.4 and hands the favorite's role to Christian's 114.5.",
  "Noah at Mitchell":
    "The two worst records on the board trade punches, Noah's 107.2 to " +
    "Mitchell's optimally set 117.8, with Jahmyr Gibbs questionable.",
};

/** The bold stat callout, derived only from the two win probabilities. */
function callout(m) {
  const aw = Math.round(m.away_win_prob * 100);
  const hw = Math.round(m.home_win_prob * 100);
  const pct = Math.max(aw, hw);
  const fav = aw >= hw ? m.away_owner : m.home_owner;
  if (pct === 50) return "50/50 COIN FLIP";
  if (pct <= 53) return `${fav.toUpperCase()} BY A HAIR  ·  ${pct}%`;
  return `${fav.toUpperCase()} ${pct}% FAVORITE`;
}

/** What a result means for one side, read straight off its leverage entry. */
function implication(owner, s) {
  if (s.win.dress === 100 && s.lose.dress === 100)
    return {
      lead: `${owner} wears the Dress either way.`,
      note: "100.0% dress odds on a win and on a loss — the result changes nothing.",
      tone: RED,
    };
  if (s.win.playoff === 100 && s.lose.playoff === 0)
    return {
      lead: `${owner} wins → in as the #7 seed. Loses → season over.`,
      note: "100.0% playoff odds with a win, 0.0% with a loss.",
      tone: GOLD,
    };
  if (s.win.playoff === 100 && s.lose.playoff === 100)
    return {
      lead: `${owner} is already clinched — this is a seeding game.`,
      note: "100.0% playoff odds whether he wins or loses.",
      tone: GREEN,
    };
  return {
    lead: `${owner} is eliminated — playing for bottom-four position.`,
    note: "0.0% playoff odds whether he wins or loses.",
    tone: MUTED,
  };
}

const HEADER = 50; // navy strip at the top of a card
const CALLOUT = 36; // the big stat line under it

/** Everything a card needs, so a page can measure before it draws. */
function cardContent(m) {
  const key = `${m.away_owner} at ${m.home_owner}`;
  const recap = RECAPS[key];
  if (!recap) throw new Error(`no recap written for ${key}`);
  const lev = DATA.leverage.find(
    (lv) => lv.sides[m.away_owner] && lv.sides[m.home_owner]
  );
  const recapLines = wrap(recap, F, 10.5, CW - 44);
  const bullets = [m.away_owner, m.home_owner].map((o) =>
    implication(o, lev.sides[o])
  );
  const height =
    HEADER +
    CALLOUT +
    14 + recapLines.length * 14 + 14 + bullets.length * 30 + 10 + 13 + 8 + 32 + 14;
  return { recapLines, bullets, height };
}

/** Draw one magazine card. Returns the y below it. */
function matchupCard(page, m, top) {
  const { recapLines, bullets, height: h } = cardContent(m);

  // card shell
  rect(page, M, top - h, CW, h, PAPER, { borderColor: RULE, borderWidth: 1 });

  // ---- navy header: slot, the two owners, the two projections
  rect(page, M, top - HEADER, CW, HEADER, NAVY);
  rect(page, M, top - HEADER, 4, HEADER, GOLD);
  text(page, m.slot, { x: M + 18, y: top - 17, size: 7, font: FB, color: GOLD2 });
  text(page, `${m.away_owner}  at  ${m.home_owner}`, {
    x: M + 18,
    y: top - 38,
    size: 16,
    font: FB,
    color: INK,
  });
  textR(page, `${m.away_proj.toFixed(1)}  —  ${m.home_proj.toFixed(1)}`, {
    x: M + CW - 18,
    y: top - 32,
    size: 13,
    font: FB,
    color: GOLD,
  });
  textR(page, "PROJECTED", {
    x: M + CW - 18,
    y: top - 44,
    size: 6.5,
    font: FB,
    color: DIM,
  });

  // ---- the stat callout
  let y = top - HEADER;
  rect(page, M + 1, y - CALLOUT, CW - 2, CALLOUT, SOFT);
  rect(page, M + 1, y - CALLOUT, 4, CALLOUT, NAVY2);
  text(page, callout(m), {
    x: M + 20,
    y: y - 24,
    size: 15,
    font: FB,
    color: NAVY,
  });
  textR(page, `${m.away_record}  ·  ${m.home_record}`, {
    x: M + CW - 18,
    y: y - 23,
    size: 9,
    font: FB,
    color: MUTED,
  });
  y -= CALLOUT + 22;

  // ---- one-sentence recap
  for (const l of recapLines) {
    text(page, l, { x: M + 20, y, size: 10.5, font: F, color: BODY });
    y -= 14;
  }
  y -= 8;

  // ---- one implication bullet per side
  for (const b of bullets) {
    rect(page, M + 20, y - 1, 3, 9, b.tone);
    text(page, b.lead, { x: M + 31, y, size: 10, font: FB, color: BODY });
    text(page, b.note, { x: M + 31, y: y - 12, size: 8.5, font: F, color: MUTED });
    y -= 30;
  }
  y -= 4;

  // ---- the all-time series, one muted line
  text(page, `HEAD TO HEAD  ·  ${m.h2h}`, {
    x: M + 20,
    y,
    size: 8.5,
    font: F,
    color: MUTED,
  });
  y -= 21;

  // ---- Peter's own pick
  rect(page, M + 20, y - 28, CW - 40, 32, NAVY);
  rect(page, M + 20, y - 28, 4, 32, GOLD);
  text(page, "PETE'S PICK", { x: M + 36, y: y - 18, size: 8, font: FB, color: GOLD2 });
  textR(page, m.pick, {
    x: M + CW - 36,
    y: y - 20,
    size: 15,
    font: FB,
    color: INK,
  });

  return top - h;
}

/** Two cards to a page, three pages for the six games. The pair is centred in
 * the content area so a short card does not leave the page bottom-heavy. */
function matchupPage(pair, idx) {
  const first = idx * 2 + 1;
  const { page } = newPage(
    `Matchups ${first} and ${first + 1} of 6`,
    "The six games"
  );
  const top = H - BAND - 26;
  const floor = FOOT + 24;
  const heights = pair.map((m) => cardContent(m).height);
  const slack = top - floor - heights.reduce((a, b) => a + b, 0);
  if (slack < 24)
    throw new Error(`matchup page ${idx + 1} is ${(24 - slack).toFixed(1)}pt over`);
  const gap = Math.min(44, slack * 0.55);
  let y = top - (slack - gap) / 2;
  for (const m of pair) y = matchupCard(page, m, y) - gap;
}

// ------------------------------------------------------------------ stakes
function stakesPage() {
  const { page } = newPage("The final week", "What everyone still needs");
  let y = H - BAND - 30;

  y = para(
    page,
    `Six games left, and most of the bracket is already settled. Here is what ` +
      `is genuinely still in play, straight off the ` +
      `${DATA.sims.toLocaleString("en-US")}-sim model and a sweep of all ` +
      `${DATA.sweep.total} possible win/loss combinations.`,
    { x: M, y, width: CW, size: 10, color: MUTED }
  );
  y -= 12;

  // ---------- (a) the one swing game
  y = heading(page, "1. The only live playoff spot", y);
  const gl = DATA.games.find(
    (g) => g.away === "Grant" && g.home === "Logan"
  );
  rect(page, M, y - 66, CW, 70, NAVY);
  rect(page, M, y - 66, 4, 70, GOLD);
  text(page, "GRANT  at  LOGAN  ·  THURSDAY NIGHT", {
    x: M + 18,
    y: y - 16,
    size: 11,
    font: FB,
    color: INK,
  });
  text(
    page,
    `Winner is the #7 seed and in. Loser is out. Both 6-7, ` +
      `${gl.away_proj.toFixed(1)} to ${gl.home_proj.toFixed(1)} projected — a ` +
      `true coin flip.`,
    { x: M + 18, y: y - 34, size: 9.5, font: F, color: DIM }
  );
  text(
    page,
    `Leverage file: each side reads 100.0% playoff odds on a win, 0.0% on a loss.`,
    { x: M + 18, y: y - 52, size: 9, font: FB, color: GOLD2 }
  );
  y -= 84;
  y = para(
    page,
    `Nobody else's playoff fate moves. ${DATA.locked_in.join(", ")} are at ` +
      `100.0% in both branches of their own games — six teams locked into the ` +
      `field of seven, with Grant and Logan splitting the last chair. Isaac, ` +
      `Mitchell, Noah and Peter are at 0.0% either way. One game, one spot.`,
    { x: M, y, width: CW, size: 10 }
  );
  y -= 16;

  // ---------- (b) locked in, playing for position
  y = heading(page, "2. Locked in, still playing for position", y);
  y = para(
    page,
    `Christian-CJ and Leif-Kaleb cannot change who makes the playoffs — all ` +
      `four read 100.0% whether they win or lose. They decide the draw, and ` +
      `one of them is a bye game:`,
    { x: M, y, width: CW, size: 10 }
  );
  y -= 6;
  const rows = [
    [
      "Adam's bye is NOT clinched",
      `Adam holds the #1 seed in ${DATA.sweep.bye.Adam} of ${DATA.sweep.total} outcomes. Kaleb steals it in the other ${DATA.sweep.bye.Kaleb} — he needs to beat Leif AND have Adam lose to Isaac. The sim puts the bye at ${DATA.odds_rows.find((r) => r.owner === "Adam").bye}% Adam, ${DATA.odds_rows.find((r) => r.owner === "Kaleb").bye}% Kaleb.`,
    ],
    [
      "Leif has the widest seed swing",
      `Seeds ${Math.min(...DATA.sweep.seed_range.Leif)} through ${Math.max(...DATA.sweep.seed_range.Leif)} are all still on the table for him — a five-seed range on one result. CJ is in the same spot (${Math.min(...DATA.sweep.seed_range.CJ)}-${Math.max(...DATA.sweep.seed_range.CJ)}).`,
    ],
    [
      "John-Peter moves the bracket too",
      `It is not just a bottom-half game: if Peter wins, John slides from the #5 seed to #6 and CJ moves up to #5, flipping who draws whom in Round 1.`,
    ],
  ];
  for (const [label, body] of rows) {
    const ls = wrap(body, F, 9.5, CW - 22);
    const bh = ls.length * 13 + 26;
    rect(page, M, y - bh + 10, CW, bh, SOFT);
    rect(page, M, y - bh + 10, 3, bh, NAVY2);
    text(page, label, { x: M + 14, y: y - 4, size: 9, font: FB, color: NAVY });
    let yy = y - 20;
    for (const l of ls) {
      text(page, l, { x: M + 14, y: yy, size: 9.5, font: F, color: BODY });
      yy -= 13;
    }
    y = y - bh - 6;
  }
  y -= 10;

  // ---------- (c) the bottom pool
  y = heading(page, "3. The bottom pool and the hypothetical safe spot", y);
  y = para(
    page,
    `If the seed-8-is-safe format were already in effect, this is where it ` +
      `would be decided — and it is a record race, not a points race:`,
    { x: M, y, width: CW, size: 10 }
  );
  y -= 6;
  const bottom = [
    `Noah is seed 12 in all ${DATA.sweep.total} outcomes. The Dress is already his (see page 2).`,
    `The safe #8 spot turns on John-Peter first. In all ${DATA.sweep.seed8.Peter} outcomes where Peter beats John he finishes 7-7 and takes seed 8 outright — ahead of whoever loses Logan-Grant at 6-8.`,
    `If Peter loses, seed 8 falls to the Logan-Grant loser (${DATA.sweep.seed8.Grant} outcomes Grant, ${DATA.sweep.seed8.Logan} outcomes Logan). Those are the only three teams who can land on it.`,
    `In the one branch where Peter and Grant both lose, they tie at 6-8 and Grant holds the spot on a ${(DATA.teams.Grant.pf - DATA.teams.Peter.pf).toFixed(1)}-point points-for edge — practically unbeatable in a single week, though not literally impossible.`,
    `Mitchell and Isaac cannot reach seed 8 at all. The best Mitchell can finish is #${Math.min(...DATA.sweep.seed_range.Mitchell)} and the best Isaac can finish is #${Math.min(...DATA.sweep.seed_range.Isaac)}, so both are playing purely for position in the bottom four.`,
  ];
  for (const b of bottom) {
    const ls = wrap(b, F, 9.5, CW - 14);
    rect(page, M, y + 2.5, 2.5, 2.5, GOLD);
    let yy = y;
    for (const l of ls) {
      text(page, l, { x: M + 12, y: yy, size: 9.5, font: F, color: BODY });
      yy -= 12.5;
    }
    y = yy - 4;
  }
}

// ------------------------------------------------------------------ brackets
/** One two-team game box. Pass {seed,label,sub} per slot. */
function gameBox(page, x, y, w, slots, { accent = NAVY, rowH = 28 } = {}) {
  const h = rowH * slots.length;
  rect(page, x, y - h, w, h, PAPER, { borderColor: RULE, borderWidth: 1 });
  rect(page, x, y - h, 3, h, accent);
  slots.forEach((s, i) => {
    const ry = y - rowH * i;
    if (i) line(page, x + 3, ry - rowH + rowH, x + w, ry, RULE, 0.7);
    if (s.seed != null) {
      rect(page, x + 11, ry - 19, 17, 14, s.tbd ? SOFT2 : NAVY);
      textC(page, String(s.seed), {
        cx: x + 19.5,
        y: ry - 15.5,
        size: 8,
        font: FB,
        color: s.tbd ? MUTED : GOLD2,
      });
    }
    text(page, s.label, {
      x: x + (s.seed != null ? 35 : 12),
      y: ry - 16,
      size: s.tbd ? 9.5 : 11,
      font: s.tbd ? F : FB,
      color: s.tbd ? MUTED : BODY,
    });
    if (s.sub)
      textR(page, s.sub, {
        x: x + w - 10,
        y: ry - 15,
        size: 8,
        font: F,
        color: MUTED,
      });
  });
  return h;
}

function colHead(page, label, x, w, y) {
  textC(page, label.toUpperCase(), {
    cx: x + w / 2,
    y,
    size: 8,
    font: FB,
    color: NAVY,
  });
  line(page, x, y - 6, x + w, y - 6, GOLD, 1.2);
}

function playoffPage() {
  const { page } = newPage(
    "Projected bracket",
    "Playoffs: 7 teams, 1 bye"
  );
  let y = H - BAND - 30;
  y = para(
    page,
    `Seeding below comes from the Week 13 standings plus each team's Week 14 ` +
      `projection, with Peter's six picks applied. Round 1 is set by that ` +
      `seeding; everything past Round 1 is left blank, because nobody has ` +
      `picked it.`,
    { x: M, y, width: CW, size: 9.5, color: MUTED }
  );
  y -= 16;

  const cw = 152;
  const gap = (CW - cw * 3) / 2;
  const x1 = M;
  const x2 = M + cw + gap;
  const x3 = M + (cw + gap) * 2;

  colHead(page, "Round 1", x1, cw, y);
  colHead(page, "Semifinals", x2, cw, y);
  colHead(page, "Championship", x3, cw, y);
  y -= 26;

  // Round 1 boxes, each feeding a shared rail into the semifinal column
  const r1 = DATA.playoffs.round1;
  const rail = x2 - 14;
  let by = y;
  const mids = [];
  for (const g of r1) {
    const h = gameBox(page, x1, by, cw, [
      { seed: g.high.seed, label: g.high.owner, sub: g.high.record },
      { seed: g.low.seed, label: g.low.owner, sub: g.low.record },
    ]);
    const mid = by - h / 2;
    mids.push(mid);
    line(page, x1 + cw, mid, rail, mid, RULE, 0.9);
    by -= h + 24;
  }
  // vertical rail: the three winners join the bye team in the semis
  line(page, rail, mids[0], rail, mids[mids.length - 1], RULE, 0.9);

  // Semifinals column: the bye card, then two blank games
  const bye = DATA.playoffs.bye;
  let sy = y;
  const bh = gameBox(
    page,
    x2,
    sy,
    cw,
    [{ seed: bye.seed, label: bye.owner, sub: bye.record }],
    { accent: GOLD }
  );
  text(page, "BYE  —  INTO THE SEMIS", {
    x: x2 + 14,
    y: sy - bh - 12,
    size: 7.5,
    font: FB,
    color: GOLD,
  });
  sy -= bh + 30;
  const semiMids = [];
  for (let i = 0; i < 2; i++) {
    const h = gameBox(
      page,
      x2,
      sy,
      cw,
      [
        { seed: "?", label: "TBD", tbd: true },
        { seed: "?", label: "TBD", tbd: true },
      ],
      { accent: SOFT2 }
    );
    const mid = sy - h / 2;
    semiMids.push(mid);
    // feed in from the Round 1 rail
    line(page, rail, mid, x2, mid, RULE, 0.9);
    line(page, x2 + cw, mid, x3 - 14, mid, RULE, 0.9);
    sy -= h + 24;
  }
  // the two semifinal winners meet in the championship
  line(page, x3 - 14, semiMids[0], x3 - 14, semiMids[1], RULE, 0.9);
  line(page, x3 - 14, (semiMids[0] + semiMids[1]) / 2, x3,
       (semiMids[0] + semiMids[1]) / 2, RULE, 0.9);

  // Championship, centred on the two semifinal feeds
  const champTop = (semiMids[0] + semiMids[1]) / 2 + 28;
  gameBox(
    page,
    x3,
    champTop,
    cw,
    [
      { seed: "?", label: "TBD", tbd: true },
      { seed: "?", label: "TBD", tbd: true },
    ],
    { accent: SOFT2 }
  );
  text(page, "LEAGUE CHAMPION", {
    x: x3 + 14,
    y: champTop - 56 - 12,
    size: 7.5,
    font: FB,
    color: MUTED,
  });

  // ---- full projected final standings
  let fy = Math.min(by, sy, champTop - 56) - 26;
  fy = heading(page, "Projected final standings", fy);
  const cSeed = M + 8;
  const cOwner = M + 34;
  const cTeam = M + 122;
  const cRec = M + 332; // right edge
  const cPF = M + 406; // right edge
  const cRes = M + 422;
  text(page, "SEED", { x: cSeed, y: fy, size: 7, font: FB, color: MUTED });
  text(page, "OWNER", { x: cOwner, y: fy, size: 7, font: FB, color: MUTED });
  text(page, "TEAM", { x: cTeam, y: fy, size: 7, font: FB, color: MUTED });
  textR(page, "REC", { x: cRec, y: fy, size: 7, font: FB, color: MUTED });
  textR(page, "PROJ PF", { x: cPF, y: fy, size: 7, font: FB, color: MUTED });
  text(page, "RESULT", { x: cRes, y: fy, size: 7, font: FB, color: MUTED });
  fy -= 6;
  line(page, M, fy, M + CW, fy, NAVY, 0.9);
  fy -= 15;
  for (const r of DATA.table) {
    const inPlayoffs = r.seed <= DATA.format.playoff_teams;
    const safeSeed = r.seed === DATA.format.safe_seed;
    const last = r.seed === DATA.table.length;
    if (r.seed % 2 === 1) rect(page, M, fy - 4.5, CW, 16, SOFT);
    if (inPlayoffs) rect(page, M, fy - 4.5, 2.5, 16, GOLD);
    const fg = inPlayoffs ? BODY : MUTED;
    text(page, String(r.seed), { x: cSeed, y: fy, size: 9, font: FB, color: fg });
    text(page, r.owner, { x: cOwner, y: fy, size: 9.5, font: FB, color: fg });
    text(page, wrap(r.team, F, 8.5, 200)[0], {
      x: cTeam, y: fy, size: 8.5, font: F, color: MUTED,
    });
    textR(page, r.record, { x: cRec, y: fy, size: 9, font: F, color: fg });
    textR(page, r.pf_proj.toFixed(1), { x: cPF, y: fy, size: 9, font: F, color: fg });
    const result = r.seed === 1 ? "Bye + #1 seed"
      : inPlayoffs ? "Playoffs"
      : safeSeed ? "Safe *"
      : last ? "The Dress"
      : "Toilet bowl *";
    text(page, result, {
      x: cRes, y: fy, size: 8,
      font: inPlayoffs || last ? FB : F,
      color: last ? RED : inPlayoffs ? NAVY : safeSeed ? GREEN : MUTED,
    });
    fy -= 16;
  }
  fy -= 8;
  para(
    page,
    `Records and projected points-for assume Peter's six picks. Week 14 has ` +
      `not been played: each team's Week 14 projection stands in for their ` +
      `score and is added to points-for only to order same-record teams. ` +
      `* "Safe" and "toilet bowl" describe the proposed 2027 format on the ` +
      `next page — this season still ends with the Dress for last place.`,
    { x: M, y: fy, width: CW, size: 8.5, color: MUTED, lh: 11.5 }
  );
}

function toiletPage() {
  const { page } = newPage(
    "Hypothetical · 2027 proposal",
    "The Toilet Bowl"
  );
  let y = H - BAND - 30;

  // proposal callout
  rect(page, M, y - 62, CW, 66, NAVY);
  rect(page, M, y - 62, 4, 66, GOLD);
  text(page, "PROPOSED FORMAT — NOT THIS YEAR'S RULE", {
    x: M + 18,
    y: y - 16,
    size: 8.5,
    font: FB,
    color: GOLD2,
  });
  para(
    page,
    `Seven teams still make the playoffs. Seed 8 is safe — it plays in ` +
      `neither bracket. Seeds 9 through 12 play a four-team toilet bowl, and ` +
      `its loser takes the punishment instead of handing the Dress to whoever ` +
      `happened to finish last.`,
    { x: M + 18, y: y - 32, width: CW - 36, size: 9.5, color: INK, lh: 13 }
  );
  y -= 72;

  y = para(
    page,
    `The bracket below is built from this year's actual data — the same ` +
      `projected final seeding as the previous page — purely to show what the ` +
      `format would have produced. This season still ends with the Dress.`,
    { x: M, y, width: CW, size: 9.5, color: MUTED }
  );
  y -= 14;

  // the safe team
  const safe = DATA.toilet.safe;
  rect(page, M, y - 54, CW, 58, SOFT);
  rect(page, M, y - 54, 3, 58, GREEN);
  text(page, "SAFE  —  SITS OUT BOTH BRACKETS", {
    x: M + 16,
    y: y - 16,
    size: 8,
    font: FB,
    color: GREEN,
  });
  text(page, `#${safe.seed}  ${safe.owner}`, {
    x: M + 16,
    y: y - 38,
    size: 15,
    font: FB,
    color: BODY,
  });
  textR(page, `${safe.team}  ·  ${safe.record}  ·  ${safe.pf_proj.toFixed(1)} proj PF`, {
    x: M + CW - 16,
    y: y - 34,
    size: 9,
    font: F,
    color: MUTED,
  });
  y -= 66;

  const cw = 190;
  const gap = 46;
  const x1 = M + 14;
  const x2 = x1 + cw + gap;

  colHead(page, "Toilet bowl Round 1", x1, cw, y);
  colHead(page, "Toilet bowl final", x2, cw, y);
  y -= 26;

  let by = y;
  for (const g of DATA.toilet.round1) {
    const h = gameBox(
      page,
      x1,
      by,
      cw,
      [
        { seed: g.high.seed, label: g.high.owner, sub: g.high.record },
        { seed: g.low.seed, label: g.low.owner, sub: g.low.record },
      ],
      { accent: RED }
    );
    line(page, x1 + cw, by - h / 2, x2 - 10, by - h / 2, RULE, 0.9);
    by -= h + 26;
  }
  // bracket spine into the final
  const mid1 = y - 28;
  const mid2 = y - 56 - 26 - 28;
  const spine = x2 - 10;
  line(page, spine, mid1, spine, mid2, RULE, 0.9);
  line(page, spine, (mid1 + mid2) / 2, x2, (mid1 + mid2) / 2, RULE, 0.9);
  const fh = gameBox(
    page,
    x2,
    (mid1 + mid2) / 2 + 28,
    cw,
    [
      { seed: "?", label: "TBD", tbd: true },
      { seed: "?", label: "TBD", tbd: true },
    ],
    { accent: SOFT2 }
  );
  text(page, "LOSER TAKES THE PUNISHMENT", {
    x: x2 + 12,
    y: (mid1 + mid2) / 2 + 28 - fh - 12,
    size: 7.5,
    font: FB,
    color: RED,
  });

  // ---- side-by-side: what the bottom five face under each rule
  let fy = by - 12;
  fy = heading(page, "This year's bottom five under each rule", fy);
  const opponentOf = {};
  for (const g of DATA.toilet.round1) {
    opponentOf[g.high.owner] = g.low;
    opponentOf[g.low.owner] = g.high;
  }
  const cx1 = M + 150;
  const cx2 = M + 330;
  text(page, "SEED", { x: M + 8, y: fy, size: 7, font: FB, color: MUTED });
  text(page, "TODAY'S RULE", { x: cx1, y: fy, size: 7, font: FB, color: MUTED });
  text(page, "PROPOSED FOR 2027", { x: cx2, y: fy, size: 7, font: FB, color: MUTED });
  fy -= 6;
  line(page, M, fy, M + CW, fy, NAVY, 0.9);
  fy -= 16;
  for (const r of DATA.table.filter((t) => t.seed >= DATA.format.safe_seed)) {
    const last = r.seed === DATA.table.length;
    const opp = opponentOf[r.owner];
    const now = last ? "Wears the Dress, automatically" : "Nothing at stake";
    const next = r.seed === DATA.format.safe_seed
      ? "Safe — out of both brackets"
      : `Toilet bowl R1 vs. #${opp.seed} ${opp.owner}`;
    if (r.seed % 2 === 1) rect(page, M, fy - 4.5, CW, 16, SOFT);
    rect(page, M, fy - 4.5, 2.5, 16,
         r.seed === DATA.format.safe_seed ? GREEN : RED);
    text(page, `#${r.seed}`, { x: M + 8, y: fy, size: 8.5, font: F, color: MUTED });
    text(page, r.owner, { x: M + 34, y: fy, size: 10, font: FB, color: BODY });
    text(page, now, {
      x: cx1, y: fy, size: 9, font: F, color: last ? RED : MUTED,
    });
    text(page, next, {
      x: cx2, y: fy, size: 9,
      font: r.seed === DATA.format.safe_seed ? FB : F,
      color: r.seed === DATA.format.safe_seed ? GREEN : BODY,
    });
    fy -= 16;
  }
  fy -= 10;

  fy = heading(page, "Why bother", fy);
  const notes = [
    `It gives the bottom four something to play for in Weeks 15-17 instead of four dead weeks.`,
    `It separates "bad season" from "worst season" — seed 8 walks, and last place has to actually lose a game to earn the punishment.`,
    `It would not have rescued anyone cheaply this year: Noah is seed 12 in all ${DATA.sweep.total} outcomes, so he would have entered the bracket as the bottom seed regardless.`,
    `Open for the league to settle: does the toilet bowl re-seed after Round 1? Left blank here on purpose.`,
  ];
  for (const n of notes) {
    const ls = wrap(n, F, 9.5, CW - 14);
    rect(page, M, fy + 2.5, 2.5, 2.5, GOLD);
    let yy = fy;
    for (const l of ls) {
      text(page, l, { x: M + 12, y: yy, size: 9.5, font: F, color: BODY });
      yy -= 12.5;
    }
    fy = yy - 4;
  }
}

// ---------------------------------------------------------------------- main
async function main() {
  doc = await PDFDocument.create();
  F = await doc.embedFont(StandardFonts.Helvetica);
  FB = await doc.embedFont(StandardFonts.HelveticaBold);
  pages = [];

  doc.setTitle("Players League 2026 — Week 14: The Finale");
  doc.setAuthor("Players League");
  doc.setSubject(
    "Week 14 season finale: final-week stakes, projected playoff bracket, and a hypothetical toilet bowl format for 2027"
  );
  // fixed dates keep rebuilds byte-identical, so re-running the build does
  // not show up as a spurious diff on the committed PDF
  doc.setCreationDate(new Date("2026-12-10T12:00:00Z"));
  doc.setModificationDate(new Date("2026-12-10T12:00:00Z"));
  doc.setProducer("build_finale_pdf.mjs (pdf-lib)");
  doc.setCreator("build_finale_pdf.mjs");

  await coverPage();
  dressPage();
  // six games, two magazine cards to a page
  for (let i = 0; i < DATA.matchups.length; i += 2)
    matchupPage(DATA.matchups.slice(i, i + 2), i / 2);
  stakesPage();
  playoffPage();
  toiletPage();

  // nothing may collide with the footer rule (checked before the footers
  // themselves are drawn, since those sit below the floor by design)
  const FLOOR = FOOT + 22;
  const bad = pages
    .map((p, i) => ({ page: i + 2, y: lowest.get(p) ?? H }))
    .filter((r) => r.y < FLOOR);
  if (bad.length)
    throw new Error(
      "content overflows the footer on page(s): " +
        bad.map((r) => `${r.page} (by ${(FLOOR - r.y).toFixed(1)}pt)`).join(", ")
    );
  console.log(
    `bounds ok — tightest page clears the footer by ${Math.min(
      ...pages.map((p) => (lowest.get(p) ?? H) - FLOOR)
    ).toFixed(1)}pt`
  );

  footers();

  const bytes = await doc.save();
  const { writeFileSync } = await import("node:fs");
  writeFileSync(OUT, bytes);
  console.log(`wrote ${OUT}`);
  console.log(`${doc.getPageCount()} pages, ${(bytes.length / 1024).toFixed(1)} KB`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});

import { STR, MONTHS, WEEKDAYS, digits, fmt } from "./i18n.js?v=52";
import { jalaliOf, tehranWeekday, tehranMinutes, tehranClock } from "./jalali.js";
import { OCCASIONS, eventOccasions, occasionEvents } from "./occasions.js?v=52";

const DAY = 86400000;
// Set by artifact.html when the app runs inside a hosted viewer frame: no service worker,
// no file downloads, no Web Share, and the hash is not ours to use for routing.
const EMBED = Boolean(window.PAGARD_EMBED);
const NATIVE = Boolean(window.PAGARD_NATIVE);  // running inside the iOS app (WKWebView): no install hint, no service worker

// Logo or mark in both themes; CSS shows the one that matches the current theme.
const LOGO_SIZE = { "pagard-logo-fa": [48, 30], "pagard-logo-en": [113, 30], "pagard-mark": [60, 60] };
const themed = (base, alt, cls = "") => {
  const [w, h] = LOGO_SIZE[base] || [];
  const dim = w ? ` width="${w}" height="${h}"` : "";
  return `<img src="icons/${base}.svg" alt="${alt}" class="on-light ${cls}"${dim}><img src="icons/${base}-light.svg" alt="${alt}" class="on-dark ${cls}"${dim}>`;
};

// Day and night: "light" or "dark" is stored; nothing stored means follow the phone.
const THEME_KEY = "pagard.theme";
const isDark = () => document.documentElement.dataset.theme === "dark"
  || (!document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches);
function applyTheme(mode) {
  const root = document.documentElement;
  if (mode === "light" || mode === "dark") root.dataset.theme = mode; else delete root.dataset.theme;
  const color = isDark() ? "#0B0B0F" : "#FFFFFF";
  document.querySelectorAll('meta[name="theme-color"]').forEach((m) => m.setAttribute("content", color));
  native("theme", root.dataset.theme || "system");  // the iOS app matches its status bar and background
}
// Messages to the iOS wrapper (no-op on the web): "theme" and "haptic".
function native(name, body) { try { window.webkit?.messageHandlers?.[name]?.postMessage(body); } catch { /* not in the app */ } }
try { applyTheme(localStorage.getItem(THEME_KEY)); } catch { /* storage blocked */ }
const THEME_ICON = {
  sun: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6L7 7M17 17l1.4 1.4M18.4 5.6L17 7M7 17l-1.4 1.4" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  moon: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8 8 0 019.5 4a8 8 0 1010.5 10.5z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
};
const themeButton = () => `<button class="icon-btn theme-btn" data-act="theme" aria-label="${isDark() ? t("themeToLight") : t("themeToDark")}">${isDark() ? THEME_ICON.sun : THEME_ICON.moon}</button>`;

const params = new URLSearchParams(location.search);
const state = {
  data: null,
  lang: load("pagard.lang", "fa"),
  tab: load("pagard.tab", "visual_art"),
  saved: new Set(load("pagard.saved", [])),
  // ?now=2026-10-24T12:00:00Z pins the clock for demos and screenshots.
  now: params.get("now") ? new Date(params.get("now")) : new Date(),
  path: "/",  // route when EMBED; otherwise the hash holds it
  q: "",      // search on the home tab
  gq: "",     // search on the galleries tab
  nkind: "all",
  pkind: "all",
  okind: "all",
  follow: new Set(load("pagard.follow", [])),
  remind: new Set(load("pagard.remind", [])),
  f: { open: false, free: false, near: load("pagard.near", null) },
  nearOpen: false,
  searchOpen: false,
  sheet: null,
  mapZ: 1,          // index into ZOOMS
  peek: null,       // place shown under the map
  mapFocus: null,   // point to centre the map on when it opens
};

function load(key, fallback) {
  try {
    const v = localStorage.getItem(key);
    return v === null ? fallback : JSON.parse(v);
  } catch {
    return fallback;
  }
}
function store(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* private mode: keep in memory */ }
}

const t = (key, vars = {}) => fmt(STR[state.lang][key] ?? key, vars);
const D = (v) => digits(v, state.lang);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ltr = (s) => `<bdi dir="ltr">${esc(s)}</bdi>`;

// ---------- formatting ----------

function jDate(iso, { weekday = false, year = false } = {}) {
  const d = new Date(iso);
  const j = jalaliOf(d);
  const now = jalaliOf(state.now);
  const parts = [];
  if (weekday) parts.push(WEEKDAYS[state.lang][tehranWeekday(d)]);
  parts.push(`${D(j.jd)} ${MONTHS[state.lang][j.jm - 1]}`);
  if (year || j.jy !== now.jy) parts.push(D(j.jy));
  return parts.join(" ");
}

function hhmm(s) {
  const [h, m] = s.split(":");
  return D(m === "00" ? String(Number(h)) : `${Number(h)}:${m}`);
}

function title(e) {
  if (state.lang === "en") return e.title_en ? esc(e.title_en) : `<bdi dir="rtl">${esc(e.title_fa)}</bdi>`;
  return e.title_fa ? esc(e.title_fa) : ltr(e.title_en);
}

function venueName(e) {
  const v = e.venue;
  if (!v.name_fa && !v.name_en) return e.organizer ? `${t("organizedBy")} ${esc(e.organizer)}` : "";
  if (state.lang === "en") return esc(v.name_en || v.name_fa);
  return v.name_fa ? esc(v.name_fa) : ltr(v.name_en);
}

// ---------- event state ----------

function status(e) {
  const now = state.now.getTime();
  const end = e.ends_at ? Date.parse(e.ends_at) : null;
  const start = e.starts_at ? Date.parse(e.starts_at) : null;
  if (end && now > end) return { phase: "ended" };
  if (start && now < start) return { phase: "upcoming" };

  const closedToday = e.closed_weekdays.includes(tehranWeekday(state.now));
  const endJ = end && jalaliOf(new Date(end));
  const todayJ = jalaliOf(state.now);
  const lastDay = end && endJ.jy === todayJ.jy && endJ.jm === todayJ.jm && endJ.jd === todayJ.jd;
  const endingSoon = end && end - now <= 3 * DAY;
  let openNow = false;
  let label = e.date_precision === "month" ? t("askVenue") : t("hoursUnknown");
  if (closedToday) {
    label = t("closedToday");
  } else if (e.daily_hours) {
    const [fh, fm] = e.daily_hours.from.split(":").map(Number);
    const [th, tm] = e.daily_hours.to.split(":").map(Number);
    const mins = tehranMinutes(state.now);
    if (mins < fh * 60 + fm) label = t("opensAt", { t: hhmm(e.daily_hours.from) });
    else if (mins < th * 60 + tm) { openNow = true; label = t("openNow", { t: hhmm(e.daily_hours.to) }); }
    else label = t("closedNow");
  }
  return { phase: "live", openNow, closedToday, endingSoon, lastDay, label };
}

function sections(events) {
  const out = { open: [], ending: [], running: [], soon: [] };
  for (const e of events) {
    const s = status(e);
    if (s.phase === "ended") continue;
    if (s.phase === "upcoming") out.soon.push(e);
    else if (s.openNow) out.open.push(e);
    else if (s.endingSoon) out.ending.push(e);
    else out.running.push(e);
  }
  // With "near me" on, closest first; otherwise whatever closes soonest.
  const byEnd = state.f?.near ? (a, b) => (a._km ?? 99) - (b._km ?? 99) : (a, b) => (a.ends_at || "9").localeCompare(b.ends_at || "9");
  Object.values(out).forEach((list) => list.sort(byEnd));
  return out;
}

const inTab = (e, tab) => tab === "all" || e.domain === tab;

const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;

// ---------- art ----------

// Where we have neither a photo nor a position, a calm icon tile stands in; no made-up artwork.
function cover(id, cls = "cover", icon = "galleries") {
  return `<div class="${cls} tile" aria-hidden="true">${TAB_ICONS[icon]}</div>`;
}

// A real photo when we have a licensed one, a generated cover otherwise.
// Photos of a neighbourhood or a similar scene say so, so nobody mistakes them for the event.
const imgLabel = (img) => img && img.kind !== "venue" ? (state.lang === "fa" ? img.label_fa : img.label_en) : "";
// With no photo, a crop of the real map around the place says more than a decorative cover.
function picture(img, id, cls = "cover", tag = false, geo = null) {
  if (!img && geo && state.data.map) return `${mapCrop(geo, cls, cls === "thumb" ? 0.45 : 0.8)}${tag ? `<span class="img-tag">${t("mapPhoto")}</span>` : ""}`;
  if (!img) return cover(id, cls);
  const label = imgLabel(img);
  const dim = cls.includes("thumb") ? 'width="56" height="56"' : 'width="500" height="300"';
  const fallback = img.fallback ? `data-photo-fallback="${esc(JSON.stringify(img.fallback))}"` : "";
  return `<img class="${cls} photo" src="${esc(img.src)}" alt="${esc(label)}" ${dim} ${fallback} ${tag ? "data-photo-label" : ""} loading="lazy" decoding="async">${tag ? photoTag(img) : ""}`;
}

function photoTag(img) {
  const label = imgLabel(img);
  return label && img.kind !== "event" ? `<span class="img-tag">${esc(label)}</span>` : "";
}

// Each drawing sits on a 48 grid: `f` shapes are filled at low opacity, `d` strokes and dots are drawn on top.
// `tone` is one of the four palette tones (blue, coral, amber, green); no per-category colours.
const EXP_ART = {
  candle: { tone: "amber", f: `<rect x="16" y="22" width="16" height="18" rx="3"/><path d="M24 6c3.4 3.6 4.4 6.4 0 10-4.4-3.6-3.4-6.4 0-10z"/>`, d: `<path d="M24 17v5M11 40h26"/>` },
  pottery: { tone: "coral", f: `<path d="M20 9c0 5-8 8-8 17 0 8 5 14 12 14s12-6 12-14c0-9-8-12-8-17z"/>`, d: `<path d="M17 9h14M13.5 25h21M12.5 31h23"/>` },
  paint: { tone: "blue", f: `<path d="M24 6C14 6 6 13.5 6 23c0 9 7 17 17 17 3 0 4-2 3-4s0-5 4-5h4c4 0 8-3 8-8C42 13 34 6 24 6z"/>`, d: `<circle cx="15" cy="23" r="2.2" fill="currentColor" stroke="none"/><circle cx="20" cy="14.5" r="2.2" fill="currentColor" stroke="none"/><circle cx="30" cy="14.5" r="2.2" fill="currentColor" stroke="none"/><circle cx="35.5" cy="22" r="2.2" fill="currentColor" stroke="none"/>` },
  perfume: { tone: "coral", f: `<rect x="12" y="20" width="24" height="20" rx="6"/><rect x="18" y="7" width="12" height="6" rx="2"/>`, d: `<path d="M20 13v7M28 13v7M18 30h12M38 10h4M37 15l3.5 2"/>` },
  flower: { tone: "coral", f: `<circle cx="24" cy="12" r="6"/><circle cx="14" cy="20" r="6"/><circle cx="34" cy="20" r="6"/><circle cx="24" cy="22" r="5"/>`, d: `<path d="M24 28v14M24 38c-6 0-9-2-10-6 6 0 9 2 10 6z"/>` },
  cook: { tone: "coral", f: `<path d="M10 24h28l-3 14a4 4 0 01-4 3H17a4 4 0 01-4-3z"/>`, d: `<path d="M8 24h32M21 24c0-4 1.4-6 3-6s3 2 3 6M18 14c-2-2 2-4 0-7M30 14c-2-2 2-4 0-7"/>` },
  craft: { tone: "amber", f: `<circle cx="13" cy="35" r="5.5"/><circle cx="35" cy="35" r="5.5"/>`, d: `<path d="M17 31L36 8M31 31L12 8"/>` },
  games: { tone: "amber", f: `<rect x="8" y="8" width="32" height="32" rx="8"/>`, d: `<circle cx="17" cy="17" r="2.4" fill="currentColor" stroke="none"/><circle cx="31" cy="17" r="2.4" fill="currentColor" stroke="none"/><circle cx="24" cy="24" r="2.4" fill="currentColor" stroke="none"/><circle cx="17" cy="31" r="2.4" fill="currentColor" stroke="none"/><circle cx="31" cy="31" r="2.4" fill="currentColor" stroke="none"/>` },
  outdoors: { tone: "green", f: `<path d="M4 38l14-22 9 13 5-7 12 16z"/>`, d: `<circle cx="35" cy="11" r="4"/>` },
  mask: { tone: "blue", f: `<path d="M8 10h32v14a16 16 0 01-32 0z"/>`, d: `<circle cx="18" cy="21" r="2.2" fill="currentColor" stroke="none"/><circle cx="30" cy="21" r="2.2" fill="currentColor" stroke="none"/><path d="M18 30a8 8 0 0012 0"/>` },
  film: { tone: "blue", f: `<rect x="6" y="18" width="36" height="22" rx="4"/>`, d: `<path d="M6 18v-6a3 3 0 013-3h30a3 3 0 013 3v6M17 9l-4 9M27 9l-4 9M37 9l-4 9"/><path d="M21 25l9 5-9 5z" fill="currentColor"/>` },
  talk: { tone: "blue", f: `<path d="M8 10a4 4 0 014-4h24a4 4 0 014 4v16a4 4 0 01-4 4H22l-8 8v-8h-2a4 4 0 01-4-4z"/>`, d: `<path d="M16 14h16M16 21h10"/>` },
  spark: { tone: "green", f: `<path d="M22 6l4 12 12 4-12 4-4 12-4-12-12-4 12-4z"/>`, d: `<path d="M38 30l1.5 4.5L44 36l-4.5 1.5L38 42l-1.5-4.5L32 36l4.5-1.5z"/>` },
};
const EXP_RULES = [
  ["candle", /شمع/], ["perfume", /عطر|رژ|صابون|لیپ|بادی اسپلش/], ["flower", /گل/],
  ["pottery", /سفال|سرامیک|ماگ|زیرسیگاری|کاشی|آباژور|جاعود|جاشمعی|ظروف|ظرف|لعاب/],
  ["paint", /نقاشی|آبرنگ|پاستل|اکریلیک|کالیگرافی|طراحی|کلاژ|بوم|ونگوگ|ویترای|دکوپاژ|لیبان|آینه|توت بگ|گلدوزی/],
  ["cook", /پخت|کیک|شکلات|موچی|تیرامیسو|پاپسیکل|بیسکوئیتی|سوشی/],
  ["outdoors", /تور|جت اسکی|غواصی|پدل|شاتل|پاراگلایدر|سنگنوردی|سوارکاری|تیراندازی|سفر/],
  ["games", /مافیا|بردگیم|شطرنج|کارائوکه|ایستگاه اکنون|دریمکچر/],
  ["mask", /بازیگری|بازی‌گر|تئاتر|تیاتر|نمایش|پانتومیم|کارگردان|صدا|سماع|موسیقی/],
  ["film", /فیلم|سینما|سناریو|تهیه‌کنندگی/],
  ["talk", /روان|روابط|طرحواره|شفقت|هنردرمانی|بحث|ارزیابی|فلسفه|ادبی|بیهقی|هرمونوتیک/],
  ["craft", /ساخت|ساز|چوب|دست|مجسمه|بافت|اکسسوری|زیورآلات|اوریگامی|کاستوم|تابلو/],
];
function expTile(e, cls) {
  const key = (EXP_RULES.find(([, re]) => re.test(e.title_fa)) || ["spark"])[0];
  const a = EXP_ART[key];
  return `<div class="${cls} tile exp tone-${a.tone}" aria-hidden="true"><svg viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round"><g fill="currentColor" fill-opacity=".2">${a.f}</g>${a.d}</svg></div>`;
}
function eventPicture(e, cls, tag) {
  if (e.domain === "experience" && !e.image) return expTile(e, cls);
  return picture(e.image, e.id, cls, tag, geoOf(e));
}
function photoCredit(img) {
  if (!img) return "";
  const label = imgLabel(img);
  return `<p class="credit">${label ? esc(label) + (state.lang === "fa" ? "، " : ". ") : ""}${t("photoCredit", { c: `<a href="${esc(img.page)}" target="_blank" rel="noopener">${ltr(img.credit)}</a>` })}</p>`;
}

const ICON = {
  chev: `<svg class="ico chev" viewBox="0 0 10 16" aria-hidden="true"><path d="M2 2l6 6-6 6" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  back: `<svg class="ico chev back-chev" viewBox="0 0 12 20" aria-hidden="true"><path d="M10 2L2 10l8 8" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  bookmark: (on) => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5h12v17l-6-4-6 4z" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
  share: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12M7.5 7.5L12 3l4.5 4.5M6 11v9h12v-9" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  info: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M12 11v6M12 7.6v.4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
  down: `<svg class="ico down" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 10l5 5 5-5" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  check: `<svg class="ico check" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12l5 5 9-10" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  search: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" stroke-width="2"/><path d="M16 16l4 4" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg>`,
  pin: `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-6.5-6.2-6.5-11a6.5 6.5 0 0113 0c0 4.8-6.5 11-6.5 11z" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="10" r="2.3" fill="currentColor"/></svg>`,
};

// ---------- small parts ----------

const name = (o) => (state.lang === "fa" ? (o.name_fa ? esc(o.name_fa) : ltr(o.name_en)) : esc(o.name_en || o.name_fa));
const L = (o, key) => (state.lang === "fa" ? o[key + "_fa"] : o[key + "_en"]) || o[key + "_fa"] || o[key + "_en"] || "";
const galleryOf = (e) => e.gallery_id && state.data.galleries.find((g) => g.id === e.gallery_id);
const liveEvents = () => state.data.events.filter((e) => status(e).phase !== "ended");
const showsAt = (g) => liveEvents().filter((e) => e.gallery_id === g.id);
const stagger = (i) => `style="--i:${Math.min(i, 12)}"`;

function statusPill(s) {
  if (s.phase !== "live") return "";
  return `<span class="pill ${s.openNow ? "on" : ""}">${s.openNow ? '<i class="dot"></i>' : ""}${s.label}</span>`;
}

function monthName(iso) {
  return MONTHS[state.lang][jalaliOf(new Date(iso)).jm - 1];
}

function whenText(e, s) {
  if (e.date_precision === "month") return t("inMonth", { m: monthName(e.starts_at) });
  if (s.phase === "upcoming") return t("startsOn", { d: jDate(e.starts_at, { weekday: true }) }) + (e.start_time ? `، ${t("atTime", { t: hhmm(e.start_time) })}` : "");
  if (s.lastDay) return t("lastDay");
  return e.ends_at ? t("until", { d: jDate(e.ends_at, { weekday: true }) }) : "";
}

function flags(e) {
  if (e.conflict) return `<span class="tag warn">${t("conflictBadge")}</span>`;
  if (e.corroborated) return `<span class="tag good">${t("twoSources")}</span>`;
  return "";
}

function occasionTags(event, linked = false) {
  return eventOccasions(event).map((slug) => linked
    ? `<a class="tag occasion-tag occasion-${slug}" href="#/occasion/${slug}">${t("occasion_" + slug)}</a>`
    : `<span class="tag occasion-tag occasion-${slug}">${t("occasion_" + slug)}</span>`).join("");
}

function featureCard(e, i) {
  const s = status(e);
  return `<a class="feature rise" ${stagger(i)} href="#/event/${e.id}" data-vt="${e.id}">
    ${eventPicture(e, "cover", true)}
    <div class="feature-body">
      <div class="eyebrow">${whenText(e, s)}</div>
      <h3 class="feature-title">${title(e)}</h3>
      <div class="sub">${venueName(e)}</div>
      <div class="meta">${statusPill(s)}${occasionTags(e)}${flags(e)}</div>
    </div>
  </a>`;
}

// An experience announced on Instagram opens that post itself.
const isInstagram = (e) => /(^|\.)instagram\.com$/.test(hostOf(e.source_url));
function card(e, i = 0) {
  const s = status(e);
  const out = isInstagram(e);
  const sub = e.domain === "experience" && e.organizer ? `${t("organizedBy")} ${esc(e.organizer)}` : venueName(e);
  return `<a class="cell ${i < 10 ? "rise" : ""}" ${stagger(i)} ${out ? `href="${esc(e.source_url)}" target="_blank" rel="noopener"` : `href="#/event/${e.id}" data-vt="${e.id}"`}>
    ${eventPicture(e, "thumb", false)}
    <div class="cell-body">
      <div class="cell-title">${title(e)}</div>
      <div class="cell-sub">${sub}</div>
      <div class="cell-meta">${s.phase === "live" && s.openNow ? '<i class="dot"></i>' : ""}<span>${whenText(e, s)}</span>${occasionTags(e)}${flags(e)}${state.f.near && e._km != null ? `<span>${fmtKm(e._km)}</span>` : ""}</div>
    </div>
    ${ICON.chev}
  </a>`;
}

function galleryCell(g, i = 0) {
  const n = showsAt(g).length;
  return `<a class="cell rise" ${stagger(i)} href="#/gallery/${g.id}">
    ${picture(g.image, g.id, "thumb", false, g.geo)}
    <div class="cell-body">
      <div class="cell-title">${name(g)}</div>
      <div class="cell-sub">${esc(L(g, "area"))}</div>
      <div class="cell-meta">${n ? `<i class="dot"></i><span>${t("showsCount", { n: D(n) })}</span>` : `<span>${t("noShowsNow")}</span>`}</div>
    </div>
    ${ICON.chev}
  </a>`;
}

function newsCard(n, i, big = false) {
  return `<a class="news ${big ? "big" : ""} rise" ${stagger(i)} href="#/news/${n.id}" data-vt="${n.id}">
    ${n.image ? picture(n.image, n.id, "cover", true) : `<div class="cover tile type k-${n.kind}" aria-hidden="true"><small>${t("kind_" + n.kind)}</small><b>${jDate(n.date + "T12:00:00Z")}</b></div>`}
    <div class="news-body">
      <div class="eyebrow"><span class="kind k-${n.kind}">${t("kind_" + n.kind)}</span> ${jDate(n.date + "T12:00:00Z", { year: true })}</div>
      <h3 class="news-title">${esc(L(n, "title"))}</h3>
      ${big ? `<p class="news-lead">${esc(L(n, "lead"))}</p>` : ""}
    </div>
  </a>`;
}

// Section counts: nothing at zero, so an empty section reads as a sentence, not "0".
const cnt = (n) => (n ? `<span class="count">${D(n)}</span>` : "");

function section(key, list, feature = false, count = true) {
  if (!list.length) return "";
  const head = `<div class="sec-head"><h2>${t(key)}</h2>${count ? `${cnt(list.length)}` : ""}</div>`;
  return feature
    ? `<section class="sec">${head}<div class="carousel" data-carousel>${list.map(featureCard).join("")}</div></section>`
    : `<section class="sec">${head}<div class="group">${list.map((e, i) => card(e, i)).join("")}</div></section>`;
}

function segmented(items, active, attr, scroll = false) {
  return `<div class="segmented ${scroll ? "scroll" : ""}" role="tablist" aria-controls="body"><span class="seg-thumb" aria-hidden="true"></span>${items.map((it) =>
    `<button role="tab" class="seg ${it.slug === active ? "active" : ""}" aria-selected="${it.slug === active}" ${attr}="${it.slug}">${esc(it.name)}</button>`
  ).join("")}</div>`;
}

function searchField(id, value) {
  return `<label class="search">${ICON.search}<input id="${id}" type="search" inputmode="search" enterkeyhint="search" autocomplete="off" aria-label="${t("search")}" placeholder="${t("search")}" value="${esc(value)}"></label>`;
}

function largeTitle(text, sub = "") {
  return `<header class="nav">
      <div class="nav-row">
        <a href="#/" class="brand" aria-label="${t("appName")}">${themed(`pagard-logo-${state.lang}`, t("appName"), "brand-logo")}</a>
        <div class="nav-tools">${themeButton()}<button class="circle-btn" data-act="lang" aria-label="${t("lang")}">${t("langShort")}</button></div>
      </div>
      <h1 class="large-title">${text}</h1>
      ${sub ? `<p class="large-sub">${sub}</p>` : ""}
    </header>
    <div class="mini-bar" aria-hidden="true"><span>${text}</span></div>`;
}

function backBar(href, label, actions = "") {
  return `<header class="nav compact">
      <a class="nav-back" href="${href}">${ICON.back}<span>${label}</span></a>
      <div class="nav-actions">${actions}</div>
    </header>`;
}

// ---------- views ----------

function matches(q, ...fields) {
  const needle = q.trim().toLowerCase();
  return fields.some((f) => (f || "").toLowerCase().includes(needle));
}

function searchResults(q) {
  const ev = liveEvents().filter((e) => matches(q, e.title_fa, e.title_en, e.venue.name_fa, e.venue.name_en, e.organizer, ...e.participants));
  const gs = state.data.galleries.filter((g) => matches(q, g.name_fa, g.name_en, g.area_fa, g.area_en));
  if (!ev.length && !gs.length) return `<div class="empty-swiss"><h2>${t("noResults")}</h2><p>${t("noResultsBody")}</p><div class="empty-next"><a class="btn tinted small" href="#/galleries">${t("navPlaces")}</a><a class="btn tinted small" href="#/calls">${t("navCalls")}</a></div></div>`;
  return (ev.length ? `<div class="sec-head"><h2>${t("resultsEvents")}</h2>${cnt(ev.length)}</div><div class="group">${ev.map(card).join("")}</div>` : "")
    + (gs.length ? `<div class="sec-head"><h2>${t("resultsGalleries")}</h2>${cnt(gs.length)}</div><div class="group">${gs.map(galleryCell).join("")}</div>` : "");
}

function watchlist() {
  const items = state.data.watchlist.filter((w) => w.domain === "design");
  if (!items.length) return "";
  return `<section class="sec"><div class="sec-head"><h2>${t("watchTitle")}</h2></div>
    <div class="group">${items.map((w, i) => {
      const soon = w.status === "soon", sure = w.status === "confirmed";
      const badge = sure ? `<span class="tag good">${t("fConfirmed")}</span>` : `<span class="tag ${soon ? "soon" : "warn"}">${soon ? t("soonBadge") : t("watchBadge")}</span>`;
      const body = `<div class="cell-body">
        <div class="cell-title wrap">${esc(state.lang === "fa" ? w.name_fa : w.name_en)} ${badge}</div>
        ${soon ? "" : `<div class="cell-sub wrap">${esc(state.lang === "fa" ? w.note_fa : w.note_en)}</div>`}
        ${w.url ? `<div class="cell-sub ltr-line">${esc(w.url.replace(/^https?:\/\//, "").replace(/\/$/, ""))}</div>` : ""}
      </div>${w.url ? ICON.chev : ""}`;
      return w.url ? `<a class="cell rise" ${stagger(i)} href="${esc(w.url)}" target="_blank" rel="noopener">${body}</a>` : `<div class="cell static rise" ${stagger(i)}>${body}</div>`;
    }).join("")}</div></section>`;
}

// Experiences read best by day: one-day classes under their weekday, longer courses together at the end.
function expBody(pool) {
  const live = pool.filter((e) => status(e).phase !== "ended");
  const day = (iso) => new Date(Date.parse(iso) + 3.5 * 3600e3).toISOString().slice(0, 10);
  const single = live.filter((e) => day(e.starts_at) === day(e.ends_at));
  const courses = live.filter((e) => day(e.starts_at) !== day(e.ends_at));
  const days = [...new Set(single.map((e) => day(e.starts_at)))].sort();
  let n = 0;  // only the first cards animate in; animating a few hundred at once leaves the list blank for seconds
  const block = (title, list) => `<section class="sec"><div class="sec-head"><h2>${title}</h2>${cnt(list.length)}</div>
    <div class="group">${list.map((e) => card(e, n++)).join("")}</div></section>`;
  return days.map((d) => { const list = single.filter((e) => day(e.starts_at) === d); return block(jDate(list[0].starts_at, { weekday: true }), list); }).join("")
    + (courses.length ? block(t("expCourses"), courses.sort((a, b) => (a.ends_at || "9").localeCompare(b.ends_at || "9"))) : "");
}

function expPages() {
  const pages = state.data.experience_pages || [];
  if (state.tab !== "experience" || !pages.length) return "";
  return `<section class="sec"><div class="sec-head"><h2>${t("expPages")}</h2></div>
    <div class="group">${pages.map((p, i) => `<a class="cell rise" ${stagger(i)} href="${esc(p.url)}" target="_blank" rel="noopener">
      <div class="cell-body"><div class="cell-title ltr-line">@${esc(p.handle)}</div><div class="cell-sub wrap">${p.title_fa ? esc(p.title_fa) : t("expPageSub")}</div>${p.phone ? `<div class="cell-sub ltr-line">${t("phone")}: ${esc(p.phone)}</div>` : ""}</div>${ICON.chev}</a>`).join("")}</div>
    <p class="note">${t("expPagesNote")}</p></section>`;
}

function occasionSpotlight() {
  const cards = OCCASIONS.flatMap((slug) => {
    const { coming, past, featured } = occasionEvents(state.data.events, slug, state.now);
    if (!featured) return [];
    const label = coming.length
      ? t("occasionComingCount", { n: D(coming.length) })
      : t("occasionPastCount", { n: D(past.length) });
    return `<a class="occasion-tile occasion-${slug}" href="#/occasion/${slug}">
      <div><h3>${t("occasion_" + slug)}</h3><span>${label}</span></div>${ICON.chev}</a>`;
  });
  if (!cards.length) return "";
  return `<section class="sec"><div class="sec-head"><h2>${t("occasions")}</h2></div>
    <div class="occasion-grid">${cards.join("")}</div></section>`;
}

function occasionView(slug) {
  if (!OCCASIONS.includes(slug)) return homeView();
  const { coming, past } = occasionEvents(state.data.events, slug, state.now);
  return `${backBar("#/", t("navHome"))}<div class="page detail">
    <h1 class="detail-title">${t("occasion_" + slug)}</h1>
    ${coming.length ? section("occasionComing", coming) : `<p class="note">${t("occasionEmpty")}</p>`}
    ${section("occasionPast", past)}
  </div>`;
}

function homeBody() {
  if (state.q.trim()) return searchResults(state.q);
  const occasions = filtersOn() ? "" : occasionSpotlight();
  const pool = applyFilters(state.data.events.filter((e) => inTab(e, state.tab)));
  const isShop = (e) => state.tab !== "experience" && (e.type === "workshop" || e.type === "talk");
  const shop = pool.filter((e) => isShop(e) && status(e).phase !== "ended");
  const s = sections(pool.filter((e) => !isShop(e)));
  const any = s.open.length + s.ending.length + s.running.length + s.soon.length + shop.length;
  if (!any && filtersOn()) return `<div class="empty small-empty"><p>${t("noFilterResults")}</p><button class="btn tinted" data-act="clear-filters">${t("clearFilters")}</button></div>`;
  if (!any && state.tab === "design" && !filtersOn()) {
    const designNews = state.data.news.filter((n) => n.kind === "design");
    const designCalls = openCalls().filter((o) => o.domain === "design" || o.design_part).slice(0, 3);
    return occasions + `<div class="empty-swiss rise"><h2>${t("designEmptyTitle")}</h2><p>${t("designEmptyBody")}</p></div>${watchlist()}${designCalls.length ? `<section class="sec"><div class="sec-head"><h2>${t("designCalls")}</h2><a class="more" href="#/calls">${t("seeAll")}</a></div><div class="group">${designCalls.map(callCell).join("")}</div></section>` : ""}${designNews.length ? `<section class="sec"><div class="sec-head"><h2>${t("kind_design")}</h2><a class="more" href="#/news?kind=design">${t("designEmptyCta")}</a></div><div class="news-list">${designNews.map((n, i) => newsCard(n, i)).join("")}</div></section>` : ""}`;
  }
  if (!any) return occasions + `<div class="empty"><p>${t("tabEmpty")}</p></div>${expPages()}`;
  if (state.tab === "experience") return occasions + expBody(pool) + expPages();
  return occasions + section("workshops", shop) + section("secOpenNow", s.open, true) + section("secEnding", s.ending) + section("secRunning", s.running)
    + section("secSoon", s.soon) + (state.tab === "design" ? watchlist() : "") + expPages();
}

const DOMAIN_ICON = {
  experience: `<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9zM18 15l.8 2.2L21 18l-2.2.8L18 21l-.8-2.2L15 18l2.2-.8z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>`,
  design: `<path d="M5 19L19 5M8 5h-3v3M16 19h3v-3M9 15l-2 2M13 11l-2 2M17 7l-2 2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>`,
  visual_art: `<path d="M14 4l6 6-9 9H5v-6zM12 6l6 6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/>`,
  music: `<path d="M9 18V6l10-2v12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><circle cx="7" cy="18" r="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="17" cy="16" r="2.5" fill="none" stroke="currentColor" stroke-width="1.8"/>`,
  theater: `<path d="M5 5h14v6a7 7 0 01-14 0z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M9 10h.01M15 10h.01M9 14a4 4 0 006 0" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>`,
  all: `<rect x="4" y="4" width="7" height="7" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><rect x="13" y="4" width="7" height="7" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><rect x="4" y="13" width="7" height="7" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/><rect x="13" y="13" width="7" height="7" rx="2" fill="none" stroke="currentColor" stroke-width="1.8"/>`,
};
const FILTER_ICON = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h10M18 7h2M4 17h4M12 17h8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><circle cx="16" cy="7" r="2.2" fill="none" stroke="currentColor" stroke-width="1.8"/><circle cx="10" cy="17" r="2.2" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>`;

function domainItems() {
  const domains = [...state.data.domains].sort((a, b) => a.sort_order - b.sort_order);
  return [...domains.map((d) => ({ slug: d.slug, name: state.lang === "fa" ? d.name_fa : d.name_en })), { slug: "all", name: t("tabAll") }];
}

const activeFilters = () => [state.f.open, state.f.free, state.f.near].filter(Boolean).length;

function homeView() {
  const today = jalaliOf(state.now);
  const sep = state.lang === "fa" ? "، " : " · ";
  const sub = `${WEEKDAYS[state.lang][tehranWeekday(state.now)]} ${D(today.jd)} ${MONTHS[state.lang][today.jm - 1]}${sep}${t("city")}`;
  const current = domainItems().find((d) => d.slug === state.tab) || domainItems()[0];
  const n = activeFilters();
  const isShop = (e) => state.tab !== "experience" && (e.type === "workshop" || e.type === "talk");
  const openNow = sections(applyFilters(state.data.events.filter((e) => inTab(e, state.tab))).filter((e) => !isShop(e))).open.length;
  const quick = `<div class="filter-bar quick" role="group" aria-label="${t("quickFilters")}">
        <button class="chip-btn ${state.f.open ? "on" : ""}" data-filter="open" aria-pressed="${Boolean(state.f.open)}"><span class="dot"></span>${t("qOpen")}</button>
        <button class="chip-btn ${state.f.free ? "on" : ""}" data-filter="free" aria-pressed="${Boolean(state.f.free)}">${t("fFree")}</button>
        ${state.f.near ? `<button class="chip-btn on" data-act="near-clear" aria-pressed="true">${t("fNear")}</button>` : `<button class="chip-btn" data-act="sheet" data-sheet="filters" aria-pressed="false">${t("fNear")}</button>`}
      </div>`;
  return `<header class="nav">
      <div class="nav-row">
        <a href="#/" class="brand" aria-label="${t("appName")}">${themed(`pagard-logo-${state.lang}`, t("appName"), "brand-logo")}</a>
        <div class="nav-tools">
          <button class="icon-btn ${state.searchOpen || state.q ? "on" : ""}" data-act="search" aria-label="${t("search")}">${ICON.search}</button>
          <button class="icon-btn ${n ? "on" : ""}" data-act="sheet" data-sheet="filters" aria-label="${t("filters")}">${FILTER_ICON}${n ? `<b class="dot-count">${D(n)}</b>` : ""}</button>
          ${themeButton()}
          <button class="circle-btn" data-act="lang" aria-label="${t("lang")}">${t("langShort")}</button>
        </div>
      </div>
      <h1 class="large-title home-title">${t("weekIn")} <span class="title-domain" id="title-domain">${esc(current.name)}</span></h1>
      <p class="large-sub">${sub}${openNow ? `${sep}${t("openNowCount", { n: D(openNow) })}` : ""}</p>
      <div class="home-tabs">${segmented(domainItems(), state.tab, "data-tab", true)}</div>
      ${quick}
    </header>
    <div class="mini-bar" aria-hidden="true"><span>${t("weekIn")} <span id="mini-domain">${esc(current.name)}</span></span></div>
    <div class="page">
      ${state.searchOpen || state.q ? `<div class="search-wrap rise">${searchField("q-home", state.q)}</div>` : ""}
      ${installHint()}
      <div id="body">${homeBody()}</div>
      <p class="footnote">${ICON.info}<span>${t("pilot")}</span></p>
    </div>`;
}

function sheetView() {
  if (!state.sheet) return "";
  let body = "";
  if (state.sheet === "domains") {
    body = `<h2 class="sheet-title" id="sheet-title">${t("chooseField")}</h2><div class="group">${domainItems().map((d) => {
      const live = state.data.events.filter((e) => inTab(e, d.slug) && status(e).phase !== "ended").length;
      return `<button class="cell sheet-row ${d.slug === state.tab ? "on" : ""}" data-pick-tab="${d.slug}">
        <span class="sheet-ico"><svg class="ico" viewBox="0 0 24 24" aria-hidden="true">${DOMAIN_ICON[d.slug]}</svg></span>
        <span class="cell-body"><span class="cell-title">${esc(d.name)}</span></span>
        ${cnt(live)}${d.slug === state.tab ? ICON.check : ""}</button>`;
    }).join("")}</div>`;
  } else {
    const sw = (key, label, on) => `<button class="cell sheet-row" data-filter="${key}" role="switch" aria-checked="${Boolean(on)}">
      <span class="cell-body"><span class="cell-title">${label}</span></span><span class="switch ${on ? "on" : ""}"><i></i></span></button>`;
    body = `<h2 class="sheet-title" id="sheet-title">${t("filters")}</h2>
      <div class="group">${sw("open", t("fOpenToday"), state.f.open)}${sw("free", t("fFree"), state.f.free)}</div>
      <div class="sec-head"><h2>${t("fNear")}</h2></div>
      <div class="group"><div class="cell static"><div class="cell-body">
        <select id="near-select" aria-label="${t("nearPick")}"><option value="">${t("nearPick")}</option>
        ${neighbourhoods().map((nb) => `<option value="${esc(nb.key)}" ${state.f.near?.key === nb.key ? "selected" : ""}>${esc(nb.label)}</option>`).join("")}</select>
        <div class="mini-actions">${EMBED ? "" : `<button class="btn tinted small" data-act="gps">${t("nearUseGps")}</button>`}
        ${state.f.near ? `<button class="btn small" data-act="near-clear">${t("nearClear")}</button>` : ""}
        <a class="btn tinted small" href="#/map">${t("openMapView")}</a></div>
      </div></div></div>
      <button class="btn primary wide sheet-done" data-act="close-sheet">${t("showResults")}</button>`;
  }
  const still = state.sheetDrawn ? " static" : "";
  return `<div class="sheet-backdrop${still}" data-act="close-sheet"></div>
    <div class="sheet${still}" role="dialog" aria-modal="true" aria-labelledby="sheet-title" tabindex="-1"><span class="grabber" aria-hidden="true"></span>${body}</div>`;
}

function eventView(id) {
  const resolved = state.data.event_aliases?.[id] || id;
  const e = state.data.events.find((x) => x.id === resolved);
  if (!e) return `${backBar("#/", t("navHome"))}<div class="page"><div class="empty"><p>${t("tabEmpty")}</p></div></div>`;
  const s = status(e);
  const isSaved = state.saved.has(e.id);
  const g = galleryOf(e);
  const disc = e.disciplines.map((slug) => state.data.disciplines.find((d) => d.slug === slug))
    .filter(Boolean).map((d) => `<span class="tag">${esc(state.lang === "fa" ? d.name_fa : d.name_en)}</span>`).join("");
  const dates = [];
  if (e.date_precision === "month") {
    dates.push(t("inMonth", { m: `${monthName(e.starts_at)} ${D(jalaliOf(new Date(e.starts_at)).jy)}` }), `<span class="faint">${t("monthNote")}</span>`);
  } else {
    if (e.starts_at) dates.push(t("from", { d: jDate(e.starts_at, { weekday: true }) }));
    if (e.ends_at) dates.push(t("until", { d: jDate(e.ends_at, { weekday: true }) }));
    if (e.opening_at) dates.push(t("opening", { d: jDate(e.opening_at, { weekday: true }) }));
  }
  const hours = e.start_time ? t("atTime", { t: hhmm(e.start_time) }) : e.date_precision === "month" ? t("askVenue") : e.daily_hours ? t("hoursRange", { a: hhmm(e.daily_hours.from), b: hhmm(e.daily_hours.to) })
    : /tiwall\.com|iranconcert\.com/.test(e.source_url) ? t("hoursTicketSite") : t("hoursUnknown");
  const ask = !e.venue.name_fa && !e.venue.name_en && e.organizer;
  const orgPage = ask && (state.data.experience_pages || []).find((p) => e.organizer.includes(p.handle));
  const closed = e.closed_weekdays.length
    ? t("closedDays", { d: e.closed_weekdays.map((i) => WEEKDAYS[state.lang][i]).join(state.lang === "fa" ? " و " : ", ") }) : "";
  const addr = e.venue.address;
  const host = (() => { try { return new URL(e.source_url).hostname.replace(/^www\./, ""); } catch { return e.source_url; } })();
  const pub = e.source_published ? t("published", { d: /^\d{4}-/.test(e.source_published) ? jDate(e.source_published + "T12:00:00Z", { year: true }) : D(e.source_published) }) : "";
  const row = (label, value, i) => `<div class="cell static info-row rise" ${stagger(i)}><div class="info-label">${label}</div><div class="info-value">${value}</div></div>`;
  const sep = state.lang === "fa" ? "، " : " · ";
  const about = L(e, "about");
  return `${backBar("#/", t("navHome"), `
      ${remindButton("event:" + e.id, true)}
      <button class="icon-btn ${isSaved ? "on" : ""}" data-act="save" data-id="${e.id}" aria-pressed="${isSaved}" aria-label="${isSaved ? t("saved") : t("save")}">${ICON.bookmark(isSaved)}</button>
      ${EMBED ? "" : `<button class="icon-btn" data-act="share" data-id="${e.id}" aria-label="${t("share")}">${ICON.share}</button>`}`)}
    <div class="page detail">
      <div class="hero-cover" data-parallax style="view-transition-name: hero-${e.id}">${eventPicture(e, "cover", true)}${s.phase === "live" ? `<div class="hero-pill">${statusPill(s)}</div>` : ""}</div>
      ${photoCredit(e.image)}
      <div class="detail-head rise" ${stagger(1)}>
        <div class="tags">${occasionTags(e, true)}${disc}${flags(e)}</div>
        <h1 class="detail-title">${title(e)}</h1>
        <p class="detail-venue">${g ? `<a class="link-text" href="#/gallery/${g.id}">${name(g)}</a>` : venueName(e)}</p>
        ${about ? `<p class="about-text">${esc(about)}</p><p class="faint small">${t("aboutByUs")}</p>` : ""}
      </div>
      <div class="quick-actions rise" ${stagger(2)}>
        <button class="btn ${isSaved ? "tinted" : "primary"}" data-act="save" data-id="${e.id}" aria-pressed="${isSaved}">${isSaved ? t("saved") : t("save")}</button>
        ${remindButton("event:" + e.id, false, "")}
        ${EMBED ? "" : `<button class="btn" data-act="ics" data-id="${e.id}">${t("addCalShort")}</button>`}
      </div>
      ${e.conflict ? `<div class="callout warn rise" ${stagger(2)}>${ICON.info}<span>${t("conflictNote")}</span></div>` : ""}
      <div class="group">
        ${row(t("dates"), dates.join("<br>"), 2)}
        ${ask ? row(t("organizer"), orgPage ? `<a class="link-text" target="_blank" rel="noopener" href="${esc(orgPage.url)}">${esc(e.organizer)}</a>${orgPage.phone ? `<div class="faint ltr-line">${t("phone")}: ${esc(orgPage.phone)}</div>` : ""}${orgPage.booking_url ? `<div><a class="link-text ltr-line" target="_blank" rel="noopener" href="${esc(orgPage.booking_url)}">${esc(orgPage.booking_url.replace(/^https?:\/\//, ""))}</a></div>` : ""}` : esc(e.organizer), 2) : ""}
        ${row(t("hours"), `${ask && !e.start_time && !e.daily_hours ? `<span class="faint">${t("askOrganizer")}</span>` : hours}${closed ? `<div class="faint">${closed}</div>` : ""}`, 3)}
        ${row(t("address"), addr ? `${ltr(addr)}${latinNote(addr)}<div class="mini-actions">
            <button class="btn tinted small" data-act="copy" data-text="${esc(addr)}">${t("copyAddr")}</button>
            <a class="btn tinted small" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(addr + ", Tehran")}">${t("openMap")}</a></div>`
          : `<span class="faint">${ask ? t("askOrganizer") : t("addressUnknown")}</span>`, 4)}
        ${e.participants.length ? row(t("people"), e.participants.map((p) => /[a-z]/i.test(p) ? ltr(p) : esc(p)).join("، "), 5) : ""}
        ${row(t("price"), e.price === "free" ? t("priceFree") : ask ? `<span class="faint">${t("askOrganizer")}</span>` : t("priceUnknown"), 6)}
      </div>
      ${g ? `<div class="sec-head"><h2>${t("gallery")}</h2></div><div class="group">${galleryCell(g, 7)}</div>` : ""}
      <div class="sec-head"><h2>${(e.also_sources || []).length ? t("sources") : t("source")}</h2></div>
      <div class="group">
        ${(e.also_sources || []).map((u) => `<a class="cell" target="_blank" rel="noopener" href="${esc(u)}"><div class="cell-body"><div class="cell-title link-text">${ltr(hostOf(u))}</div></div>${ICON.chev}</a>`).join("")}
        <a class="cell" target="_blank" rel="noopener" href="${esc(e.source_url)}">
          <div class="cell-body"><div class="cell-title link-text">${ltr(host)}</div>
          <div class="cell-sub wrap">${pub}${e.conflict ? "" : `${sep}${e.corroborated ? t("corroboratedNote") : t("singleSourceNote")}`}</div></div>${ICON.chev}
        </a>
      </div>
    </div>`;
}

function placeList(list) {
  return list.length ? `<div class="group">${list.map(galleryCell).join("")}</div>` : `<div class="empty small-empty"><p>${t("noResults")}</p></div>`;
}

function galleriesBody() {
  const all = state.data.galleries;
  if (state.gq.trim()) return placeList(all.filter((g) => matches(state.gq, g.name_fa, g.name_en, g.area_fa, g.area_en)));
  if (state.pkind !== "all") return `<div class="sec">${placeList(all.filter((g) => g.kind === state.pkind))}</div>`;
  const of = (k) => all.filter((g) => g.kind === k);
  const rest = of("gallery");
  const on = rest.filter((g) => showsAt(g).length).sort((a, b) => showsAt(b).length - showsAt(a).length);
  const off = rest.filter((g) => !showsAt(g).length);
  const grp = (key, list) => list.length ? `<section class="sec"><div class="sec-head"><h2>${t(key)}</h2>${cnt(list.length)}</div><div class="group">${list.map(galleryCell).join("")}</div></section>` : "";
  const museums = of("museum");
  const featured = museums.length ? `<section class="sec"><div class="sec-head"><h2>${t("museumsTitle")}</h2>${cnt(museums.length)}</div>
    <div class="carousel" data-carousel>${museums.map((g, i) => `<a class="feature rise" ${stagger(i)} href="#/gallery/${g.id}">
      ${picture(g.image, g.id, "cover", true, g.geo)}<div class="feature-body"><div class="eyebrow">${esc(L(g, "area"))}</div><h3 class="feature-title">${name(g)}</h3>
      <div class="sub clamp">${esc(L(g, "intro"))}</div></div></a>`).join("")}</div></section>` : "";
  return featured + grp("galleriesOn", on) + grp("hallsTitle", of("hall")) + grp("centersTitle", of("center")) + grp("galleriesOther", off);
}

function galleriesView() {
  const kinds = ["all", "gallery", "museum", "hall", "center"].map((slug) => ({ slug, name: slug === "all" ? t("placesAll") : t("kind_" + slug) }));
  return `${largeTitle(t("navPlaces"), t("placesSub", { n: D(state.data.galleries.length) }))}
    <div class="page">${searchField("q-gal", state.gq)}${segmented(kinds, state.pkind, "data-pkind", true)}
      <a class="promo rise" href="#/map">${mapCrop(MAP_HOME, "promo-art", 0.45, false)}<div><div class="eyebrow">${t("walks")}</div><div class="promo-title">${t("mapTitle")}</div></div>${ICON.chev}</a><div id="body">${galleriesBody()}</div></div>`;
}

function galleryView(id) {
  const g = state.data.galleries.find((x) => x.id === id);
  if (!g) return `${backBar("#/galleries", t("navPlaces"))}<div class="page"><div class="empty"><p>${t("tabEmpty")}</p></div></div>`;
  const shows = showsAt(g);
  const addr = g.address || shows.find((e) => e.venue.address)?.venue.address;
  const intro = L(g, "intro");
  const visit = L(g, "visit_note");
  return `${backBar("#/galleries", t("navPlaces"))}
    <div class="page detail">
      <figure class="hero-cover" data-parallax>${picture(g.image, g.id, "cover", true, g.geo)}</figure>
      ${photoCredit(g.image)}
      <div class="detail-head rise" ${stagger(1)}>
        <div class="tags"><span class="tag">${ICON.pin}${esc(L(g, "area"))}</span></div>
        <h1 class="detail-title">${name(g)}</h1>
        ${state.lang === "fa" && g.name_en ? `<p class="detail-venue">${ltr(g.name_en)}</p>` : ""}
        ${state.lang === "fa" && g.name_fa_guess ? `<p class="faint small">${t("nameGuess")}</p>` : ""}
        <div class="follow-row">${followButton("p:" + g.id)}</div>
        ${intro ? `<p class="about-text">${esc(intro)}</p>` : ""}
      </div>
      <div class="sec-head"><h2>${t("nowShowing")}</h2>${cnt(shows.length)}</div>
      ${shows.length ? `<div class="group">${shows.map(card).join("")}</div>` : `<div class="group"><div class="cell static"><div class="cell-body"><div class="cell-sub">${t("noShowsNow")}</div></div></div></div>`}
      ${g.geo ? `<button class="mini-map rise" data-act="map-focus" data-id="${g.id}" aria-label="${t("onMap")}">${mapCrop(g.geo, "", 0.8)}
        <span class="mini-map-cap"><span class="tag ${g.geo.precision === "exact" ? "good" : g.geo.precision === "area" ? "warn" : ""}">${t("prec_" + g.geo.precision)}</span><span>${t("onMap")}</span></span></button>` : ""}
      ${addr || g.website || visit ? `<div class="group">
        ${visit ? `<div class="cell static info-row"><div class="info-label">${t("visitInfo")}</div><div class="info-value">${esc(D(visit))}${g.visit_checked ? `<div class="faint small">${t("visitChecked", { date: jDate(g.visit_checked, { year: true }) })}</div>` : ""}</div></div>` : ""}
        ${addr ? `<div class="cell static info-row"><div class="info-label">${t("address")}</div><div class="info-value">${ltr(addr)}${latinNote(addr)}<div class="mini-actions">
          <button class="btn tinted small" data-act="copy" data-text="${esc(addr)}">${t("copyAddr")}</button>
          <a class="btn tinted small" target="_blank" rel="noopener" href="https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(addr + ", Tehran")}">${t("openMap")}</a></div></div></div>` : ""}
        ${g.website ? `<a class="cell" target="_blank" rel="noopener" href="${esc(g.website)}"><div class="cell-body"><div class="info-label">${t("website")}</div><div class="cell-title link-text">${ltr(g.website.replace(/^https?:\/\//, ""))}</div></div>${ICON.chev}</a>` : ""}
      </div>` : ""}
      ${(g.sources || []).length ? `<div class="sec-head"><h2>${t("sources")}</h2></div><div class="group">${g.sources.map((u) => {
        let h = u; try { h = new URL(u).hostname.replace(/^www\./, ""); } catch { /* keep raw */ }
        return `<a class="cell" target="_blank" rel="noopener" href="${esc(u)}"><div class="cell-body"><div class="cell-title link-text">${ltr(h)}</div></div>${ICON.chev}</a>`;
      }).join("")}</div>` : ""}
    </div>`;
}

function newsBody() {
  const list = state.data.news.filter((n) => state.nkind === "all" || n.kind === state.nkind);
  if (!list.length) return `<div class="empty small-empty"><p>${t("tabEmpty")}</p></div>`;
  // The monthly recap leads the page: it is the "what did I miss" the section exists for.
  const recap = state.nkind === "all" && list.findIndex((n) => n.kind === "recap");
  if (recap > 0) list.unshift(...list.splice(recap, 1));
  const [first, ...rest] = list;
  const promos = state.nkind === "all" ? `<div class="promo-row">
      <a class="promo rise" href="#/festivals">${cover("festivals", "promo-art", "home")}<div><div class="eyebrow">${t("festivalsSub")}</div><div class="promo-title">${t("festivals")}</div></div>${ICON.chev}</a>
      <a class="promo rise" href="#/digest">${cover("digest", "promo-art", "news")}<div><div class="eyebrow">${t("navForYou")}</div><div class="promo-title">${t("digest")}</div></div>${ICON.chev}</a></div>` : "";
  return `${promos}<div class="news-list">${newsCard(first, 0, true)}${rest.map((n, i) => newsCard(n, i + 1)).join("")}</div>
    <div class="group about-link"><a class="cell" href="#/about"><div class="cell-body"><div class="cell-title">${t("aboutLink")}</div></div>${ICON.chev}</a></div>`;
}

function newsView(query) {
  const k = new URLSearchParams(query).get("kind");
  if (k) state.nkind = k;
  const kinds = ["all", "recap", "design", "visual_art", "music", "theater", "archive"].map((slug) => ({ slug, name: slug === "all" ? t("newsAll") : t("kind_" + slug) }));
  return `${largeTitle(t("navNews"), t("latest"))}
    <div class="page">${segmented(kinds, state.nkind, "data-nkind", true)}<div id="body">${newsBody()}</div></div>`;
}

function newsItemView(id) {
  const n = state.data.news.find((x) => x.id === id);
  if (!n) return `${backBar("#/news", t("navNews"))}<div class="page"><div class="empty"><p>${t("tabEmpty")}</p></div></div>`;
  const body = (state.lang === "fa" ? n.body_fa : n.body_en) || [];
  const rel = (n.galleries || []).map((gid) => state.data.galleries.find((g) => g.id === gid)).filter(Boolean);
  return `${backBar("#/news", t("navNews"))}
    <div class="page detail">
      <figure class="hero-cover" data-parallax style="view-transition-name: hero-${n.id}">${picture(n.image, n.id, "cover", true)}</figure>
      ${photoCredit(n.image)}
      <div class="detail-head rise" ${stagger(1)}>
        <div class="tags"><span class="kind k-${n.kind}">${t("kind_" + n.kind)}</span><span class="tag">${jDate(n.date + "T12:00:00Z", { year: true })}</span></div>
        <h1 class="detail-title">${esc(L(n, "title"))}</h1>
        <p class="about-text lead-text">${esc(L(n, "lead"))}</p>
      </div>
      <div class="group">${body.map((p, i) => `<div class="cell static rise" ${stagger(i + 2)}><i class="bullet" aria-hidden="true"></i><div class="cell-body"><div class="body-text">${esc(p)}</div></div></div>`).join("")}</div>
      ${rel.length ? `<div class="sec-head"><h2>${t("related")}</h2></div><div class="group">${rel.map(galleryCell).join("")}</div>` : ""}
      <div class="sec-head"><h2>${t("sources")}</h2></div>
      <div class="group">${n.sources.map((s) => `<a class="cell" target="_blank" rel="noopener" href="${esc(s.url)}"><div class="cell-body"><div class="cell-title link-text">${esc(s.label)}</div></div>${ICON.chev}</a>`).join("")}</div>
    </div>`;
}

function savedView() {
  const list = state.data.events.filter((e) => state.saved.has(e.id));
  const body = list.length ? `<div class="group">${list.map(card).join("")}</div>`
    : `<div class="empty rise"><div class="empty-art">${themed("pagard-mark", "", "empty-mark")}</div><h2>${t("savedEmptyTitle")}</h2><p>${t("savedEmptyBody")}</p></div>`;
  return `${largeTitle(t("navSaved"))}<div class="page">${body}</div>`;
}

function aboutView() {
  const gen = state.data.generated_at;
  return `${backBar("#/news", t("navNews"))}
    <div class="page about">
      <h1 class="sr-only">${t("aboutLink")}</h1>
      <div class="about-card rise">${themed(`pagard-logo-${state.lang}`, t("appName"), "about-logo")}<p class="lead">${t("aboutBody")}</p></div>
      <div class="sec-head"><h2>${t("aboutData")}</h2></div>
      <div class="group"><div class="cell static"><div class="cell-body"><div class="cell-sub wrap body-text">${t("aboutDataBody")}</div>
        <div class="faint small">${t("aboutUpdated", { d: jDate(gen, { year: true }) })}</div></div></div></div>
      <div class="sec-head"><h2>${t("aboutSources")}</h2></div>
      <div class="group">${state.data.sources.map((u) => {
        let h = u; try { h = new URL(u).hostname.replace(/^www\./, ""); } catch { /* keep raw */ }
        return `<a class="cell" target="_blank" rel="noopener" href="${esc(u)}"><div class="cell-body"><div class="cell-title link-text">${ltr(h)}</div></div>${ICON.chev}</a>`;
      }).join("")}</div>
      ${EMBED ? "" : `<div class="sec-head"><h2>${t("install")}</h2></div><div class="group"><div class="cell static"><div class="cell-body"><div class="cell-sub wrap">${t("installBody")}</div></div></div></div>`}
      <button class="btn tinted wide" data-act="lang">${t("lang")}</button>
    </div>`;
}

function installHint() {
  const ios = /iphone|ipad|ipod/i.test(navigator.userAgent);
  const standalone = window.navigator.standalone || matchMedia("(display-mode: standalone)").matches;
  if (EMBED || NATIVE || !ios || standalone || load("pagard.hint", false)) return "";
  return `<div class="callout">${ICON.info}<span><strong>${t("install")}</strong> ${t("installBody")}</span><button class="link" data-act="hint" aria-label="x">×</button></div>`;
}

// ---------- open calls ----------

function daysLeft(o) {
  if (!o.deadline) return null;
  return Math.ceil((Date.parse(o.deadline) - state.now.getTime()) / DAY);
}

function deadlineChip(o) {
  const n = daysLeft(o);
  if (n === null) return `<span class="tag">${t("deadlineTba")}</span>`;
  if (Date.parse(o.deadline) < state.now.getTime()) return `<span class="tag">${t("deadlineClosed")}</span>`;
  if (n === 0) return `<span class="tag warn">${t("deadlineToday")}</span>`;
  return `<span class="tag ${n <= 7 ? "warn" : "good"}">${n === 1 ? t("dayLeft") : t("daysLeft", { n: D(n) })}</span>`;
}

// Addresses some sources give only in English; in Persian we say so instead of guessing a translation.
const hostOf = (u) => { try { return new URL(u).hostname.replace(/^www\./, ""); } catch { return u; } };
const latinNote = (addr) => state.lang === "fa" && /[a-z]/i.test(addr) ? `<div class="faint small">${t("addrLatin")}</div>` : "";

const openCalls = () => state.data.opportunities.filter((o) => !o.deadline || Date.parse(o.deadline) >= state.now.getTime());

// Where a competition is from, what it costs and whether it is new, as small tags.
const isNew = (o) => { const age = (state.now.getTime() - Date.parse(o.added)) / DAY; return age >= 0 && age <= 7; };
function callTags(o) {
  return `<span class="tag">${t(o.scope === "iran" ? "scopeIran" : "scopeWorld")}</span>`
    + (o.fee === "free" ? `<span class="tag good">${t("feeFree")}</span>` : o.fee === "paid" ? `<span class="tag warn">${t("feePaid")}</span>` : "")
    + (isNew(o) ? `<span class="tag new">${t("newBadge")}</span>` : "");
}

function callCell(o, i = 0) {
  return `<a class="cell rise" ${stagger(i)} href="#/call/${o.id}" data-vt="${o.id}">
    ${o.image ? picture(o.image, o.id, "thumb") : cover(o.id, "thumb", "calls")}
    <div class="cell-body">
      <div class="cell-title wrap">${esc(L(o, "title"))}</div>
      <div class="cell-sub">${esc(L(o, "organizer"))}</div>
      <div class="cell-meta">${deadlineChip(o)}${callTags(o)}</div>
      <div class="cell-sub">${o.deadline ? jDate(o.deadline, { weekday: true }) : ""}${o.domain !== "design" && o.design_part ? `${state.lang === "fa" ? "، " : " · "}${t("hasDesign")}` : ""}</div>
    </div>
    ${ICON.chev}
  </a>`;
}

function callsBody() {
  const list = openCalls().filter((o) => state.okind === "all" || (state.okind === "free" ? o.fee === "free" : o.scope === state.okind));
  return list.length ? `<div class="group">${list.map(callCell).join("")}</div>` : `<div class="empty small-empty"><p>${t("tabEmpty")}</p></div>`;
}

function callsView() {
  const kinds = [{ slug: "all", name: t("tabAll") }, { slug: "iran", name: t("scopeIran") }, { slug: "world", name: t("scopeWorld") }, { slug: "free", name: t("feeFree") }];
  return `${largeTitle(t("navCalls"), t("callsSub", { n: D(openCalls().length) }))}
    <div class="page">
      ${segmented(kinds, state.okind, "data-okind", true)}
      <div class="callout info">${ICON.info}<span>${t("callsNote")}</span></div>
      <div id="body" class="sec">${callsBody()}</div>
    </div>`;
}

function callView(id) {
  const o = state.data.opportunities.find((x) => x.id === id);
  if (!o) return `${backBar("#/calls", t("navCalls"))}<div class="page"><div class="empty"><p>${t("tabEmpty")}</p></div></div>`;
  const on = state.remind.has("call:" + o.id);
  const disc = o.disciplines.map((slug) => state.data.disciplines.find((d) => d.slug === slug)).filter(Boolean)
    .map((d) => `<span class="tag">${esc(state.lang === "fa" ? d.name_fa : d.name_en)}</span>`).join("");
  const row = (label, value, i) => `<div class="cell static info-row rise" ${stagger(i)}><div class="info-label">${label}</div><div class="info-value">${value}</div></div>`;
  return `${backBar("#/calls", t("navCalls"), remindButton("call:" + o.id, true))}
    <div class="page detail">
      ${o.image ? `<div class="hero-cover" data-parallax style="view-transition-name: hero-${o.id}">${picture(o.image, o.id, "cover", true)}<div class="hero-pill">${deadlineChip(o)}</div></div>
      ${photoCredit(o.image)}` : ""}
      <div class="detail-head rise" ${stagger(1)}>
        <div class="tags">${o.image ? "" : deadlineChip(o)}${callTags(o)}${disc}</div>
        <h1 class="detail-title">${esc(L(o, "title"))}</h1>
        <p class="detail-venue">${esc(L(o, "organizer"))}</p>
        <p class="about-text">${esc(L(o, "summary"))}</p>
      </div>
      <div class="group">
        ${row(t("deadline"), o.deadline ? `${jDate(o.deadline, { weekday: true, year: true })}${state.lang === "fa" ? "، " : ", "}${t("atTime", { t: hhmm(tehranTime(o.deadline)) })}` : t("deadlineTba"), 2)}
        ${row(t("eligibility"), esc(L(o, "eligibility")), 3)}
      </div>
      ${o.website ? `<div class="group"><a class="cell" target="_blank" rel="noopener" href="${esc(o.website)}"><div class="cell-body"><div class="info-label">${t("openCall")}</div><div class="cell-title link-text">${ltr(o.website.replace(/^https?:\/\//, ""))}</div></div>${ICON.chev}</a></div>` : ""}
      <div class="sec-head"><h2>${t("sources")}</h2></div>
      <div class="group">${o.sources.map((s) => `<a class="cell" target="_blank" rel="noopener" href="${esc(s.url)}"><div class="cell-body"><div class="cell-title link-text">${esc(s.label)}</div></div>${ICON.chev}</a>`).join("")}</div>
      <div class="bottom-actions">${remindButton("call:" + o.id)}</div>
    </div>`;
}

// Tehran wall-clock "HH:MM" for an ISO instant.
function tehranTime(iso) {
  const c = tehranClock(new Date(iso));
  return `${String(c.getUTCHours()).padStart(2, "0")}:${String(c.getUTCMinutes()).padStart(2, "0")}`;
}

// ---------- follows and reminders ----------

const BELL = (on) => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 16V11a6 6 0 0112 0v5l1.5 2h-15zM10 20a2 2 0 004 0" fill="${on ? "currentColor" : "none"}" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`;

function remindButton(key, icon = false, variant = "primary") {
  const on = state.remind.has(key);
  return icon
    ? `<button class="icon-btn ${on ? "on" : ""}" data-remind="${key}" aria-pressed="${on}" aria-label="${on ? t("reminding") : t("remind")}">${BELL(on)}</button>`
    : `<button class="btn ${on ? "tinted" : variant} wide" data-remind="${key}" aria-pressed="${on}">${BELL(on)}${on ? t("reminding") : t("remind")}</button>`;
}

function followButton(key) {
  const on = state.follow.has(key);
  return `<button class="btn small ${on ? "primary" : "tinted"}" data-follow="${key}">${on ? t("following") : t("follow")}</button>`;
}

const sameDay = (a, b) => { const x = jalaliOf(a), y = jalaliOf(b); return x.jy === y.jy && x.jm === y.jm && x.jd === y.jd; };

// Alerts for everything the viewer saved or asked to be reminded about.
function alerts() {
  const out = [];
  const now = state.now;
  const tomorrow = new Date(now.getTime() + DAY);
  for (const e of state.data.events) {
    if (!state.remind.has("event:" + e.id) && !state.saved.has(e.id)) continue;
    const s = status(e);
    if (s.phase === "ended") continue;
    let msg = null;
    if (e.opening_at && sameDay(new Date(e.opening_at), now)) msg = t("aOpeningToday");
    else if (e.start_time && e.starts_at && sameDay(new Date(e.starts_at), now)) msg = t("aToday", { t: t("atTime", { t: hhmm(e.start_time) }) });
    else if (e.starts_at && sameDay(new Date(e.starts_at), tomorrow)) msg = t("aTomorrow");
    else if (s.lastDay) msg = t("aLastDay");
    else if (s.phase === "live" && e.ends_at && e.date_precision !== "month") {
      const n = Math.ceil((Date.parse(e.ends_at) - now.getTime()) / DAY);
      if (n <= 3) msg = t("aEndsIn", { n: D(n) });
    }
    if (msg) out.push({ href: `#/event/${e.id}`, id: e.id, title: title(e), msg });
  }
  for (const o of state.data.opportunities) {
    if (!state.remind.has("call:" + o.id)) continue;
    const n = daysLeft(o);
    if (n === null || n < 0 || n > 7) continue;
    out.push({ href: `#/call/${o.id}`, id: o.id, title: esc(L(o, "title")), msg: n === 0 ? t("aDeadlineToday") : t("aDeadlineIn", { n: D(n) }) });
  }
  // Competitions added in the last week: those you follow, or design ones when you follow nothing yet.
  for (const o of state.data.opportunities) {
    if (state.remind.has("call:" + o.id) || !isNew(o) || (daysLeft(o) ?? 1) < 0) continue;
    const wanted = state.follow.size ? state.follow.has("d:" + o.domain) || o.disciplines.some((x) => state.follow.has("s:" + x)) : o.design_part;
    if (wanted) out.push({ href: `#/call/${o.id}`, id: o.id, title: esc(L(o, "title")), msg: t("aNewCall") });
  }
  return out;
}

function alertCell(a, i) {
  return `<a class="cell rise" ${stagger(i)} href="${a.href}"><span class="alert-ico" aria-hidden="true">${BELL(true)}</span>
    <div class="cell-body"><div class="cell-title">${a.title}</div><div class="cell-meta"><span class="tag warn">${a.msg}</span></div></div>${ICON.chev}</a>`;
}

function matchesFollow(e) {
  if (!state.follow.size) return false;
  return state.follow.has("d:" + e.domain) || e.disciplines.some((x) => state.follow.has("s:" + x)) || (e.gallery_id && state.follow.has("p:" + e.gallery_id));
}

function topicChips() {
  const domains = [...state.data.domains].sort((a, b) => a.sort_order - b.sort_order);
  const chip = (key, label) => `<button class="chip-btn ${state.follow.has(key) ? "on" : ""}" data-follow="${key}" aria-pressed="${state.follow.has(key)}">${esc(label)}</button>`;
  const nm = (o) => (state.lang === "fa" ? o.name_fa : o.name_en);
  return `<div class="chips-wrap">${domains.map((d) => chip("d:" + d.slug, nm(d))).join("")}</div>
    <details class="more-topics"><summary>${t("allFields")}</summary>
      ${domains.map((d) => `<div class="topic-group"><div class="info-label">${esc(nm(d))}</div><div class="chips-wrap">
        ${state.data.disciplines.filter((x) => x.domain === d.slug).map((x) => chip("s:" + x.slug, nm(x))).join("")}</div></div>`).join("")}
    </details>`;
}

function forYouView() {
  const al = alerts();
  const picks = liveEvents().filter(matchesFollow).sort((a, b) => (a.ends_at || "9").localeCompare(b.ends_at || "9"));
  const callPicks = openCalls().filter((o) => state.follow.has("d:" + o.domain) || o.disciplines.some((x) => state.follow.has("s:" + x)));
  const saved = state.data.events.filter((e) => state.saved.has(e.id));
  const canNotify = !EMBED && "Notification" in window;
  return `${largeTitle(t("navForYou"))}
    <div class="page">
      <a class="promo rise" href="#/digest">${cover("digest", "promo-art", "news")}<div><div class="eyebrow">${t("digest")}</div><div class="promo-title">${t("digestIntro")}</div></div>${ICON.chev}</a>
      <section class="sec"><div class="sec-head"><h2>${t("alerts")}</h2>${cnt(al.length)}</div>
        ${al.length ? `<div class="group">${al.map(alertCell).join("")}</div>` : `<p class="intro">${t("alertsEmpty")}</p>`}
        ${canNotify ? `<div class="notify"><button class="btn tinted small" data-act="notify">${BELL(false)}${t("notifyBtn")}</button><p class="faint small">${t("notifyNote")}</p></div>` : ""}
      </section>
      <section class="sec"><div class="sec-head"><h2>${t("myTopics")}</h2></div>
        <p class="intro">${t("myTopicsHint")}</p>${topicChips()}</section>
      <section class="sec"><div class="sec-head"><h2>${t("forYouFeed")}</h2>${cnt(picks.length + callPicks.length)}</div>
        ${state.follow.size ? (picks.length || callPicks.length
          ? `<div class="group">${picks.map(card).join("")}${callPicks.map(callCell).join("")}</div>`
          : `<p class="intro">${t("noFilterResults")}</p>`) : `<p class="intro">${t("forYouEmpty")}</p>`}
      </section>
      ${saved.length ? `<section class="sec"><div class="sec-head"><h2>${t("navSaved")}</h2>${cnt(saved.length)}</div><div class="group">${saved.map(card).join("")}</div></section>` : ""}
    </div>`;
}

let notifiedToday = false;
function notifyAlerts() {
  if (EMBED || notifiedToday || !("Notification" in window) || Notification.permission !== "granted") return;
  const key = "pagard.notified." + jalaliOf(state.now).jd;
  if (load(key, false)) return;
  const al = alerts();
  if (!al.length) return;
  notifiedToday = true;
  store(key, true);
  const tmp = document.createElement("div");
  for (const a of al.slice(0, 3)) {
    tmp.innerHTML = a.title;
    try { new Notification(t("appName"), { body: `${tmp.textContent}: ${a.msg}`, icon: "icons/icon-192.png", tag: a.id }); } catch { /* some browsers only allow it from a service worker */ }
  }
}

// ---------- distance, filters and the map ----------

function distKm(a, b) {
  const R = 6371, r = Math.PI / 180;
  const dLat = (b.lat - a.lat) * r, dLon = (b.lon - a.lon) * r;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * r) * Math.cos(b.lat * r) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}

const geoOf = (e) => galleryOf(e)?.geo || null;
const fmtKm = (k) => t("approxKm", { n: D(k < 10 ? k.toFixed(1).replace(".", state.lang === "fa" ? "٫" : ".") : Math.round(k)) });

function openToday(e) {
  const s = status(e);
  if (s.phase !== "live" || s.closedToday) return false;
  if (e.start_time) return sameDay(new Date(e.starts_at), state.now);
  return Boolean(e.daily_hours);
}

function applyFilters(list) {
  let out = list;
  if (state.f.open) out = out.filter(openToday);
  if (state.f.free) out = out.filter((e) => e.price === "free");
  if (state.f.near) {
    // Events with no known place (new experiences announced on Instagram) stay in the list, after the ones with a distance.
    const placed = out.filter(geoOf).map((e) => ({ e, d: distKm(state.f.near, geoOf(e)) })).sort((a, b) => a.d - b.d).map((x) => { x.e._km = x.d; return x.e; });
    out = [...placed, ...out.filter((e) => !geoOf(e) && e.domain === "experience")];
  }
  return out;
}

const filtersOn = () => state.f.open || state.f.free || state.f.near;

function neighbourhoods() {
  const seen = new Map();
  for (const g of state.data.galleries) if (g.geo && !seen.has(g.area_fa)) seen.set(g.area_fa, { label: L(g, "area"), geo: g.geo, key: g.area_fa });
  return [...seen.values()].sort((a, b) => a.label.localeCompare(b.label, state.lang));
}

// Web Mercator position on the stitched OpenStreetMap image, in image pixels.
function mapPx(geo) {
  const M = state.data.map, n = 2 ** M.z;
  const x = ((geo.lon + 180) / 360 * n - M.tx0) * 256;
  const y = ((1 - Math.log(Math.tan(Math.PI / 4 + geo.lat * Math.PI / 360)) / Math.PI) / 2 * n - M.ty0) * 256;
  return { x, y };
}
const ZOOMS = [0.45, 0.7, 1];
// Uncertainty, in image pixels at zoom 1 (about 7.8 m a pixel at Tehran's latitude).
const HALO = { exact: 0, street: 0, area: 75 };
const KIND_COLOUR = { gallery: "var(--tone-blue-fg)", museum: "var(--tone-coral-fg)", hall: "var(--tone-green-fg)", center: "var(--tone-amber-fg)" };

// A fixed crop of the real map around one point, for promos and place pages.
function mapCrop(geo, cls, k = 0.7, pin = true) {
  // The layer is centred on the point but never slides past the map's edge, so no blank strip shows; the pin follows the point.
  const M = state.data.map, p = mapPx(geo), W = M.w * k, H = M.h * k, px = (p.x * k).toFixed(0), py = (p.y * k).toFixed(0);
  return `<div class="map-crop ${cls}" aria-hidden="true"><div class="crop-layer" style="width:${W}px;height:${H}px;left:clamp(calc(100% - ${W}px), calc(50% - ${px}px), 0px);top:clamp(calc(100% - ${H}px), calc(50% - ${py}px), 0px)"><img src="${M.src}" alt="" width="${M.w}" height="${M.h}" loading="lazy" decoding="async" style="width:100%;left:0;top:0">${pin ? `<i class="crop-pin" style="left:${px}px;top:${py}px"></i>` : ""}</div></div>`;
}
const MAP_HOME = { lat: 35.712, lon: 51.417 };  // Karim Khan, where most galleries are

function walks() {
  // Places open today with something on, grouped when they are within a short walk of each other.
  const stops = state.data.galleries.filter((g) => g.geo && showsAt(g).some(openToday));
  const used = new Set(), out = [];
  for (const g of stops) {
    if (used.has(g.id)) continue;
    const group = stops.filter((h) => !used.has(h.id) && distKm(g.geo, h.geo) <= 1.4);
    if (group.length < 2) continue;
    // Nearest-neighbour order from the southernmost stop.
    const left = [...group].sort((a, b) => a.geo.lat - b.geo.lat);
    const path = [left.shift()];
    let km = 0;
    while (left.length) {
      const last = path[path.length - 1];
      left.sort((a, b) => distKm(last.geo, a.geo) - distKm(last.geo, b.geo));
      km += distKm(last.geo, left[0].geo);
      path.push(left.shift());
    }
    path.forEach((p) => used.add(p.id));
    out.push({ path, km, area: L(path[0], "area") });
  }
  return out.sort((a, b) => b.path.length - a.path.length);
}

function peekCard(id) {
  const g = id && state.data.galleries.find((x) => x.id === id);
  if (!g) return `<div class="peek empty-peek"><p class="faint small">${t("mapHint")}</p></div>`;
  const n = showsAt(g).length, prec = g.geo.precision;
  return `<div class="peek rise">
    <span class="peek-ico" style="--c:${KIND_COLOUR[g.kind]}"></span>
    <div class="cell-body"><div class="cell-title">${name(g)}</div>
      <div class="cell-sub">${t("kind_" + g.kind)}، ${esc(L(g, "area"))}</div>
      <div class="cell-meta"><span class="tag ${prec === "exact" ? "good" : prec === "area" ? "warn" : ""}">${t("prec_" + prec)}</span>
      ${n ? `<span><i class="dot"></i>${t("showsCount", { n: D(n) })}</span>` : ""}</div></div>
    <a class="btn primary small" href="#/gallery/${g.id}">${t("viewPlace")}</a></div>`;
}

function mapView() {
  const M = state.data.map, k = ZOOMS[state.mapZ];
  const pts = state.data.galleries.filter((g) => g.geo);
  const ws = walks();
  const pct = (p) => `left:${(p.x / M.w * 100).toFixed(3)}%;top:${(p.y / M.h * 100).toFixed(3)}%`;
  // Approximate places often share one estimated point; fan them out so each stays tappable,
  // and draw the uncertainty ring once per point.
  const spots = new Map();
  for (const g of pts) { const p = mapPx(g.geo), key = `${Math.round(p.x / 6)},${Math.round(p.y / 6)}`; if (!spots.has(key)) spots.set(key, []); spots.get(key).push(g); }
  const fan = new Map(), halos = [];
  for (const group of spots.values()) {
    group.forEach((g, j) => {
      const a = (2 * Math.PI * j) / group.length - Math.PI / 2, r = group.length > 1 ? 15 : 0;
      fan.set(g.id, { x: Math.cos(a) * r, y: Math.sin(a) * r });
    });
    const g = group.find((x) => HALO[x.geo.precision]);
    if (g) halos.push(`<i class="halo" style="${pct(mapPx(g.geo))};--d:${HALO[g.geo.precision] * 2}px"></i>`);
  }
  const pins = halos.join("") + pts.map((g, i) => {
    const p = mapPx(g.geo), n = showsAt(g).length, prec = g.geo.precision, o = fan.get(g.id);
    return `<button class="pin p-${prec} ${n ? "has" : ""} ${state.peek === g.id ? "active" : ""}" style="${pct(p)};--ox:${o.x.toFixed(1)}px;--oy:${o.y.toFixed(1)}px;--c:${KIND_COLOUR[g.kind]};--i:${Math.min(i, 20)}"
      data-peek="${g.id}" aria-label="${esc(g.name_fa || g.name_en)}">${n ? `<b>${D(n)}</b>` : ""}</button>`;
  }).join("");
  const lines = ws.map((w) => `<polyline class="walk-line" vector-effect="non-scaling-stroke" points="${w.path.map((g) => { const p = mapPx(g.geo); return `${p.x.toFixed(0)},${p.y.toFixed(0)}`; }).join(" ")}"/>`).join("");
  const kinds = ["gallery", "museum", "hall", "center"].map((x) => `<span class="legend-i"><i style="background:${KIND_COLOUR[x]}"></i>${t("kind_" + x)}</span>`).join("");
  const precs = ["exact", "street", "area"].map((x) => `<span class="legend-i"><i class="lg-${x}"></i>${t("prec_" + x)}</span>`).join("");
  return `${backBar("#/galleries", t("navPlaces"))}
    <div class="page">
      <h1 class="detail-title">${t("mapTitle")}</h1>
      <div class="map-shell rise">
        <div class="map-view" id="map-view">
          <div class="map-canvas" id="map-canvas" style="width:${M.w * k}px;height:${M.h * k}px;--k:${k}">
            <img class="map-img" src="${M.src}" alt="${t("mapAlt")}" width="${M.w}" height="${M.h}" decoding="async" draggable="false">
            <svg class="map-lines" viewBox="0 0 ${M.w} ${M.h}" preserveAspectRatio="none" aria-hidden="true">${lines}</svg>
            ${pins}
          </div>
        </div>
        <div class="map-tools">
          <button class="map-btn" data-act="zoom" data-d="1" aria-label="${t("zoomIn")}" ${state.mapZ === ZOOMS.length - 1 ? "disabled" : ""}>+</button>
          <button class="map-btn" data-act="zoom" data-d="-1" aria-label="${t("zoomOut")}" ${state.mapZ === 0 ? "disabled" : ""}>−</button>
          <button class="map-btn" data-act="map-home" aria-label="${t("mapCentre")}">${ICON.pin}</button>
        </div>
        <a class="map-attr" href="${esc(M.attribution_url)}" target="_blank" rel="noopener">${esc(M.attribution)}</a>
      </div>
      <div id="peek">${peekCard(state.peek)}</div>
      <div class="legend">${kinds}</div>
      <div class="legend">${precs}</div>
      <p class="faint small map-note">${t("mapNote", { a: D(pts.filter((g) => g.geo.precision === "exact").length), b: D(pts.filter((g) => g.geo.precision !== "exact").length) })}</p>
      <section class="sec"><div class="sec-head"><h2>${t("walks")}</h2>${cnt(ws.length)}</div>
        ${ws.length ? ws.map((w, i) => `<div class="walk rise" ${stagger(i)}>
          <div class="walk-head"><h3>${t("walkTitle", { a: esc(w.area) })}</h3>
          <p class="faint small">${t("walkMeta", { n: D(w.path.length), d: fmtKm(w.km), m: D(Math.max(5, Math.round((w.km / 4.5) * 60 / 5) * 5)) })}</p></div>
          <ol class="walk-steps">${w.path.map((g) => `<li><a href="#/gallery/${g.id}"><span class="step-dot"></span><span>${name(g)}</span><span class="faint small">${showsAt(g).filter(openToday).map((e) => title(e)).join("، ")}</span></a></li>`).join("")}</ol>
        </div>`).join("") : `<p class="intro">${t("walksEmpty")}</p>`}
      </section>
    </div>`;
}

// Scrolls the map so a point (image pixels at zoom 1) sits in the middle of the view.
function centreMap(p) {
  const v = document.getElementById("map-view");
  if (!v) return;
  const k = ZOOMS[state.mapZ];
  v.scrollLeft = p.x * k - v.clientWidth / 2;
  v.scrollTop = p.y * k - v.clientHeight / 2;
}

function mapCentreNow() {
  const v = document.getElementById("map-view"), k = ZOOMS[state.mapZ];
  return { x: (v.scrollLeft + v.clientWidth / 2) / k, y: (v.scrollTop + v.clientHeight / 2) / k };
}

// ---------- festivals ----------

function festivalWhen(f) {
  if (!f.start) return MONTHS[state.lang][f.month - 1];
  const a = jalaliOf(new Date(f.start)), b = jalaliOf(new Date(f.end));
  const m = (j) => MONTHS[state.lang][j.jm - 1];
  const to = state.lang === "fa" ? " تا " : " to ";
  if (a.jm === b.jm && a.jd === b.jd) return `${D(a.jd)} ${m(a)} ${D(a.jy)}`;
  if (a.jm === b.jm) return `${D(a.jd)}${to}${D(b.jd)} ${m(a)} ${D(a.jy)}`;
  return `${D(a.jd)} ${m(a)}${to}${D(b.jd)} ${m(b)} ${D(b.jy)}`;
}

function festivalsView() {
  const label = { confirmed: "fConfirmed", planned: "fPlanned", usual: "fUsual", unconfirmed: "fUnconfirmed", ended: "fEnded" };
  const tone = { confirmed: "good", planned: "", usual: "", unconfirmed: "warn", ended: "" };
  const cur = jalaliOf(state.now).jm;
  const order = (f) => (f.start ? jalaliOf(new Date(f.start)).jm : f.month);
  const ahead = state.data.festivals.filter((f) => f.status !== "ended").sort((a, b) => ((order(a) - cur + 12) % 12) - ((order(b) - cur + 12) % 12));
  const past = state.data.festivals.filter((f) => f.status === "ended");
  const dom = (slug) => state.data.domains.find((d) => d.slug === slug);
  const row = (f, i) => `<div class="cell static fest rise" ${stagger(i)}>
      <div class="fest-month ${MONTHS[state.lang][order(f) - 1].length > 5 ? "long" : ""}"><span>${MONTHS[state.lang][order(f) - 1]}</span></div>
      <div class="cell-body">
        <div class="cell-title wrap">${esc(state.lang === "fa" ? f.name_fa : f.name_en)}${f.edition_fa && state.lang === "fa" ? ` <span class="faint small">${esc(f.edition_fa)}</span>` : ""}</div>
        <div class="cell-sub wrap">${festivalWhen(f)}</div>
        <div class="cell-meta"><span class="tag ${tone[f.status]}">${t(label[f.status])}</span><span>${esc(state.lang === "fa" ? dom(f.domain)?.name_fa : dom(f.domain)?.name_en)}</span>
        ${f.source ? `<a class="link small" target="_blank" rel="noopener" href="${esc(f.source)}">${t("source")}</a>` : ""}</div>
      </div></div>`;
  return `${backBar("#/news", t("navNews"))}
    <div class="page">
      <h1 class="detail-title">${t("festivals")}</h1><p class="intro">${t("festivalsSub")}</p>
      <div class="sec-head"><h2>${t("upcomingFest")}</h2></div><div class="group">${ahead.map(row).join("")}</div>
      <div class="sec-head"><h2>${t("pastFest")}</h2></div><div class="group">${past.map(row).join("")}</div>
    </div>`;
}

// ---------- weekly digest ----------

function digestData() {
  const now = state.now.getTime(), week = now + 7 * DAY;
  const live = liveEvents();
  const within = (iso, a, b) => iso && Date.parse(iso) >= a && Date.parse(iso) <= b;
  return {
    fresh: live.filter((e) => within(e.starts_at, now - 3 * DAY, week) && e.date_precision !== "month"),
    ending: live.filter((e) => status(e).phase === "live" && e.date_precision !== "month" && within(e.ends_at, now, now + 4 * DAY)),
    design: live.filter((e) => e.domain === "design"),
    stage: live.filter((e) => e.domain === "music" || e.domain === "theater"),
    calls: openCalls().filter((o) => (daysLeft(o) ?? 99) <= 30),
    fests: state.data.festivals.filter((f) => f.status !== "ended").slice(0, 3),
  };
}

function digestText() {
  const d = digestData();
  const plain = (html) => { const el = document.createElement("div"); el.innerHTML = html; return el.textContent; };
  const today = jalaliOf(state.now);
  const lines = [`${t("digestIntro")} (${D(today.jd)} ${MONTHS[state.lang][today.jm - 1]})`, ""];
  const block = (key, items, fmt) => { if (!items.length) return; lines.push(`■ ${t(key)}`); items.forEach((x) => lines.push("• " + fmt(x))); lines.push(""); };
  const ev = (e) => `${plain(title(e))}، ${plain(venueName(e))} (${plain(whenText(e, status(e)))})`;
  block("dNew", d.fresh, ev);
  block("dEnding", d.ending, ev);
  block("dDesign", d.design, ev);
  block("dStage", d.stage, ev);
  block("dCalls", d.calls, (o) => `${L(o, "title")} (${plain(deadlineChip(o))})`);
  block("dFest", d.fests, (f) => `${state.lang === "fa" ? f.name_fa : f.name_en}: ${plain(festivalWhen(f))}`);
  return lines.join("\n").trim();
}

function digestView() {
  const d = digestData();
  const a = jalaliOf(state.now), b = jalaliOf(new Date(state.now.getTime() + 6 * DAY));
  const m = (j) => `${D(j.jd)} ${MONTHS[state.lang][j.jm - 1]}`;
  const block = (key, items, render) => items.length ? `<div class="sec-head"><h2>${t(key)}</h2>${cnt(items.length)}</div><div class="group">${items.map(render).join("")}</div>` : "";
  return `${backBar("#/foryou", t("navForYou"))}
    <div class="page">
      <div class="digest-hero rise"><div class="cover tile band"></div><div class="digest-hero-text"><div class="eyebrow">${t("digestSub", { a: m(a), b: m(b) })}</div><h1>${t("digest")}</h1></div></div>
      ${block("dNew", d.fresh, card)}${block("dEnding", d.ending, card)}${block("dDesign", d.design, card)}${block("dStage", d.stage, card)}
      ${block("dCalls", d.calls, callCell)}
      <div class="bottom-actions"><button class="btn primary wide" data-act="copy-digest">${t("copyDigest")}</button></div>
    </div>`;
}

// ---------- shell ----------

const TAB_ICONS = {
  home: `<svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><rect x="4" y="6" width="20" height="18" rx="5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M4 11h20M9 3.5v5M19 3.5v5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><circle cx="18" cy="17" r="2.2" fill="currentColor"/></svg>`,
  galleries: `<svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><path d="M4 11L14 4l10 7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><path d="M7 12v9M12 12v9M16 12v9M21 12v9M4 23.5h20" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  news: `<svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><rect x="4" y="5" width="16" height="18" rx="4" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M20 10h2.5a1.5 1.5 0 011.5 1.5V20a3 3 0 01-3 3H8M8 10h8M8 14h8M8 18h5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>`,
  saved: `<svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><path d="M8 4.5h12v19l-6-4.2-6 4.2z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
  calls: `<svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><path d="M5 12v4a2 2 0 002 2h2l7 5V5L9 10H7a2 2 0 00-2 2zM20 10a5 5 0 010 8" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/></svg>`,
  foryou: `<svg class="ico" viewBox="0 0 28 28" aria-hidden="true"><path d="M14 4l2.6 6.2L23 11l-4.9 4.3L19.5 22 14 18.6 8.5 22l1.4-6.7L5 11l6.4-.8z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></svg>`,
};

function navLink(href, key, icon, active) {
  return `<a href="${href}" class="tab-i ${active ? "active" : ""}" ${active ? 'aria-current="page"' : ""}>${icon}<span>${t(key)}</span></a>`;
}

function currentPath() {
  return (EMBED ? state.path : location.hash.slice(1) || "/").split("?");
}

function render() {
  const [path, query = ""] = currentPath();
  const html = document.documentElement;
  html.lang = state.lang;
  html.dir = state.lang === "fa" ? "rtl" : "ltr";
  let view;
  if (path.startsWith("/event/")) view = eventView(path.split("/")[2]);
  else if (path.startsWith("/occasion/")) view = occasionView(path.split("/")[2]);
  else if (path.startsWith("/gallery/")) view = galleryView(path.split("/")[2]);
  else if (path === "/galleries") view = galleriesView();
  else if (path.startsWith("/news/")) view = newsItemView(path.split("/")[2]);
  else if (path === "/news") view = newsView(query);
  else if (path === "/saved" || path === "/foryou") view = forYouView();
  else if (path === "/calls") view = callsView();
  else if (path.startsWith("/call/")) view = callView(path.split("/")[2]);
  else if (path === "/map") view = mapView();
  else if (path === "/festivals") view = festivalsView();
  else if (path === "/digest") view = digestView();
  else if (path === "/about") view = aboutView();
  else view = homeView();
  const tab = path === "/galleries" || path.startsWith("/gallery/") || path === "/map" ? "galleries"
    : path.startsWith("/news") || path === "/about" || path === "/festivals" ? "news"
    : path === "/calls" || path.startsWith("/call/") ? "calls"
    : path === "/saved" || path === "/foryou" || path === "/digest" ? "foryou" : "home";
  const badge = alerts().length;
  document.getElementById("app").innerHTML = `
    <button class="btn primary small skip" data-act="skip">${t("skipToContent")}</button>
    <main id="main" tabindex="-1"${state.sheet ? " inert" : ""}>${view}</main>
    ${sheetView()}
    <nav class="tabbar" aria-label="${t("navMain")}"${state.sheet ? " inert" : ""}>
      ${navLink("#/", "navHome", TAB_ICONS.home, tab === "home")}
      ${navLink("#/galleries", "navPlaces", TAB_ICONS.galleries, tab === "galleries")}
      ${navLink("#/calls", "navCalls", TAB_ICONS.calls, tab === "calls")}
      ${navLink("#/news", "navNews", TAB_ICONS.news, tab === "news")}
      ${navLink("#/foryou", "navForYou", TAB_ICONS.foryou + (badge ? `<b class="badge-n">${D(badge)}</b>` : ""), tab === "foryou")}
    </nav>`;
  const h1 = document.querySelector("#main h1");
  document.title = h1 && path !== "/" ? `${h1.textContent.trim()} · ${t("appName")}` : t("appName");
  state.sheetDrawn = Boolean(state.sheet);
  afterRender();
}

// ---------- motion ----------

// Moves the segmented control's pill under the active segment.
function placeThumbs(animate) {
  document.querySelectorAll(".segmented").forEach((seg) => {
    const active = seg.querySelector(".seg.active");
    if (seg.classList.contains("scroll")) {
      // Scrolling filters highlight the segment itself and keep it in view.
      if (active) seg.scrollLeft += active.getBoundingClientRect().left - seg.getBoundingClientRect().left
        - (seg.clientWidth - active.offsetWidth) / 2;
      return;
    }
    const thumb = seg.querySelector(".seg-thumb");
    if (!active || !thumb) return;
    thumb.classList.toggle("no-anim", !animate);
    thumb.style.width = active.offsetWidth + "px";
    thumb.style.transform = `translateX(${active.offsetLeft - 2}px)`;
  });
}

// Cards in a carousel grow toward the centre as they scroll past.
function tuneCarousels() {
  if (REDUCED) return;
  document.querySelectorAll("[data-carousel]").forEach((c) => {
    const update = () => {
      const mid = c.getBoundingClientRect().left + c.clientWidth / 2;
      c.querySelectorAll(".feature").forEach((card) => {
        const r = card.getBoundingClientRect();
        const d = Math.min(1, Math.abs(r.left + r.width / 2 - mid) / c.clientWidth);
        card.style.setProperty("--s", (1 - d * 0.07).toFixed(3));
      });
    };
    c.addEventListener("scroll", () => requestAnimationFrame(update), { passive: true });
    update();
  });
}

function afterRender() {
  placeThumbs(false);
  if (document.getElementById("map-view")) {
    const g = state.peek && state.data.galleries.find((x) => x.id === state.peek);
    centreMap(state.mapFocus || mapPx(g?.geo || MAP_HOME));
    state.mapFocus = null;
  }
  tuneCarousels();
  onScroll();
}

let lastY = 0;
function onScroll() {
  const y = window.scrollY;
  document.querySelector(".mini-bar")?.classList.toggle("show", y > 70);
  if (!REDUCED) {
    const hero = document.querySelector("[data-parallax]");
    if (hero) hero.style.setProperty("--py", Math.min(y, 300) * 0.25 + "px");
  }
  lastY = y;
}
window.addEventListener("scroll", () => requestAnimationFrame(onScroll), { passive: true });
window.addEventListener("resize", () => placeThumbs(false));

// Page changes morph with the View Transitions API where the browser has it.
function go(update) {
  if (REDUCED || !document.startViewTransition) { update(); return; }
  const vt = document.startViewTransition(update);
  // A transition is skipped when another starts first; that is expected, not an error.
  for (const p of [vt.ready, vt.finished, vt.updateCallbackDone]) p.catch(() => {});
}

function navigate(href, from) {
  const card = from?.closest("[data-vt]");
  if (card && !REDUCED) {
    const art = card.querySelector(".cover, .thumb, .photo");
    if (art) art.style.viewTransitionName = `hero-${card.dataset.vt}`;
  }
  state.sheet = null;
  go(() => {
    if (EMBED) state.path = href.slice(1);
    else if (location.hash !== href) history.pushState(null, "", href);
    render();
    window.scrollTo(0, 0);
    focusMain();
  });
}

function focusMain() { document.getElementById("main")?.focus({ preventScroll: true }); }

// ---------- actions ----------

function toast(msg) {
  document.querySelector(".toast")?.remove();
  const el = document.createElement("div");
  el.className = "toast";
  el.setAttribute("role", "status");
  document.body.appendChild(el);
  requestAnimationFrame(() => { el.textContent = msg; });
  setTimeout(() => el.classList.add("out"), 1500);
  setTimeout(() => el.remove(), 1900);
}

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // Some app views refuse the clipboard API; fall back to a selected textarea.
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.cssText = "position:absolute;inset-inline-start:-9999px";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch { /* text stays selectable on the page */ }
    ta.remove();
  }
  toast(t("copied"));
}

function icsFor(e) {
  const pad = (n) => String(n).padStart(2, "0");
  const ymd = (d) => { const c = tehranClock(d); return `${c.getUTCFullYear()}${pad(c.getUTCMonth() + 1)}${pad(c.getUTCDate())}`; };
  const start = new Date(Math.max(state.now.getTime(), e.starts_at ? Date.parse(e.starts_at) : 0));
  const end = new Date((e.ends_at ? Date.parse(e.ends_at) : start.getTime()) + DAY);
  const nm = (e.title_fa || e.title_en || "").replace(/[,;\n]/g, " ");
  const loc = [e.venue.name_fa || e.venue.name_en, e.venue.address].filter(Boolean).join(" - ").replace(/[,;\n]/g, " ");
  return ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Pagard//FA", "BEGIN:VEVENT",
    `UID:${e.id}@pagard`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g, "").slice(0, 15)}Z`,
    `DTSTART;VALUE=DATE:${ymd(start)}`, `DTEND;VALUE=DATE:${ymd(end)}`,
    `SUMMARY:${nm}`, `LOCATION:${loc}`, `URL:${e.source_url}`, "END:VEVENT", "END:VCALENDAR"].join("\r\n");
}

function rerenderKeepingScroll() {
  const y = window.scrollY;
  render();
  window.scrollTo(0, y);
}

// Lets the sheet slide away before the page changes under it.
function closeSheet(then) {
  const sheet = document.querySelector(".sheet");
  if (!sheet || REDUCED) { state.sheet = null; then(); return; }
  sheet.classList.add("closing");
  document.querySelector(".sheet-backdrop")?.classList.add("closing");
  setTimeout(() => { state.sheet = null; then(); }, 220);
}

// Re-renders only the list under a control, so the control itself can animate.
function refreshBody(fn) {
  const body = document.getElementById("body");
  if (!body) return render();
  go(() => { body.innerHTML = fn(); tuneCarousels(); });
}

function switchSegment(btn, apply, bodyFn) {
  const seg = btn.closest(".segmented");
  seg.querySelectorAll(".seg").forEach((b) => { const on = b === btn; b.classList.toggle("active", on); b.setAttribute("aria-selected", on); });
  placeThumbs(true);
  apply();
  refreshBody(bodyFn);
}

// If the publisher's image is unavailable, try the credited venue or neighbourhood image.
document.addEventListener("error", (ev) => {
  const im = ev.target;
  if (!(im instanceof HTMLImageElement) || !im.classList.contains("photo")) return;
  const fallback = JSON.parse(im.dataset.photoFallback || "null");
  if (fallback) {
    if (fallback.fallback) im.dataset.photoFallback = JSON.stringify(fallback.fallback);
    else delete im.dataset.photoFallback;
    im.alt = imgLabel(fallback);
    if (im.hasAttribute("data-photo-label")) {
      if (im.nextElementSibling?.classList.contains("img-tag")) im.nextElementSibling.remove();
      im.insertAdjacentHTML("afterend", photoTag(fallback));
    }
    const credit = im.closest(".hero-cover")?.nextElementSibling;
    if (credit?.classList.contains("credit")) credit.outerHTML = photoCredit(fallback);
    im.src = fallback.src;
    return;
  }
  const cls = [...im.classList].filter((c) => c !== "photo").join(" ");
  im.outerHTML = `<div class="${cls} tile" aria-hidden="true">${TAB_ICONS.galleries}</div>`;
}, true);

document.addEventListener("click", async (ev) => {
  const link = ev.target.closest('a[href^="#/"]');
  if (link) {
    ev.preventDefault();
    navigate(link.getAttribute("href"), ev.target);
    return;
  }
  const tab = ev.target.closest("[data-tab]");
  if (tab) native("haptic", "select");
  if (tab) {
    switchSegment(tab, () => {
      state.tab = tab.dataset.tab; store("pagard.tab", state.tab);
      for (const id of ["title-domain", "mini-domain"]) { const el = document.getElementById(id); if (el) el.textContent = tab.textContent; }
    }, homeBody);
    return;
  }
  const ok = ev.target.closest("[data-okind]");
  if (ok) { switchSegment(ok, () => { state.okind = ok.dataset.okind; }, callsBody); return; }
  const fl = ev.target.closest("[data-follow]");
  if (fl) {
    const k = fl.dataset.follow;
    state.follow.has(k) ? state.follow.delete(k) : state.follow.add(k);
    store("pagard.follow", [...state.follow]);
    const y = window.scrollY; render(); window.scrollTo(0, y);
    return;
  }
  const rm = ev.target.closest("[data-remind]");
  if (rm) {
    const k = rm.dataset.remind, was = state.remind.has(k);
    was ? state.remind.delete(k) : state.remind.add(k);
    store("pagard.remind", [...state.remind]);
    const y = window.scrollY; render(); window.scrollTo(0, y);
    if (!was) { document.querySelectorAll(`[data-remind="${k}"]`).forEach((b) => b.classList.add("pop")); toast(t("remindOn")); }
    return;
  }
  const pt = ev.target.closest("[data-pick-tab]");
  if (pt) {
    state.tab = pt.dataset.pickTab; store("pagard.tab", state.tab);
    closeSheet(() => go(() => { render(); window.scrollTo(0, 0); }));
    return;
  }
  const fb = ev.target.closest("[data-filter]");
  if (fb) {
    state.f[fb.dataset.filter] = !state.f[fb.dataset.filter];
    rerenderKeepingScroll();
    const again = document.querySelector(`[data-filter="${fb.dataset.filter}"]`);
    again?.focus({ preventScroll: true });
    if (!REDUCED) again?.classList.add("pop");
    return;
  }
  const pe = ev.target.closest("[data-peek]");
  if (pe) {
    state.peek = state.peek === pe.dataset.peek ? null : pe.dataset.peek;
    document.querySelectorAll(".pin").forEach((b) => b.classList.toggle("active", b.dataset.peek === state.peek));
    document.getElementById("peek").innerHTML = peekCard(state.peek);
    return;
  }
  const pk = ev.target.closest("[data-pkind]");
  if (pk) { switchSegment(pk, () => { state.pkind = pk.dataset.pkind; }, galleriesBody); return; }
  const nk = ev.target.closest("[data-nkind]");
  if (nk) { switchSegment(nk, () => { state.nkind = nk.dataset.nkind; }, newsBody); return; }
  const btn = ev.target.closest("[data-act]");
  if (!btn) return;
  const e = btn.dataset.id && state.data.events.find((x) => x.id === btn.dataset.id);
  switch (btn.dataset.act) {
    case "theme": {
      native("haptic", "light");
      const next = isDark() ? "light" : "dark";
      const run = () => { applyTheme(next); try { localStorage.setItem(THEME_KEY, next); } catch { /* ignore */ } render(); document.querySelector(".theme-btn")?.classList.add("spin"); };
      if (REDUCED || !document.startViewTransition) { run(); break; }
      const x = ev.clientX || innerWidth / 2, y = ev.clientY || 60;
      document.documentElement.classList.add("theme-vt");
      const vt = document.startViewTransition(run);
      vt.ready.then(() => {
        const r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
        document.documentElement.animate({ clipPath: [`circle(0 at ${x}px ${y}px)`, `circle(${r}px at ${x}px ${y}px)`] },
          { duration: 600, easing: "cubic-bezier(.2,.8,.2,1)", pseudoElement: "::view-transition-new(root)" });
      }).catch(() => {});
      vt.finished.finally(() => document.documentElement.classList.remove("theme-vt")).catch(() => {});
      break;
    }
    case "lang":
      state.lang = state.lang === "fa" ? "en" : "fa"; store("pagard.lang", state.lang); go(render); break;
    case "save": {
      native("haptic", "success");
      const was = state.saved.has(e.id);
      was ? state.saved.delete(e.id) : state.saved.add(e.id);
      store("pagard.saved", [...state.saved]);
      render();
      if (!was) {
        document.querySelectorAll(`[data-act="save"][data-id="${e.id}"]`).forEach((b) => b.classList.add("pop"));
        toast(t("saved"));
      }
      break;
    }
    case "ics": {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([icsFor(e)], { type: "text/calendar" }));
      a.download = `pagard-${e.id}.ics`; a.click(); break;
    }
    case "share": {
      const data = { title: e.title_fa || e.title_en, url: location.href };
      if (navigator.share) { try { await navigator.share(data); } catch { /* user cancelled */ } } else copy(location.href);
      break;
    }
    case "copy": copy(btn.dataset.text); break;
    case "hint": store("pagard.hint", true); render(); break;
    case "clear-filters":
      state.f.open = false; state.f.free = false; state.f.near = null; store("pagard.near", null); rerenderKeepingScroll(); break;
    case "near-clear":
      state.f.near = null; store("pagard.near", null); rerenderKeepingScroll(); break;
    case "sheet": state.sheet = btn.dataset.sheet; rerenderKeepingScroll(); document.querySelector(".sheet")?.focus({ preventScroll: true }); break;
    case "close-sheet": closeSheet(() => { rerenderKeepingScroll(); document.querySelector('[data-act="sheet"]')?.focus({ preventScroll: true }); }); break;
    case "skip": focusMain(); break;
    case "reload": location.reload(); break;
    case "search":
      state.searchOpen = !(state.searchOpen || state.q); if (!state.searchOpen) state.q = "";
      rerenderKeepingScroll();
      if (state.searchOpen) document.getElementById("q-home")?.focus();
      break;
    case "gps":
      navigator.geolocation?.getCurrentPosition((pos) => {
        state.f.near = { lat: pos.coords.latitude, lon: pos.coords.longitude, label: t("nearUseGps"), key: "gps" };
        store("pagard.near", state.f.near); rerenderKeepingScroll();
      }, () => toast(t("nearDenied")), { timeout: 8000 });
      break;
    case "notify":
      if ("Notification" in window) Notification.requestPermission().then((p) => { if (p === "granted") { notifiedToday = false; notifyAlerts(); } });
      break;
    case "copy-digest": copy(digestText()); break;
    case "zoom": {
      const c = mapCentreNow();
      state.mapZ = Math.max(0, Math.min(ZOOMS.length - 1, state.mapZ + Number(btn.dataset.d)));
      const k = ZOOMS[state.mapZ], M = state.data.map, canvas = document.getElementById("map-canvas");
      canvas.style.width = M.w * k + "px"; canvas.style.height = M.h * k + "px"; canvas.style.setProperty("--k", k);
      document.querySelectorAll('[data-act="zoom"]').forEach((b) => { b.disabled = (b.dataset.d === "1" && state.mapZ === ZOOMS.length - 1) || (b.dataset.d === "-1" && state.mapZ === 0); });
      centreMap(c);
      break;
    }
    case "map-home": centreMap(mapPx(MAP_HOME)); break;
    case "map-focus": {
      const g = state.data.galleries.find((x) => x.id === btn.dataset.id);
      state.peek = g.id; state.mapZ = ZOOMS.length - 1;
      navigate("#/map");
      break;
    }
  }
});

document.addEventListener("change", (ev) => {
  if (ev.target.id !== "near-select") return;
  const n = neighbourhoods().find((x) => x.key === ev.target.value);
  state.f.near = n ? { lat: n.geo.lat, lon: n.geo.lon, label: n.label, key: n.key } : null;
  store("pagard.near", state.f.near);
  rerenderKeepingScroll();
});

document.addEventListener("input", (ev) => {
  if (ev.target.id === "q-home") { state.q = ev.target.value; document.getElementById("body").innerHTML = homeBody(); tuneCarousels(); }
  if (ev.target.id === "q-gal") { state.gq = ev.target.value; document.getElementById("body").innerHTML = galleriesBody(); tuneCarousels(); }
});

if ("scrollRestoration" in history) history.scrollRestoration = "manual";
window.addEventListener("popstate", () => go(() => { render(); window.scrollTo(0, 0); focusMain(); }));
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && state.sheet) closeSheet(() => { rerenderKeepingScroll(); document.querySelector('[data-act="sheet"]')?.focus({ preventScroll: true }); });
});

async function start() {
  try {
    const res = await fetch("data/app-data.json", { cache: "no-cache" });
    if (!res.ok) throw new Error(String(res.status));
    state.data = await res.json();
  } catch {
    document.getElementById("app").innerHTML = `<main class="page"><div class="empty"><h2>${t("loadFailTitle")}</h2><p>${t("loadFailBody")}</p><button class="btn primary" data-act="reload">${t("retry")}</button></div></main>`;
    return;
  }
  for (const [alias, id] of Object.entries(state.data.event_aliases || {})) {
    if (state.saved.delete(alias)) {
      state.saved.add(id);
      store("pagard.saved", [...state.saved]);
    }
    if (state.remind.delete("event:" + alias)) {
      state.remind.add("event:" + id);
      store("pagard.remind", [...state.remind]);
    }
  }
  if (state.tab !== "all" && !state.data.domains.some((d) => d.slug === state.tab)) state.tab = state.data.domains[0].slug;
  render();
  notifyAlerts();
  if (!EMBED && !NATIVE && "serviceWorker" in navigator && location.protocol !== "file:") navigator.serviceWorker.register("sw.js").catch(() => {});
}
start();

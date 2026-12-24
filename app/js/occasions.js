import { jalaliOf, tehranClock } from "./jalali.js";

const DAY = 86_400_000;

const RULES = {
  christmas: /(?:^|[^\p{L}\p{N}])(?:کریسمس(?:ی)?|کرسمس(?:ی)?|جشن نوئل|christmas|xmas|x mas)(?=$|[^\p{L}\p{N}])/u,
  "new-year": /(?:^|[^\p{L}\p{N}])(?:سال نو(?:ی)? میلادی|سال جدید میلادی|(?:gregorian )?new year(?:['’]s)? (?:eve|day|celebration|party)|gregorian new year)(?=$|[^\p{L}\p{N}])/u,
  nowruz: /(?:^|[^\p{L}\p{N}])(?:نوروز(?:ی)?|nowruz|nowrooz|norouz|norooz|navruz)(?=$|[^\p{L}\p{N}])/u,
};

export const OCCASIONS = Object.keys(RULES);

function normalizedTitle(title) {
  return (title || "").normalize("NFKC").toLowerCase()
    .replace(/[يى]/g, "ی").replace(/ك/g, "ک").replace(/\p{M}/gu, "")
    .replace(/[‌‍\s-]+/g, " ").trim();
}

export function eventOccasions(event) {
  const titles = [event.title_fa, event.title_en].map(normalizedTitle);
  return OCCASIONS.filter((slug) => titles.some((title) => RULES[slug].test(title)));
}

function inSeason(slug, now) {
  if (slug === "christmas" || slug === "new-year") {
    const time = tehranClock(now);
    const month = time.getUTCMonth();
    const day = time.getUTCDate();
    const firstDay = slug === "christmas" ? 17 : 24;
    const lastDay = slug === "christmas" ? 3 : 7;
    return (month === 11 && day >= firstDay) || (month === 0 && day <= lastDay);
  }
  const { jm, jd } = jalaliOf(now);
  return (jm === 12 && jd >= 20) || (jm === 1 && jd <= 13);
}

export function occasionEvents(events, slug, now) {
  const timestamp = now.getTime();
  const coming = [];
  const past = [];
  for (const event of events) {
    if (!eventOccasions(event).includes(slug)) continue;
    const start = Date.parse(event.starts_at);
    const end = Date.parse(event.ends_at || event.starts_at);
    if (!Number.isFinite(end)) continue;
    if (end < timestamp) {
      if (end >= timestamp - 21 * DAY) past.push(event);
    } else {
      coming.push(event);
    }
  }
  coming.sort((a, b) => Date.parse(a.starts_at || a.ends_at) - Date.parse(b.starts_at || b.ends_at));
  past.sort((a, b) => Date.parse(b.ends_at || b.starts_at) - Date.parse(a.ends_at || a.starts_at));
  return {
    coming,
    past,
    featured: coming.some((event) => Date.parse(event.starts_at || event.ends_at) <= timestamp + 14 * DAY)
      || (past.length > 0 && inSeason(slug, now)),
  };
}

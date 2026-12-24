import assert from "node:assert/strict";
import { eventOccasions, occasionEvents } from "../app/js/occasions.js";

assert.deepEqual(eventOccasions({ title_fa: "ورکشاپ شمع‌سازی یلدایی" }), []);
assert.deepEqual(eventOccasions({ title_fa: "جشن شب‌چله" }), []);
assert.deepEqual(eventOccasions({ title_fa: "كارگاه كريسمسي" }), ["christmas"]);
assert.deepEqual(eventOccasions({ title_en: "X-mas and Nowruz" }), ["christmas", "nowruz"]);
assert.deepEqual(eventOccasions({ title_fa: "نمایشگاه آثار علی نوروزیان" }), []);
assert.deepEqual(eventOccasions({ title_fa: "جشن سال نوی‌ میلادی و کریسمس" }), ["christmas", "new-year"]);
assert.deepEqual(eventOccasions({ title_en: "New Year’s Eve in Tehran" }), ["new-year"]);
assert.deepEqual(eventOccasions({ title_fa: "جشن آغاز سال نو ایرانی" }), []);

const event = (title, start, end = start) => ({ title_fa: title, starts_at: start, ends_at: end });
const recent = event("کارگاه کریسمسی", "2026-12-19T18:00:00+03:30");
const upcoming = event("جشن کریسمس", "2026-12-25T20:00:00+03:30", "2026-12-25T23:59:00+03:30");
const older = event("جشن کریسمس", "2025-12-25T18:00:00+03:30");
const yalda = event("شب‌نشینی یلدا", "2026-12-23T20:00:00+03:30");
const mixed = [older, recent, upcoming, yalda];
const now = new Date("2026-12-21T18:30:00+03:30");
assert.deepEqual(occasionEvents(mixed, "christmas", now), { coming: [upcoming], past: [recent], featured: true });
assert.deepEqual(occasionEvents(mixed, "yalda", now), { coming: [], past: [], featured: false });
assert.equal(occasionEvents(mixed, "christmas", new Date("2027-01-05T18:30:00+03:30")).featured, false);
const newYear = event("جشن سال نو میلادی", "2027-01-01T11:00:00+03:30");
assert.deepEqual(occasionEvents([newYear], "new-year", now), { coming: [newYear], past: [], featured: true });
assert.equal(occasionEvents([newYear], "new-year", new Date("2027-01-07T18:30:00+03:30")).featured, true);
assert.equal(occasionEvents([newYear], "new-year", new Date("2027-01-08T18:30:00+03:30")).featured, false);
console.log("Occasion labels and event dates match expected collections");

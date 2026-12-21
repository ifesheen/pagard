import assert from "node:assert/strict";
import { eventOccasions, occasionEvents } from "../app/js/occasions.js";

assert.deepEqual(eventOccasions({ title_fa: "ورکشاپ شمع‌سازی یلدایی" }), ["yalda"]);
assert.deepEqual(eventOccasions({ title_fa: "جشن شب‌چله" }), ["yalda"]);
assert.deepEqual(eventOccasions({ title_fa: "كارگاه كريسمسي" }), ["christmas"]);
assert.deepEqual(eventOccasions({ title_en: "X-mas and Nowruz" }), ["christmas", "nowruz"]);
assert.deepEqual(eventOccasions({ title_fa: "نمایشگاه آثار علی نوروزیان" }), []);

const event = (title, start, end = start) => ({ title_fa: title, starts_at: start, ends_at: end });
const recent = event("نغمه یلدا", "2026-12-19T18:00:00+03:30");
const upcoming = event("شب‌نشینی یلدا", "2026-12-23T20:00:00+03:30", "2026-12-23T23:59:00+03:30");
const older = event("یلدا", "2025-12-21T18:00:00+03:30");
const mixed = [older, recent, upcoming];
const yalda = occasionEvents(mixed, "yalda", new Date("2026-12-21T18:30:00+03:30"));
assert.deepEqual(yalda, { coming: [upcoming], past: [recent], featured: true });
assert.equal(occasionEvents(mixed, "christmas", new Date("2026-12-25T18:30:00+03:30")).featured, false);
assert.equal(occasionEvents(mixed, "yalda", new Date("2026-12-28T18:30:00+03:30")).featured, false);
console.log("Occasion labels and event dates match expected collections");

// Cross-checks the browser port against the Python implementation over 12 years.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { toJalali, tehranWeekday } from "../app/js/jalali.js";

const py = execFileSync("python3", ["-c", `
import sys; sys.path.insert(0, "agent")
from datetime import date, timedelta
import jalali
d = date(2020, 1, 1)
out = []
while d < date(2032, 1, 1):
    out.append("%d-%d-%d=%d-%d-%d" % ((d.year, d.month, d.day) + jalali.date_to_jalali(d)))
    d += timedelta(days=1)
print("\\n".join(out))
`]).toString().trim().split("\n");

for (const line of py) {
  const [g, j] = line.split("=");
  const [gy, gm, gd] = g.split("-").map(Number);
  const r = toJalali(gy, gm, gd);
  assert.equal(`${r.jy}-${r.jm}-${r.jd}`, j, `mismatch on ${g}`);
}
assert.deepEqual(toJalali(2026, 10, 24), { jy: 1405, jm: 8, jd: 2 });
// 2026-10-23 21:00 UTC is already Saturday 00:30 in Tehran.
assert.equal(tehranWeekday(new Date("2026-10-23T21:00:00Z")), 0);
assert.equal(tehranWeekday(new Date("2026-10-23T20:00:00Z")), 6);
console.log(`jalali.js matches Python on ${py.length} days`);

A chip is a toggle filter. It shows the state of a filter and changes it with one tap.

**The consumer provides** a short label and `aria-pressed`. The "Open now" chip carries the coral dot.

- 36px high with a 44px hit area, radius `r-ctrl`, border `sep`, label 600 at 15px. On: `tint` fill, `on-tint` text, dot turns `on-tint`.
- Toggling plays a ring pulse (`pop`), disabled under reduced motion.
- A chip changes a value; a Tag only states one. Never make a Tag clickable.
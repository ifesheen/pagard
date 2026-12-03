A sheet holds a short, focused choice: filters and domain picking.

**The consumer provides** a title, the content, and a primary "show results" button.

- `role="dialog"` with `aria-labelledby`. When open, the page behind is `inert`; focus moves to the sheet; Escape closes and returns focus to the opener.
- Top corners `r-card`, grabber 40x5, spring slide-up (.42s), 220ms ease-in on close. Re-rendering while open does not replay the slide.
- Never stack sheets; never use one for a long flow (use a page).
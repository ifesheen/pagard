Tabs switch the domain of the week list. They replaced the pill segmented control in the Swiss restyle.

**The consumer provides** the items (slug and name), the active slug, and the list the tabs control (`aria-controls`).

- Each tab is 44px high, 13px label at 600; inactive `label-2`, active `label` with a 2px `tint` underline (inset shadow). The row has a 1px `sep` baseline and scrolls horizontally on a narrow phone.
- The underline slides on a spring when the active tab changes; with reduced motion it jumps.
- The tab text never changes weight on selection (the row would reflow).
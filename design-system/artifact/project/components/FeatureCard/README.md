The feature card leads the "Open now" carousel. It is a photo with text under it; there is no card container.

**The consumer provides** a 5:3 image with alt text (the poster's visible title), a title, a venue, and a status tag.

- Image radius `r-card`; text sits on `bg` with `space-12` above. Width min(78%, 320px) with scroll-snap; the next card peeks from the edge.
- Pressed: scale .97 on a spring plus opacity .7. Photos carry a small label ("sample photo", "neighbourhood photo") when they are not the event's own image.
- Never place text on the photo except the label pill (`media-scrim`, `on-media`).
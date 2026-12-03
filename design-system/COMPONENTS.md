# Pagard components (21)

Generated from `pagard.tokens.json` (component layer). Every value points to a semantic token, so Day/Night comes free. States for every control: default, pressed (opacity 0.6), disabled (opacity 0.4), focus (2 px `tint` ring). Press feedback is opacity, never scale.

## button
- `height`: {primitive.size.ctrl-h}
- `radius`: {primitive.radius.ctrl}
- `padding-x`: {primitive.space.20}
- `font`: {semantic.text.headline}
- `primary-bg`: {semantic.color.{theme}.tint}
- `primary-fg`: {semantic.color.{theme}.on-tint}
- `tinted-bg`: {semantic.color.{theme}.tint-soft}
- `tinted-fg`: {semantic.color.{theme}.tint}
- `outline-border`: {semantic.color.{theme}.label}
- `outline-fg`: {semantic.color.{theme}.label}
- `pressed-opacity`: 0.6
- `disabled-opacity`: 0.4

## icon-button
- `size`: {primitive.size.tap}
- `radius`: {primitive.radius.ctrl}
- `border`: {semantic.color.{theme}.sep}
- `icon`: {primitive.size.icon-sm}
- `fg`: {semantic.color.{theme}.tint}

## chip
- `height`: 36px
- `radius`: {primitive.radius.pill}
- `border`: {semantic.color.{theme}.sep}
- `fg`: {semantic.color.{theme}.label}
- `selected-bg`: {semantic.color.{theme}.fill}
- `dot`: {semantic.color.{theme}.coral}

## tab
- `font`: {semantic.text.label}
- `fg`: {semantic.color.{theme}.label-2}
- `active-fg`: {semantic.color.{theme}.label}
- `indicator`: {semantic.color.{theme}.tint}
- `indicator-height`: 2px
- `rail`: {semantic.color.{theme}.sep}

## tag
- `radius`: {primitive.radius.ctrl}
- `font`: {semantic.text.caption}
- `bg`: {semantic.color.{theme}.fill}
- `fg`: {semantic.color.{theme}.label-2}
- `good-bg`: {semantic.color.{theme}.tone-green-bg}
- `good-fg`: {semantic.color.{theme}.tone-green-fg}
- `warn-bg`: {semantic.color.{theme}.tone-amber-bg}
- `warn-fg`: {semantic.color.{theme}.tone-amber-fg}

## section-head
- `rule`: {semantic.color.{theme}.rule}
- `rule-width`: {primitive.size.hairline}
- `title`: {semantic.text.title-3}
- `count`: {semantic.color.{theme}.label-2}

## row
- `thumb`: {primitive.size.thumb}
- `thumb-radius`: {primitive.radius.md}
- `separator`: {semantic.color.{theme}.sep}
- `title`: {semantic.text.headline}
- `sub`: {semantic.color.{theme}.label-2}
- `chevron`: {semantic.color.{theme}.label-3}

## feature-card
- `radius`: {primitive.radius.card}
- `aspect`: 3 / 2
- `status-bg`: {semantic.color.{theme}.media-glass}

## tab-bar
- `bg`: {semantic.color.{theme}.bar}
- `border`: {semantic.color.{theme}.sep}
- `icon`: {primitive.size.icon-xl}
- `fg`: {semantic.color.{theme}.label-2}
- `active-fg`: {semantic.color.{theme}.tint}
- `badge`: {semantic.color.{theme}.coral}

## search-field
- `height`: {primitive.size.tap}
- `radius`: {primitive.radius.ctrl}
- `bg`: {semantic.color.{theme}.fill}
- `placeholder`: {semantic.color.{theme}.label-2}

## switch
- `width`: 51px
- `height`: 31px
- `off-bg`: color-mix(in srgb, {semantic.color.{theme}.label} 16%, transparent)
- `on-bg`: {semantic.color.{theme}.tone-green-fg}
- `knob`: {semantic.color.{theme}.on-media}

## sheet
- `radius`: {primitive.radius.card}
- `bg`: {semantic.color.{theme}.bg}
- `grabber`: {semantic.color.{theme}.label-3}
- `scrim`: {semantic.color.{theme}.media-scrim}

## toast
- `radius`: {primitive.radius.ctrl}
- `bg`: {semantic.color.{theme}.label}
- `fg`: {semantic.color.{theme}.bg}

## experience-tile
- `radius`: {primitive.radius.md}
- `tones`: ["blue", "coral", "amber", "green"]

## news-cover
- `radius`: {primitive.radius.card}
- `bg`: {semantic.color.{theme}.tint}
- `fg`: {semantic.color.{theme}.on-tint}
- `recap-bg`: {semantic.color.{theme}.label}
- `date`: {semantic.text.title-1}

## deadline-chip
- `soon-bg`: {semantic.color.{theme}.tone-amber-bg}
- `soon-fg`: {semantic.color.{theme}.tone-amber-fg}
- `ok-bg`: {semantic.color.{theme}.tone-green-bg}
- `ok-fg`: {semantic.color.{theme}.tone-green-fg}

## month-badge
- `width`: 64px
- `height`: {primitive.size.thumb}
- `radius`: {primitive.radius.md}
- `bg`: {semantic.color.{theme}.tint-soft}
- `fg`: {semantic.color.{theme}.tint}

## map-pin
- `size`: {primitive.size.icon-xs}
- `ring`: {primitive.color.ink.0}
- `hit-area`: {primitive.size.tap}
- `paper`: {primitive.color.map.paper}

## fact-row
- `label`: {semantic.text.caption}
- `label-fg`: {semantic.color.{theme}.label-2}
- `value`: {semantic.text.body}
- `separator`: {semantic.color.{theme}.sep}

## callout
- `radius`: {primitive.radius.card}
- `bg`: {semantic.color.{theme}.tint-soft}
- `icon`: {semantic.color.{theme}.tint}

## app-header
- `title`: {semantic.text.title-1}
- `accent`: {semantic.color.{theme}.tint}
- `date`: {semantic.color.{theme}.label-2}
- `actions`: {component.icon-button.size}

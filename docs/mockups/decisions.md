# docket mockups — decisions

**Approved:** 2026-12-11
**Style direction:** Focused — OLED only, blue accent, JetBrains Mono + Vazirmatn
**Coverage:** OLED only (Focused); desktop 1440×900 and mobile 390×844
**Visual direction:** one cohesive direction
**Screens:**

- 01 desktop board — default, project filter, show-settled off, FAB
- 02 desktop new issue dialog — shared editor
- 03 desktop edit dialog — shared editor, delete confirmation
- 04 desktop board — show settled on, mixed muted settled cards
- 05 desktop board — empty state for a project with no open issues
- 06 desktop board — project dropdown open, All + projects by open count
- 07 mobile board — default, single column, FAB
- 08 mobile new issue sheet — shared editor in a bottom sheet
- 09 mobile edit sheet — shared editor, delete action

**Shots:** `docs/mockups/shots/01-desktop-board.png` … `09-mobile-edit-sheet.png`
**Companion:** `docs/mockups/mockups.html`

## Approved UI decisions

- Creating an issue uses a floating add button (56px, bottom-right, primary
  fill) instead of an always-visible composer.
- Add and edit share one form; desktop shows a dialog, mobile a bottom sheet.
  Only the title and the primary action label change. Add shows the same State
  control, defaulting to Open.
- Cards carry three data points: issue text, project chip, and state. Open cards
  show no state chip; settled cards show a check + "Settled" chip and muted
  text. Text clamps at five lines with no expand.
- Cards offer one action: edit. Settling happens through the editor or an agent;
  there is no quick-settle control.
- Delete lives only in the editor, behind an inline confirmation.
- The toolbar holds the project dropdown and the show-settled switch; sorted
  newest first; relative timestamps in the card footer.
- Project dropdown: "All projects" first, then projects with issues ordered by
  open count. Zero-open projects remain selectable, so settling the last issue
  while filtered yields the empty state.
- Cards are clamp-with-no-expand feed cards, not grouped rows.
- Brand icon: Old Persian "da" glyph (black launcher tile with a white glyph;
  blue in-app tile with an ink glyph), replacing the list mark on 2026-12-12.
  The screenshots above predate it.

## Departures

- Five-line clamp replaces full body text on feed cards (approved choice).
- No card-level settle control, per the agent-driven settle flow.
- The FAB is a component outside the reference's control table; it is built
  from the primary fill, 56px, no shadow, with a visible focus ring.

---

# Settled cards and issue IDs — decisions

**Approved:** 2026-12-12
**Glass removed:** 2026-12-12 — the glass layer (drifting backdrop,
translucent header/cards/toolbar/menu/chips) was dropped at the user's request.
The settled-card treatment, issue IDs, in-flow toolbar and menu behaviour stay,
on opaque surfaces.
**Style direction:** Focused — OLED only, blue accent, JetBrains Mono + Vazirmatn
**Coverage:** desktop 1440×900 and mobile 390×844; the Android wrapper renders
the same web UI
**Screens:**

- 01 desktop board — settled hidden, IDs on open cards
- 02 desktop board — settled visible, mixed open/settled
- 03 desktop settled detail — settled-only view
- 04 desktop project menu — opaque over the board
- 05 desktop new issue dialog — opaque over the board
- 06 desktop empty state — opaque status panel
- 07 mobile board — mixed states
- 08 mobile edit sheet — opaque sheet over the board

**Shots:** `docs/mockups/shots/board/01-desktop-board-open.png` …
`08-mobile-edit-sheet.png`
**Companion:** `docs/mockups/board.html`

## Approved UI decisions

- Surfaces use the opaque OLED ladder: page `#000`, cards `surface-2`,
  menus `surface-3`, dialogs `surface-4`; no translucency, blur or tint layer.
- The top bar is 64px on mobile and 72px on desktop, taller than the house-style
  48/64 shell at the user's request to match Quill's top-bar scale.
- The toolbar holds the project dropdown and the show-settled switch. It sits
  in flow above the board and scrolls away with the page; it is not sticky and
  never overlays cards. The project menu opens below it.
- Every card shows its numerical ID as `#id` at the leading edge of the footer
  in 12px tabular numerals, before the project chip.
- Settled cards carry no top chip. They are recessed (surface-1, dimmer border,
  no lift), use muted text, add a footer divider, and end with a green check +
  "Settled" status chip before the edit action. Green is the completion status
  colour, not a second accent.
- Card footer order: issue ID, project chip, relative time, then the trailing
  status and edit action. Footers wrap rather than truncate the status.

## Departures

- The top bar is taller than the house-style 48/64 shell, at the user's
  request, to match Quill's top-bar scale.

---
version: "1.0"
name: "Brigade Brutalist"
description: "Brutalist product UI for Brigade: dense manager dashboard (Next.js + shadcn/ui) and worker app (Expo + React Native Reusables). Raw structure, hard borders, monospace, pure primaries used sparingly."
colors:
  light:
    background: "#FFFFFF"
    foreground: "#111111"
    border: "#111111"
    muted: "#EBEBEB"
    muted-foreground: "#595959"
    rule: "#808080" # decorative lines only, never text
    primary: "#111111"
    primary-foreground: "#FFFFFF"
    accent: "#111111" # hover/active = inversion
    accent-foreground: "#FFFFFF"
    link: "#0000FF"
    ring: "#5555FF" # lighter than link so focus shows on the off-black nav bar
    destructive: "#CC0000"
    destructive-foreground: "#FFFFFF"
    warning: "#FFFF00" # fill only, never text
    warning-foreground: "#111111"
    chart-1: "#FFFFFF"
    chart-2: "#D9D9D9"
    chart-3: "#A6A6A6"
    chart-4: "#595959"
    chart-5: "#111111"
  dark:
    background: "#111111"
    foreground: "#FFFFFF"
    border: "#FFFFFF"
    muted: "#262626"
    muted-foreground: "#A6A6A6"
    rule: "#808080"
    primary: "#FFFFFF"
    primary-foreground: "#111111"
    accent: "#FFFFFF"
    accent-foreground: "#111111"
    link: "#7A7AFF"
    ring: "#7A7AFF"
    destructive: "#FF5C5C"
    destructive-foreground: "#111111"
    warning: "#FFFF00"
    warning-foreground: "#111111"
    chart-1: "#111111"
    chart-2: "#595959"
    chart-3: "#A6A6A6"
    chart-4: "#D9D9D9"
    chart-5: "#FFFFFF"
typography:
  fontFamily: "IBM Plex Mono"
  h1: { fontSize: 2.25rem, fontWeight: 700, lineHeight: 1.1, textTransform: uppercase }
  h2: { fontSize: 1.5rem, fontWeight: 700, lineHeight: 1.2, textTransform: uppercase }
  h3: { fontSize: 1.125rem, fontWeight: 700, lineHeight: 1.3, textTransform: uppercase }
  body-md: { fontSize: 1rem, fontWeight: 400, lineHeight: 1.5 }
  label: { fontSize: 0.875rem, fontWeight: 500, letterSpacing: 0.04em, textTransform: uppercase }
  small: { fontSize: 0.875rem, fontWeight: 400, lineHeight: 1.4 }
rounded:
  radius: 0
spacing:
  unit: 8px
  half: 4px
borders:
  component: 2px
  grid: 1px
shadows:
  overlay: "4px 4px 0 {colors.border}"
motion:
  colorTransition: "0-100ms linear"
  press: "translate(1px, 1px), overlay shadow removed"
sizes:
  control-web: 36px
  target-min-web: 24px
  target-min-mobile: 44pt
  content-max-web: 1280px
  gutter-web: 24px # 16px below 768px
components:
  button-primary:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.primary-foreground}"
    border: "2px solid {colors.border}"
    hover: inverted (background ↔ foreground)
  button-outline:
    backgroundColor: "{colors.background}"
    textColor: "{colors.foreground}"
    border: "2px solid {colors.border}"
    hover: "{colors.accent} fill"
  button-destructive:
    backgroundColor: "{colors.destructive}"
    textColor: "{colors.destructive-foreground}"
    border: "2px solid {colors.border}"
---

# Brigade design system

Brigade is a dense scheduling tool, not a landing page. We take the honest parts of web brutalism (visible structure, hard borders, system-like monospace, raw primaries) and drop what hurts a working tool (deliberate misalignment, decorative motion, low-contrast colours).

This file is the **source of truth** for visual decisions. Tokens in code must match it. Vocabulary follows [`GLOSSARY.md`](GLOSSARY.md).

- **Density:** 7/10, compact. **Variance:** low. **Motion:** near zero.
- **Keywords:** raw, utilitarian, monospaced, stark contrast, exposed grid, square.
- **Light and dark:** both, full. Dark mode only redefines tokens.

## Stack

|            | Web (`apps/web`)                                                         | Mobile (`apps/mobile`)                                                         |
| ---------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------ |
| Components | shadcn/ui (Radix), copied into `src/components/ui/` (planned, see below) | React Native Reusables (shadcn port)                                           |
| Styling    | Tailwind v4, CSS variables                                               | Uniwind (Tailwind v4) if it runs in Expo Go on SDK 58; otherwise NativeWind v4 |
| Font       | IBM Plex Mono via `next/font`                                            | IBM Plex Mono via `expo-font`                                                  |
| Icons      | `lucide-react`                                                           | `lucide-react-native`                                                          |

**Tokens** live in `packages/design-tokens` (`tokens.css` with `:root` and `.dark`, plus `tokens.ts` for places that can't read CSS such as the React Navigation theme and `StatusBar`). The package is created by the first UI slice that needs it, not before. If web and mobile turn out to need incompatible variable formats, each app keeps its own copy and these values stay the reference.

**When shadcn/ui comes in:** not installed yet. Current components are hand-written with Tailwind and the semantic tokens, which already use shadcn's names (`bg-background`, `text-muted-foreground`…). shadcn is added by the first web slice that needs an interactive primitive that is hard to make accessible by hand (`Dialog`, `DropdownMenu`, `Select`, `Popover`), so Radix handles focus, keyboard and ARIA. Simple markup (tables, headers, alerts) stays hand-written.

**Tooling:** the official shadcn MCP (`npx shadcn@latest mcp`) is added to `.mcp.json` in the first web slice, once `components.json` exists. No community MCPs.

### Open risks (check at scaffold time)

- Uniwind in Expo Go on SDK 58 is unverified. Fallback: NativeWind v4.
- React Native Reusables in Expo Go on SDK 58 is unverified. Fallback: `StyleSheet.create` + `src/lib/theme.ts` with a small hand-built set mirroring shadcn names and variants (`Button` `default|outline|destructive`, `Card`, `Badge`).

## Colours

The spec's pure primaries, corrected so every text pair passes WCAG AA.

| Token                   | Light     | Dark      | Use                                                            |
| ----------------------- | --------- | --------- | -------------------------------------------------------------- |
| `background`            | `#FFFFFF` | `#111111` | Page and card surface                                          |
| `foreground` / `border` | `#111111` | `#FFFFFF` | Text, all borders, offset shadow. Never `#000`                 |
| `muted`                 | `#EBEBEB` | `#262626` | Table header, disabled fill, hatch base                        |
| `muted-foreground`      | `#595959` | `#A6A6A6` | Secondary text                                                 |
| `rule`                  | `#808080` | `#808080` | Decorative lines only. **Never text** (fails AA)               |
| `link`                  | `#0000FF` | `#7A7AFF` | Links. Only `link` and `ring` are blue                         |
| `ring`                  | `#5555FF` | `#7A7AFF` | Focus. ≥3:1 on `background` and on the `primary` nav bar       |
| `destructive`           | `#CC0000` | `#FF5C5C` | Errors and destructive actions only                            |
| `warning`               | `#FFFF00` | `#FFFF00` | Fill only, always with `#111111` text. Shortfall and attention |

Meaning is fixed: **blue = interactive, red = error/destructive, yellow = attention/shortfall.** Active and selected states use **inversion** (foreground fill, background text), never a colour.

Pure primaries break the usual "cap saturation" advice on purpose; that is the style. We limit them by **where** they appear, not by toning them down.

## Typography

IBM Plex Mono everywhere (400, 500, 600, 700). It has tabular figures, so numbers in the schedule and heatmap line up.

| Style | Size       | Weight | Notes                                                                 |
| ----- | ---------- | ------ | --------------------------------------------------------------------- |
| H1    | 2.25rem    | 700    | Uppercase. One per screen                                             |
| H2    | 1.5rem     | 700    | Uppercase                                                             |
| H3    | 1.125rem   | 700    | Uppercase                                                             |
| Body  | 1rem / 1.5 | 400    | Max 72ch per line in prose                                            |
| Label | 0.875rem   | 500    | Uppercase, `letter-spacing: 0.04em`. Form labels, table headers, tabs |
| Small | 0.875rem   | 400    | Metadata, helper text                                                 |

A group title inside a section (e.g. a Station under "Staff members") is an `<h3>` styled as Label + bold, not as H3. Section titles already use the H3 size, so a real H3 would read at the same level as its parent.

On mobile, use the same scale in points (1rem = 16pt) and respect the OS font scale.

## Layout and spacing

- Base unit 8px, half-step 4px. Use the spacing scale only.
- Web: content max-width 1280px, centred, 24px side gutter (16px below 768px). Multi-column layouts collapse below 768px.
- Mobile: 16pt screen padding.
- **Visible grid:** tables and grids show their 1px cell lines. **No deliberate misalignment**: columns must line up for scanning.
- Wide content (the schedule table) scrolls horizontally **inside its own container**. The page never scrolls sideways.
- Use `min-h-[100dvh]`, never `h-screen`.
- z-index: base 0 / sticky 100 / overlay 200 / modal 300 / toast 500.

## Shape, borders, elevation

- `--radius: 0`. **No exceptions**: switch, radio, checkbox, avatar and badge are square too. Avatars are squares with initials.
- Components (button, input, select, card, dialog, badge): **2px** solid `border`.
- Inner table and grid lines: **1px** solid `border`.
- **No blurred shadows anywhere.** Floating layers (popover, dropdown, dialog, toast, sheet) get a hard offset shadow `4px 4px 0 var(--border)`, no blur.
- Depth comes from borders and inversion, not from shadow or tone.

## Motion

"The page loads and it's done."

- No entry animations, no staggered lists, no page transitions. Overlays appear and disappear instantly.
- Colour changes on hover/focus: instant or ≤100ms linear.
- Press: buttons move `translate(1px, 1px)` and lose any offset shadow while pressed.
- Loading: **skeletons are static hatched blocks** (diagonal `rule` lines on `muted`) matching the final layout, with `aria-busy` on the container. No shimmer, no circular spinners.
- `prefers-reduced-motion` (web) and Reduce Motion (mobile, `AccessibilityInfo`) remove the press translate too.

## Sizes and targets

|                      | Web          | Mobile  |
| -------------------- | ------------ | ------- |
| Control height       | 36px (`h-9`) | 44pt    |
| Minimum touch target | 24×24px      | 44×44pt |
| Icon size            | 16px         | 20pt    |
| Icon stroke          | 2            | 2       |

## Components

### Buttons

- **Primary (`default`):** `primary` fill, `primary-foreground` text, 2px border, weight 600, uppercase label. Hover: inverts to `background` fill with `foreground` text.
- **Outline:** `background` fill, `foreground` text, 2px border. Hover: `accent` fill (inversion).
- **Ghost:** no border. Hover: `accent` fill.
- **Destructive:** `destructive` fill, `destructive-foreground` text, 2px border.
- **Link:** `link` colour, underlined, always.
- Icon-only buttons need `aria-label` (web) / `accessibilityLabel` (mobile).
- No glows, no gradients.

### Inputs and forms

- Label **above** the input (Label style). No floating labels, no placeholder-as-label.
- 2px `border`, `background` fill.
- Focus: 2px `ring` outline with 2px offset. Never remove focus without this replacement. The ring clears 3:1 (WCAG 1.4.11) on both surfaces it can sit on: light `#5555FF` is 5.09:1 on `#FFFFFF` and 3.71:1 on the `#111111` nav bar; dark `#7A7AFF` is 5.44:1 on `#111111` and 3.47:1 on the `#FFFFFF` nav bar.
- Error: text **below** the input in `destructive`, with `aria-describedby` / `aria-invalid`. The border turns `destructive` too.

### Cards

`background` fill, 2px `border`, no shadow, no radius. Card title uses H3.

### Navigation

- **Web:** horizontal top bar, `primary` (off-black) fill, `primary-foreground` text, Label style. Active item is inverted (`background` block, `foreground` text) and has `aria-current="page"`. Restaurant name and the demo user switcher sit on the right.
- **Mobile:** bottom tabs (Availability, My assignments) with icon **and** label always visible. Active tab is inverted the same way.

### Empty states

A Lucide icon, one line saying what is missing, and one action button. No illustrations.

### Toasts and alerts

Square, 2px border, offset shadow. Errors use a `destructive` left bar of 8px plus icon and text; `role="alert"`. Status messages use `role="status"`.

## Domain components

Colour never carries meaning alone. Every state also has text, an icon or a number.

### Availability (preferred / available / unavailable)

Monochrome, so it reads the same in dark mode.

| State       | Fill                                                           | Icon    | Label       |
| ----------- | -------------------------------------------------------------- | ------- | ----------- |
| Preferred   | Solid `foreground`, inverted text                              | `Star`  | Preferred   |
| Available   | `background`, 2px `border`                                     | `Check` | Available   |
| Unavailable | Diagonal hatch in `rule` over `muted`, `muted-foreground` text | `X`     | Unavailable |

On mobile the selector is a square segmented control with the three options, each ≥44pt.

### Shortfall

`warning` fill (yellow), `warning-foreground` text, `TriangleAlert` icon and the explicit number with the station, e.g. `−2 FLOOR`. Shortfall is a domain warning, not a system error: it is never red.

### Demand heatmap

Weekday × hour grid using the `chart-1…5` greyscale ramp (white → off-black in light; reversed in dark). Text switches to `background` colour on steps 4–5 in light and 3–5 in dark (dark step 3: `#111111` on `#A6A6A6` is 7.76:1; `#FFFFFF` would be 2.43:1). **Every cell shows its number.** A legend shows the steps with their ranges: up to five; a step no whole number falls in is left out (when peak demand is under 5). No blue ramp, so it never competes with links and focus.

### Schedule (web, manager)

A table: columns Monday → Sunday; rows are shift × station (Lunch · Kitchen, Lunch · Floor, Dinner · Kitchen, Dinner · Floor). Each cell lists the assigned staff members and an `assigned/need` count; a cell with shortfall shows the shortfall badge. Sticky header row, 1px cell lines, horizontal scroll inside its container. The UI renders what the API returns; it never computes coverage.

### My assignments (mobile, worker)

No grid. A list grouped by day (H3 day heading), each row shows shift, hours and station. Only the worker's own assignments. Pull-to-refresh.

## Adding a shadcn / Reusables component: the brutalist pass

Every component added to `ui/` gets this pass in the same commit:

1. Replace every `rounded-*` (including `rounded-full`) with `rounded-none`.
2. Remove every `shadow-*`. Overlays (popover, dropdown, dialog, toast, sheet) get the offset shadow instead.
3. Borders become 2px `border` (1px only for inner grid/table lines).
4. Focus uses the 2px `ring` with 2px offset; remove soft `ring/50`-style halos.
5. Remove entry/exit animations (`animate-in`, `fade-*`, `zoom-*`, `slide-*`) and `transition-all`; keep at most a ≤100ms colour transition.
6. No literal colours, sizes or radii: tokens only.

## Copy

- English, using `GLOSSARY.md` terms exactly: Staff member, Station, Slot, Shift, Availability, Shortfall, Demand.
- Headings and section labels uppercase (via CSS / style, not typed in caps, so screen readers read words normally).
- Short and imperative: "Generate schedule", not "Let's create your perfect schedule".
- No emoji. No clichés ("Elevate", "Seamless", "Unleash", "Next-gen"). No lorem ipsum in demos; use seeded data.

## Do / Don't

- Do: visible grid, hard 2px borders, square everything, monospace, inversion for active state, numbers always visible.
- Do: one meaning per colour (blue interactive, red error, yellow attention).
- Don't: `#000`, blurred shadows, radius, gradients, glows, entry animations, shimmer, spinners.
- Don't: grey `#808080` text, yellow text, blue for anything that isn't interactive.
- Don't: deliberate misalignment, colour-only state, page-level horizontal scroll.

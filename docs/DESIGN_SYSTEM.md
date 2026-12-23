# TalentOrbit — Design System

TalentOrbit has a completely original, calm, modern SaaS visual identity designed independently from the reference repository.

---

## Brand Identity
- **Logo:** Minimal geometric SVG combining a focused central node, an orbital trajectory, and a teal milestone marker (`frontend/src/components/common/Logo.jsx`, `frontend/public/favicon.svg`).
- **Wordmark:** `Talent` + primary-colored `Orbit` in **Plus Jakarta Sans** bold.
- **Tagline:** *Personalized Growth & Career Intelligence* (used selectively).

---

## Color Tokens (`frontend/src/index.css`)

| Token | Light Mode | Dark Mode | Purpose |
|---|---|---|---|
| `--to-bg` | `#F8FAFC` | `#0B1120` | Page background |
| `--to-surface` | `#FFFFFF` | `#111827` | Card, sidebar, header surfaces |
| `--to-surface-elevated` | `#F1F5F9` | `#1E293B` | Hover/muted surfaces |
| `--to-text` | `#111827` | `#F8FAFC` | Primary text |
| `--to-text-muted` | `#64748B` | `#CBD5E1` | Secondary text |
| `--to-border` | `#E2E8F0` | `#334155` | Hairline borders |
| `--to-primary` | `#4F46E5` | `#6366F1` | Primary brand action |
| `--to-primary-hover` | `#4338CA` | `#818CF8` | Primary hover |
| `--to-secondary` | `#7C3AED` | `#A78BFA` | Secondary highlight |
| `--to-accent` | `#0D9488` | `#2DD4BF` | Accent / verified badge |
| `--to-success` | `#059669` | `#34D399` | Success feedback |
| `--to-warning` | `#D97706` | `#FBBF24` | Warning feedback |
| `--to-error` | `#DC2626` | `#F87171` | Error feedback |

---

## Typography
- **Headings & Brand:** `Plus Jakarta Sans` (bundled locally via `@fontsource/plus-jakarta-sans`).
- **Body, Forms & Controls:** `Inter` (bundled locally via `@fontsource/inter`).
- System font fallbacks configured for both stacks.

---

## Spacing, Shape & Motion
- 4px / 8px spacing rhythm; desktop sidebar `252px` (`72px` collapsed).
- Cards `16px` radius, inputs `10px`, buttons `min-h-11` for comfortable touch targets.
- Lightweight CSS transitions (`150ms–250ms`). Full `prefers-reduced-motion` support pauses orbital animations and smooth scrolling.
- Inline anti-flash theme script in `frontend/index.html` applies `.dark` before React mounts.

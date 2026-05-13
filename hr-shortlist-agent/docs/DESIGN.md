# TalentIQ — Design System Reference

> Generated from Google Stitch MCP screen designs. All Streamlit UI styling must reference these tokens.

## Color Palette

| Token             | Hex       | Usage                                        |
| ----------------- | --------- | -------------------------------------------- |
| `--bg-primary`    | `#0F1117` | App background, Level 0                      |
| `--bg-surface`    | `#1A1D27` | Card surfaces, Level 1                       |
| `--bg-elevated`   | `#242835` | Modals/Popovers, Level 2                     |
| `--bg-zebra`      | `#141720` | Alternating table row shade                  |
| `--accent`        | `#6366F1` | Primary buttons, active navigation, accents  |
| `--accent-hover`  | `#4F46E5` | Button hover state                           |
| `--text-primary`  | `#E2E8F0` | Headings, primary body text                  |
| `--text-secondary`| `#94A3B8` | Labels, metadata, secondary info             |
| `--border`        | `#2D313E` | Card borders, dividers                       |
| `--border-focus`  | `#6366F1` | Input focus border (no glow)                 |
| `--success`       | `#22C55E` | Shortlisted status, positive trends          |
| `--warning`       | `#F59E0B` | Review/Hold status                           |
| `--danger`        | `#EF4444` | Rejected status                              |
| `--gold`          | `#EAB308` | Rank #1 accent                               |
| `--silver`        | `#94A3B8` | Rank #2 accent                               |
| `--bronze`        | `#B47A3C` | Rank #3 accent                               |

## Typography

| Style        | Font Family     | Size  | Weight | Line Height | Letter Spacing |
| ------------ | --------------- | ----- | ------ | ----------- | -------------- |
| Display LG   | Inter           | 32px  | 700    | 40px        | -0.02em        |
| Headline MD  | Inter           | 24px  | 600    | 32px        | -0.01em        |
| Title SM     | Inter           | 18px  | 600    | 24px        | —              |
| Body MD      | Inter           | 14px  | 400    | 20px        | —              |
| Body SM      | Inter           | 13px  | 400    | 18px        | —              |
| Label Caps   | Inter           | 11px  | 600    | 16px        | 0.05em         |
| Data Mono    | JetBrains Mono  | 13px  | 450    | 18px        | —              |

## Spacing Scale

| Token          | Value  |
| -------------- | ------ |
| `xs`           | 4px    |
| `sm`           | 8px    |
| `md`           | 16px   |
| `lg`           | 24px   |
| `xl`           | 32px   |
| `gutter`       | 16px   |
| `container-max`| 1440px |

## Border Radius

| Token     | Value    |
| --------- | -------- |
| `sm`      | 2px      |
| `default` | 4px      |
| `md`      | 6px      |
| `lg`      | 8px      |
| `xl`      | 12px     |
| `full`    | 9999px   |

## Elevation (Tonal Layering)

- **Level 0 (Background):** `#0F1117`
- **Level 1 (Cards):** `#1A1D27`
- **Level 2 (Modals):** `#242835` + 1px `#373B4D` border
- No drop shadows on buttons; state changes via colour shift.

## Component Rules

- **Primary Button:** `#6366F1` bg, white text, 4px radius
- **Secondary Button:** transparent bg, `#2D313E` border
- **Active Nav Pill:** `#6366F1` bg, white text, `999px` radius
- **Status Badges:**
  - Shortlisted → `rgba(34,197,94,0.2)` bg + `#22C55E` text
  - Review → `rgba(245,158,11,0.2)` bg + `#F59E0B` text
  - Rejected → `rgba(148,163,184,0.2)` bg + `#94A3B8` text
- **Inputs:** `#0F1117` bg, `#2D313E` border → `#6366F1` on focus
- **Table Headers:** `#141720` bg, `label-caps` typography
- **Zebra Rows:** alternate `#1A1D27` / `#141720`

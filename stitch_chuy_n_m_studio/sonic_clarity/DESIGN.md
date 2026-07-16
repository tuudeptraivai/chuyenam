---
name: Sonic Clarity
colors:
  surface: '#131313'
  surface-dim: '#131313'
  surface-bright: '#393939'
  surface-container-lowest: '#0e0e0e'
  surface-container-low: '#1c1b1b'
  surface-container: '#201f1f'
  surface-container-high: '#2a2a2a'
  surface-container-highest: '#353534'
  on-surface: '#e5e2e1'
  on-surface-variant: '#d4c5ab'
  inverse-surface: '#e5e2e1'
  inverse-on-surface: '#313030'
  outline: '#9c8f78'
  outline-variant: '#504532'
  surface-tint: '#fbbc00'
  primary: '#ffe2ab'
  on-primary: '#402d00'
  primary-container: '#ffbf00'
  on-primary-container: '#6d5000'
  inverse-primary: '#795900'
  secondary: '#c8c6c5'
  on-secondary: '#303030'
  secondary-container: '#474746'
  on-secondary-container: '#b7b5b4'
  tertiary: '#e7e5e4'
  on-tertiary: '#303030'
  tertiary-container: '#cbc9c9'
  on-tertiary-container: '#555454'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#ffdfa0'
  primary-fixed-dim: '#fbbc00'
  on-primary-fixed: '#261a00'
  on-primary-fixed-variant: '#5c4300'
  secondary-fixed: '#e5e2e1'
  secondary-fixed-dim: '#c8c6c5'
  on-secondary-fixed: '#1b1b1c'
  on-secondary-fixed-variant: '#474746'
  tertiary-fixed: '#e4e2e1'
  tertiary-fixed-dim: '#c8c6c6'
  on-tertiary-fixed: '#1b1c1c'
  on-tertiary-fixed-variant: '#474747'
  background: '#131313'
  on-background: '#e5e2e1'
  surface-variant: '#353534'
typography:
  display:
    fontFamily: Be Vietnam Pro
    fontSize: 48px
    fontWeight: '700'
    lineHeight: '1.2'
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Be Vietnam Pro
    fontSize: 32px
    fontWeight: '600'
    lineHeight: '1.3'
  headline-lg-mobile:
    fontFamily: Be Vietnam Pro
    fontSize: 24px
    fontWeight: '600'
    lineHeight: '1.3'
  headline-md:
    fontFamily: Be Vietnam Pro
    fontSize: 20px
    fontWeight: '600'
    lineHeight: '1.4'
  body-lg:
    fontFamily: Inter
    fontSize: 18px
    fontWeight: '400'
    lineHeight: '1.6'
  body-md:
    fontFamily: Inter
    fontSize: 16px
    fontWeight: '400'
    lineHeight: '1.6'
  label-md:
    fontFamily: Inter
    fontSize: 14px
    fontWeight: '500'
    lineHeight: '1'
    letterSpacing: 0.01em
  label-sm:
    fontFamily: Inter
    fontSize: 12px
    fontWeight: '600'
    lineHeight: '1'
    letterSpacing: 0.05em
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 4px
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 40px
  container-max: 1280px
  gutter: 20px
---

## Brand & Style

This design system is engineered for a professional audio-utility context, specifically optimized for Vietnamese text-to-speech workflows. The aesthetic is "Studio Dark"—inspired by high-end digital audio workstations (DAWs) and modern developer tools. It balances technical precision with a warm, human-centric focus.

The personality is focused, calm, and reliable. By utilizing a deep charcoal foundation paired with a singular amber highlight, the interface recedes to let the user’s content and the auditory output take center stage. The style leverages **Corporate Modern** principles with a hint of **Minimalism**, prioritizing legibility, high-contrast functional elements, and a lack of visual clutter to reduce cognitive load during long editing sessions.

## Colors

The palette is strictly functional, designed for high-endurance dark mode usage. 

- **Primary (#FFBF00):** A warm, energetic amber reserved for high-priority actions, playheads, and active states. It provides excellent contrast against the dark background.
- **Backgrounds:** The base layer is `#121212`. Raised surfaces like cards and sidebars use `#1E1E1E` to create a logical hierarchy of depth without relying on shadows.
- **Borders/Outlines:** `#2E2E2E` is used for all structural containment. This subtle separation maintains a clean, "blueprint" feel.
- **Typography:** Pure white is used for headings to maximize clarity, while secondary text uses a muted zinc grey to establish a clear information hierarchy.

## Typography

This design system utilizes two sans-serif faces to handle the complexities of Vietnamese diacritics while maintaining a professional look.

- **Be Vietnam Pro:** Used for headlines and display text. It is specifically designed for the Vietnamese language, ensuring that stacked diacritics do not collide and remain perfectly legible even at bold weights.
- **Inter:** Used for all body copy, inputs, and labels. Its systematic, neutral nature provides a "tool-like" feel that excels in data-heavy environments.

For professional audio contexts, maintain generous line-height (1.6) for body text to ensure text-to-speech scripts are easy to read and edit. Use the `label-sm` style for technical metadata like timestamps, file sizes, and bitrates.

## Layout & Spacing

The layout follows a **Fluid Grid** model based on an 8px rhythm. For the desktop experience, the application should utilize a sidebar-main layout typical of productivity tools.

- **Columns:** 12-column grid for the main content area.
- **Margins:** 24px (lg) on desktop, 16px (md) on mobile.
- **Internal Spacing:** Use `md` (16px) for padding inside cards and input groups.
- **Audio Timeline:** The waveform/scrubber section should span the full width of its container, utilizing a fixed height of 120px to 200px to remain the focal point of the interface.

## Elevation & Depth

This design system abandons traditional soft shadows in favor of **Tonal Layers** and **Low-Contrast Outlines**. Depth is communicated through color luminance:

1.  **Level 0 (Floor):** `#121212` - Used for the main app background.
2.  **Level 1 (Surface):** `#1E1E1E` - Used for cards, sidebars, and navigation headers. All level 1 surfaces must have a 1px solid border of `#2E2E2E`.
3.  **Level 2 (Interaction):** `#2E2E2E` - Used for hover states on list items and secondary button backgrounds.

When an element needs to "pop" (like a modal), use a slightly brighter border (`#3E3E3E`) rather than a shadow to maintain the crisp, professional aesthetic.

## Shapes

The shape language is modern and approachable without feeling "bubbly." A consistent **12px (0.75rem)** radius is the standard for most containers.

- **Standard Containers:** Cards, text areas, and modals use 12px corners.
- **Buttons & Inputs:** Use 8px (0.5rem) to provide a slightly sharper, more precise appearance compared to larger containers.
- **Play/Pause Controls:** Circular (pill-shaped) roundedness for the main playback controls to differentiate them from functional inputs.

## Components

### Buttons
- **Primary:** Background `#FFBF00`, Text `#121212`. Bold weight. Used for "Generate Audio" or "Export."
- **Secondary/Outline:** Background transparent, Border 1px `#2E2E2E`, Text `#FFFFFF`.
- **Ghost:** Background transparent, Text `#A1A1AA`. Becomes white on hover.

### Input Fields
- **Text Areas:** Background `#1E1E1E`, Border 1px `#2E2E2E`. Text color white. Active state should change border color to `#FFBF00`.
- **Labels:** Use `label-sm` in zinc grey, positioned 8px above the input.

### Audio Specifics
- **Waveform:** Rendered in `#A1A1AA` with the "played" portion highlighted in `#FFBF00`.
- **Scrubber/Playhead:** A 2px vertical line in `#FFBF00` with a small circular handle at the top.
- **Voice Selection Chips:** Surface `#1E1E1E` with a 1px border. When selected, the border becomes `#FFBF00` and a small amber dot appears next to the voice name.

### Cards
- Used for saved snippets or history items. Features a 1px `#2E2E2E` border. Hovering on a card should brighten the border to `#3E3E3E`.
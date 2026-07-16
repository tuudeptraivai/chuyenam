---
name: Resonant Noir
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
  secondary: '#ffb59c'
  on-secondary: '#5c1a00'
  secondary-container: '#8e2c01'
  on-secondary-container: '#ffaa8d'
  tertiary: '#b4efff'
  on-tertiary: '#003640'
  tertiary-container: '#04dcff'
  on-tertiary-container: '#005d6d'
  error: '#ffb4ab'
  on-error: '#690005'
  error-container: '#93000a'
  on-error-container: '#ffdad6'
  primary-fixed: '#ffdfa0'
  primary-fixed-dim: '#fbbc00'
  on-primary-fixed: '#261a00'
  on-primary-fixed-variant: '#5c4300'
  secondary-fixed: '#ffdbcf'
  secondary-fixed-dim: '#ffb59c'
  on-secondary-fixed: '#380c00'
  on-secondary-fixed-variant: '#822800'
  tertiary-fixed: '#aaedff'
  tertiary-fixed-dim: '#00d9fc'
  on-tertiary-fixed: '#001f26'
  on-tertiary-fixed-variant: '#004e5c'
  background: '#131313'
  on-background: '#e5e2e1'
  surface-variant: '#353534'
typography:
  display-lg:
    fontFamily: Be Vietnam Pro
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 56px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Be Vietnam Pro
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 40px
  headline-lg-mobile:
    fontFamily: Be Vietnam Pro
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 32px
  title-md:
    fontFamily: Be Vietnam Pro
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
  body-lg:
    fontFamily: Be Vietnam Pro
    fontSize: 16px
    fontWeight: '400'
    lineHeight: 26px
  body-sm:
    fontFamily: Be Vietnam Pro
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
  label-md:
    fontFamily: Be Vietnam Pro
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: 0.05em
  caption:
    fontFamily: Be Vietnam Pro
    fontSize: 11px
    fontWeight: '400'
    lineHeight: 14px
rounded:
  sm: 0.25rem
  DEFAULT: 0.5rem
  md: 0.75rem
  lg: 1rem
  xl: 1.5rem
  full: 9999px
spacing:
  base: 8px
  xs: 4px
  sm: 12px
  md: 24px
  lg: 40px
  xl: 64px
  gutter: 24px
  margin-mobile: 16px
  container-max: 1280px
---

## Brand & Style

This design system is built for a high-performance audio synthesis environment. The brand personality is professional, precise, and sophisticated, aiming to evoke a sense of focused creativity and technical reliability for Vietnamese content creators.

The aesthetic follows a **Corporate Modern** approach with **Minimalist** leanings. By utilizing a dark-mode-first interface, the system reduces eye strain during long editing sessions and allows the vibrant primary accents to guide the user's attention toward critical "Generate" and "Play" actions. The style avoids superfluous decoration, opting instead for structural integrity through subtle borders and deliberate whitespace, creating a "pro-tool" atmosphere that feels both premium and accessible.

## Colors

The palette is anchored in a deep charcoal environment to provide maximum contrast for audio waveforms and synthesis controls. 

- **Primary (#FFBF00):** Used for the main "Convert" or "Export" actions and active states.
- **Secondary (#FF7F50):** Used for highlighting specific text segments or secondary interactive nodes.
- **Neutral/Background (#121212):** The base canvas for the entire application.
- **Surface (#1E1E1E):** Used for cards, sidebars, and floating panels to create subtle depth.
- **Functional:** A muted red is reserved strictly for error states (e.g., synthesis failure) to maintain the interface's calm demeanor.

## Typography

**Be Vietnam Pro** is the core typeface for this design system. It was selected specifically for its exceptional engineering regarding Vietnamese diacritics, ensuring that stacked accents remain legible even at small sizes.

The hierarchy is structured to support long-form text entry and technical parameter adjustment.
- **Headlines:** Use Bold or SemiBold weights to anchor page sections.
- **Body Text:** Optimized for reading scripts; line heights are generous (1.6x) to prevent diacritic clashing.
- **Labels & Captions:** Used for technical metadata (bitrate, voice model names, character counts). Use Medium weights for labels to ensure visibility against the dark background.

## Layout & Spacing

The design system utilizes a **Fluid Grid** model based on an 8px rhythmic scale. 

- **Desktop:** A 12-column grid with 24px gutters. The layout typically features a fixed-width left sidebar for voice selection and a fluid central "Editor" area for text input.
- **Mobile:** A single-column flow with 16px side margins. Complex audio controls should be housed in bottom sheets to maximize the vertical space for text input.
- **Spacing Philosophy:** Use `lg` (40px) spacing between major functional blocks (e.g., Text Area vs. Audio Player) and `sm` (12px) for internal element grouping.

## Elevation & Depth

To maintain a clean, professional aesthetic, this design system eschews heavy shadows in favor of **Low-contrast outlines** and **Tonal layering**.

- **Level 0 (Background):** #121212. Used for the main app canvas.
- **Level 1 (Surface):** #1E1E1E. Used for the primary workspace and sidebars. Elements at this level are defined by a 1px solid border (#333333).
- **Level 2 (Popovers/Modals):** #252525. These elements receive a subtle, ultra-diffused shadow (0px 8px 24px rgba(0,0,0,0.5)) to distinguish them from the base editor.
- **Active State:** When a component is focused or active (like a selected audio segment), the border transitions from #333333 to the primary #FFBF00 color.

## Shapes

The design system uses a **Rounded** (Level 2) shape language. A standard radius of **12px** (0.75rem) is applied to all primary containers, buttons, and input fields. This softens the technical nature of the audio tool, making the professional environment feel modern and approachable. 

- Small components (Checkboxes, Tags): 4px.
- Standard Buttons/Inputs: 12px.
- Large Containers/Cards: 16px.

## Components

### Buttons
- **Primary:** Background #FFBF00, Text #121212, 12px radius. High emphasis.
- **Secondary:** Transparent background, 1px #333333 border, White text.
- **Audio Action:** Square-ish buttons with 12px radius, containing iconography (Play, Pause, Stop).

### Input Fields
- **Text Area:** Background #1E1E1E, border 1px #333333, 12px radius. Placeholder text in muted gray. On focus, the border changes to #FFBF00.
- **Slider (Audio):** Track color #333333, Progress color #FFBF00, Thumb is a white circle.

### Cards & Lists
- **Voice Selection List:** Items should have a hover state of #252525. Active items feature a left-border accent of #FFBF00.
- **Waveform Display:** Rendered in #FFBF00 on a #1E1E1E background. Muted portions of audio are rendered in #444444.

### Chips
- Used for "Tags" (e.g., "Male", "Southern Accent", "Pro"). 12px radius, #333333 background, White text.

### Audio Motifs
- Icons should be drawn from a consistent 2pt stroke weight library. 
- Incorporate a visual "Microphone" or "Soundwave" icon in the header to reinforce the app's utility.
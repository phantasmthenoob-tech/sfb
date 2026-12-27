# Start-screen design (Figma upload)

The starting screen for the AI Market Simulator. It is built as plain SVG with
named groups, live text and an embedded hero image. That means you can drag it
into Figma and edit the layers.

## Files

| File | Use |
| --- | --- |
| `start-screen-desktop.svg` | Main upload file for Figma (1600 × 1000). |
| `start-screen-mobile.svg` | Mobile frame for Figma (390 × 844). |
| `start-screen-desktop.png` | Preview image used in the build journal. |
| `start-screen-mobile.png` | Mobile preview image used in the build journal. |
| `hero-illustration.png` | Generated hero art, embedded inside both SVGs. |
| `build_design.py` | Rebuilds both SVGs from the hero image. |

## Upload to Figma

1. Open a new Figma design file.
2. Drag `start-screen-desktop.svg` onto the canvas. Figma imports it as a
   vector frame. Do the same for `start-screen-mobile.svg`.
3. The text stays as text. Figma has Inter built in; the SVG also lists system
   fallbacks.
4. The hero image is embedded in the SVG, so no extra image upload is needed.
   You can still replace it with `hero-illustration.png` if you want a
   separate image fill.
5. Layers are grouped by name: `background`, `top-nav`, `hero-copy`,
   `hero-visual`, `agent-cards`, `footer`, plus one group per agent card.

## Design notes

- Colors: background `#070d19`, panels `#0f1a2e`, border `#22304a`,
  text `#f8fafc`, muted `#a6b4cc`. Agent colors: cyan `#38bdf8`,
  violet `#a78bfa`, amber `#fbbf24`, emerald `#34d399`.
- Copy is in US English and uses the real experiment number
  (`Combined AI +133.46%`, walk-forward 2021–2026, after costs).
- The claim "LIVE · market open" is a UI state example, not a promise that the
  market is open at the time you view the file.
- Buttons are drawn as shapes for handoff. In the real app they map to the
  existing `Replay` and `Live` controls.

## Rebuild

```bash
python docs/design/build_design.py
```

To render PNG previews, use any SVG renderer (for example `sharp` or Inkscape).

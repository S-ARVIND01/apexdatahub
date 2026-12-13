# APEX — Precision Motorsport Intelligence

## Layout and interaction

A grouped navigation rail gives race analysis, engineering and championship workspaces dedicated entry points. The rail collapses to icons and becomes a native modal drawer below 1000px. The contextual bar keeps season and Grand Prix selectors close to analytical work. Home places the same controls directly in the hero.

Race Overview leads with race identity and metadata, followed by the broadcast-style podium and classification. The classification scrolls within its panel and keeps column headers visible. The strategy timeline uses lap position for segment widths and pit markers. Stint details are available by keyboard, touch and pointer.

Telemetry uses a shared distance domain and a vertically aligned channel stack. Comparison traces use a dashed second series in addition to the existing team colors. Gear and DRS use stepped traces. Missing channels show an explicit unavailable state. Circuit and Replay use the stored position data and identify replay as historical playback.

## Shared implementation

- `src/index.css` defines surfaces, typography, spacing, focus, motion, breakpoint behavior and Recharts styling. The font stacks use installed display, interface and technical fonts with local fallbacks.
- `src/components/layout/` contains grouped navigation, reusable race selectors, the home workspace and the common page header.
- `src/components/race/` and `src/components/telemetry/` contain the timing presentation and shared distance charts.
- `src/assets/circuit-outlines.json` contains decorative silhouettes sampled from stored FastF1 position data. Each entry records its source race, driver and lap. The paths use uniform scaling to preserve proportions. Circuit and Replay continue to use their own data-driven maps.
- `tests/browser/` covers navigation, race selection, replay and the stored telemetry workflows. The browser fixtures use an isolated database.

## Data coverage

Decorative silhouettes are available for the circuits represented in the bundled asset. The interactive Circuit page depends on stored coordinates for the selected lap. It shows recorded DRS activity and derives corner markers from the driven line. Sector positions are unavailable from the stored lap data. Race results, tyre records, timing and replay coverage vary by event.

## Theme

The navigation toggle follows the operating system until an explicit choice is made. An early script in the document head applies the saved choice before the application renders. The light palette uses a warm off-white canvas and white panels. The dark palette uses charcoal panels and neutral grey dividers. Both use a 22px dotted field behind solid surfaces and share typography, spacing and restrained red accents.

Chart labels, tooltips and track geometry read the same palette tokens as the application. Team identifiers use the source colours, and coloured text and traces use theme-specific contrast mixes.

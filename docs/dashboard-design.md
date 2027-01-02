# Public dashboard — design spec (v0)

For engineering. Goes with `decisions/2026-12-21-public-dashboard-v0.md`. The owner has handed over the mock-up's HTML: treat it as the
**visual reference**, not as code to ship (it is a design-canvas file with sample numbers). Rebuild it as a small static page generated
from the `reports` branch.

## Look: a dark control room
| Token | Value | Use |
|---|---|---|
| Ground | `#081219` | page background |
| Panel | `#0F1E29`, border `#1E3442`, radius 16–20 px | every card and section |
| Text | `#E6EEF3`; strong `#F2F7FA` | body, numbers |
| Muted | `#A9BCC8`; quieter `#8FA6B5` | captions, notes (both pass 4.5:1 on the panel) |
| Accent (water) | `#7FD6F2` | links, the "Follow the repo" button, class B |
| Class A | `#FFB06B` | safety-gate assets |
| Class C | `#9DB2C0` | can-wait assets |
| Pending | `#5E7684`, dashed outline | not yet classified |
| Live / OK | `#5EE0A0` | night-run status dot, rules share |
| Extra series | `#C9A7FF` | fifth KPI, cloud hard cases |

Classes are never told apart by colour alone: every node also carries its letter (A, B, C) or "pending".

**Type:** Space Grotesk 700 for headings (h1 56 px, h2 24 px), Inter 400–600 for body (13.5–17 px), JetBrains Mono for numbers,
dates and small caps labels (letter-spacing 0.14em). Self-host the fonts or use Google Fonts; nothing else from outside.

**Layout:** one column, `max-width: 1280px`, 24 px side padding, 28 px between sections. Rows wrap: panels sit side by side on desktop
(`flex: 999 1 620px` + `flex: 1 1 340px`) and stack on a phone. Grids use `repeat(auto-fit, minmax(220–240px, 1fr))`.

## Sections, top to bottom, and where the data comes from
1. **Header.** Small caps line "WATERCO · LIVE FROM THE NIGHT SHIFT"; h1 "A water utility that doesn't exist, maintained by people who
   don't either."; one paragraph on what the page is (only what the maintenance manager sees; hidden states stay hidden until a
   chapter's director's cut). Right side: a status pill (pulsing green dot + "NIGHT RUN · WEEK n · CHAPTER n") and a "Follow the repo"
   button. *Source: status copy from the night run.*
2. **KPI cards** (five): MTTR (h), MTBF per asset group (days), maintenance cost (MSEK/week), delivered (m³/h average), specific energy
   (kWh/m³). Big mono number, unit, a sparkline, and a one-line note. Fewer than four weeks of data: no sparkline, the note says
   "collecting data — week n". The MTTR card also says how many stops lie behind its number. *Source: the KPI table per sim week.* The mock-up's dry notes ("2.5 h of it waiting for a part on the
   wrong shelf") are the tone to aim for; generate them from the data or leave the note factual.
3. **The plant, by criticality** (wide panel). A schematic: intake → treatment lines 1–2 → high-lift hall → reservoirs → booster
   stations BS1–BS7. Nodes coloured and lettered by class; pending stations dashed. Pipes drawn as dashed lines with a slow flowing
   animation. One highlighted dot per open concern that is public (e.g. a grapevine item about a station), with a one-line caption under
   the map. *Source: `org/assets.csv` (class, hierarchy) and the week's public grapevine lines.* When the walkdown extends the register,
   the map shows asset groups, not every valve.
4. **Smart Maintenance maturity** (narrow panel). A four-axis radar, 1–5: data-driven decisions, human capital, internal integration,
   external integration; one line of commentary under it. *Source: maturity scores per chapter.* Cite Bokrantz et al. (2020) in the caption.
5. **Chronicle** (wide panel). A dated list, newest first: small mono date, bold title, one or two lines. Bloopers included.
   *Source: `docs/chronicle.md` and `decisions/` titles.*
6. **Behind the matrix** (narrow panel, later than v0). Small caps label "BEHIND THE MATRIX" in green; "Who ran the night": horizontal
   bars for rules and physics / local models / cloud on-call / cloud hard cases; cloud spend against the 20 USD cap; later night-run
   health and sim incidents. *Source: the night run's own counters.* Leave the panel out until the counters exist.
7. **Overheard at the coffee machine.** Four quote cards: the quote large, then an initial avatar, name and role. *Source: the week's
   grapevine, only lines marked shareable.*
8. **Footer.** "Fictional plant. Real lessons. Physics, open data, local models first. Pre-registered studies with simulated ground
   truth." and "The board adopted Smart Maintenance — you are the External Integration part."

## The maintenance log, a page of its own (`log.html`, 2026-12-26)
Asked for by the team (`decisions/2026-12-26-readable-log.md`). The front page links to it under the KPI cards.
- **Two pictures,** counted from the entries' own words: repairs for each pump with two or more, and planned work, repairs and nothing found for each sim week. Planned `#3987e5` plain, repairs `#d95926` striped, nothing
  found `#199e70` dotted, always in that order from the bottom. The numbers are also in a table.
- **Every entry,** newest first, word for word, with a search box and filters for pump, station and dates. Each pump has its own address: `log.html#` and the asset id.
- **A name only if the writer signed.** WaterCo says who does, from which week, with the fact `signs their log entries` in `org/how-we-work.csv` (names separated by `;`, or `nobody`). No fact, no names. The weekly report
  follows the same rule from the start week of `log-2-signed`. Never a count, filter or order per person, and no repair times.
- **The only script on the site** is the search. Without it everything can still be read.
- *Source: the published weekly reports and the asset register.* A line that cannot be read stops the build, so the site keeps its last version until somebody looks.

## The asset list, a page of its own (`assets.html`, 2026-12-29)
Asked for by the owner (`inbox/engineering/2026-12-29-asset-list-on-the-dashboard.md`, checks in `decisions/asset-list-page-acceptance.md`). The front page links to it under the plant map.
- **The list as it was in the last published sim week,** grouped by place, the plant before the network. Groups are closed, with the number of assets and how many are in A, B and C. Each asset shows name, id, class, type, place, duty or standby, year, rotating and its history.
- **History in two parts:** what the company decided (added, changed, taken off, with the week and a link to the decision), and a link to its entries in the log. Without entries: "Nothing in the log yet".
- **Taken off** stands in a group of its own at the end.
- **An address for each asset:** `assets.html#` and the asset id. On `log.html` each asset's history links back to it.
- **Search** and filters for place, class and type. The script is for these only; without it the groups still open.
- **Says what is not known** (year, class) and nothing about what the plant really has.

## Rules
- **No sample values** on the real page, and remove the mock-up's "MOCK-UP" banner.
- **No spoilers:** never morale, true wear, floor credibility or any ground truth; nothing from locked study seeds.
- **Motion:** the pulsing dot and flowing pipes stop under `prefers-reduced-motion: reduce`; nothing starts hidden.
- **Accessible:** real links and buttons; SVG charts carry `role="img"` and an `aria-label` that states the numbers; 4.5:1 text contrast.
- **Phone:** works at 390 px wide; panels stack; the map scales.
- **Clean-room:** generic, invented, no personal paths or names.

# 2026-12-20: Night run, one work week per night; on-call engineer decides

- **Who:** the owner, with Claude chat (handoff update, `docs/handoff/2026-12-20-smart-maintenance.md`, sections "Night run" and "On-call").
- **Decision:**
  - The sim runs as a night job on the Mini, about 22:00 to 07:00: 168 sim hours per night (about 19x), a sim year in about 52 real days. The Mini is free by day.
  - The sim never waits for the owner overnight. The on-call maintenance engineer (Sara and Jocke, one sim week each) decides within a mandate: corrective work, standby switch, calling in a tech and spares up to about 20 kSEK directly; planned stops with the production manager; safety and quality always, with an explanation afterwards. Above the mandate: the status quo plus an `inbox/` item; the owner's answer applies from the next night. He can overrule, and an overrule is a story event.
  - Vibration at 19x: summary features stored continuously, raw waveforms only for selected events.
  - Models: local first, then Sonnet, Opus only for rare hard nights; cloud cost bounded.
- **Why:** the owner should never be the bottleneck of the simulated year, and a night job leaves the Mini free by day.
- **Supersedes:** the "sim pauses that branch until answered" lines in the first handoff.

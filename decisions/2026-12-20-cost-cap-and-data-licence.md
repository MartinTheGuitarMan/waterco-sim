# 2026-12-20: Cloud cost cap and data licence

TLDR: Set a monthly cap on cloud model spend and a licence for generated data, because the owner approved both suggestions ("all else ok"); they gate the model-backed Copilot and the first dataset release.

- **Cloud cost cap:** 20 USD per calendar month, hard stop. The night run counts its own spend; past the cap it falls back to the rules stand-ins, so a night is never lost. Local models first. Haiku 5.5 for log entries, Sonnet 5.5 for on-call and Copilot judgement. The run reports spend in the status block.
- **Estimates, not measurements:** about 1 USD per night if everything ran on Sonnet, about 0.05 USD on Haiku (list prices from the Claude docs, 2026-12-20). The first model-backed night measures it and the figure is amended here.
- **Data licence:** generated datasets and reports CC BY 4.0; code stays MIT. The data is invented, so credit is the only condition asked.
- **Not built yet:** the spend counter, the model-backed arm and the dataset release.

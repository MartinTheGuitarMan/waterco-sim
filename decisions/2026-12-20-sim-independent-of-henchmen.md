# 2026-12-20: The sim core does not depend on ai-henchmen

- **Who:** the owner.
- **Decision:** plant physics, degradation, fault injection, historian writes and log generation run standalone. The agent layer (ai-henchmen) consumes the sim only through interfaces (historian, log, MCP tools).
- **Why:** swappable brains, no coupling back into the core. Seeded faults let the same simulated year be rerun with different agent setups.

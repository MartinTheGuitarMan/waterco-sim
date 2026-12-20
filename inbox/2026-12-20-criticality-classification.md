# Waiting for the maintenance engineers: criticality of the assets

The register (`org/assets.csv`) has an empty `criticality` column on purpose. Classifying assets is the engineers' job, not Code's:
- **Sara Lindqvist** (mechanical and reliability) and **Jocke Bergström** (electrical, instrumentation and automation) propose A, B or C per asset, with a reason.
- Held as a maintenance meeting in chat; the result goes to `decisions/`, then Code fills the column.
- Starting point only, not a decision: raw water, high-lift and hypochlorite dosing pumps look like the supply-critical ones; telemetry and level transmitters matter for the network. The engineers may disagree.

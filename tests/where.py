"""Where WaterCo's tables lie, as its own file says it. For tests that change a copy of them."""
from wpc import package

HERE = package.at()
_t = HERE.company.tables
FACTS, CREW, SPARES, ASSETS, CRITICALITY = (_t[k] for k in ("how we work", "crew", "spares", "assets", "criticality"))
REGISTER, CHECKS, APPROVED, PAIRS = (_t[k] for k in ("register", "checks", "approved jobs", "pairs"))
PEOPLE, PLANT, RULES = HERE.label(HERE.people), HERE.label(HERE.plant), HERE.rules

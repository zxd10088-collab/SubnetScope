# SubnetScope — pitch

**Problem.** Bittensor has ~140 subnets. Emission follows perceived value, yet
subnet owners, validators and TAO delegators judge health from scattered raw
explorer numbers. Dying subnets (no active miners, thin validator sets,
incentive captured by a handful of UIDs, stale metagraphs) look fine until
emission disappears.

**Product.** One explainable 0–100 health score per subnet from live chain
state — activity, validator set & trust, incentive concentration (Gini),
metagraph freshness, emission flow — plus plain-language anomaly flags.
Free public RPC only; runs anywhere in 2 minutes; dashboard + CLI + JSON.

**Why Bittensor.** The data is already on-chain and public; the missing layer
is interpretation. Health transparency makes emission allocation more
efficient — exactly what the incentive mechanism is trying to achieve — and
helps good subnets prove it.

**Market.** Subnet owners (140 and growing), validators choosing where to
validate, delegators choosing where to stake, Bitstarter-style incubators
screening subnets. Comparable analytics (Taostats) show data; we show diagnosis.

**Go-to-market.** Free hosted dashboard for adoption → paid alerting/API tier
for subnet teams (score-drop and anomaly webhooks) → incubator/validator
partnerships. Sustainable beyond emissions: SaaS, not token-dependent.

**Roadmap.** History & trends → weight-copying/collusion heuristics →
hosted instance + API → alerting tier.

# SubnetScope — Bittensor subnet health & consensus-anomaly monitor

**Track 2 (Tools and Infrastructure), 2026 Bittensor Global Hackathon.**

140 subnets compete for emission, but owners, validators and delegators have no
single explainable view of *which subnets are actually healthy*. Explorers show
raw numbers; nobody turns them into a diagnosis. SubnetScope reads live chain
state from the public Finney RPC (no API key, no paid service) and scores every
subnet 0–100 across five named components, with anomaly flags that say exactly
what is wrong:

| Component | Pts | Signal |
|---|---|---|
| Activity | 25 | share of UIDs marked active on-chain |
| Validators | 25 | validator-permit count + mean validator trust |
| Incentive spread | 20 | Gini concentration of incentive among earners |
| Freshness | 15 | median epochs since UIDs last updated (vs tempo) |
| Emission | 15 | emission enabled + TAO inflow actually arriving |

Flags include: near-zero activity, thin validator set, low validator trust,
incentive concentration (Gini > 0.85), stale metagraph, emission disabled,
zero TAO inflow. Every point is attributable — no black box.

## Run it (2 minutes)

```bash
# zero dependencies — Python 3.10+ only
python3 -m subnetscope.cli snapshot        # fetch live snapshot (seconds)
python3 -m subnetscope.cli report --top 20 # ranked table + flags
python3 -m subnetscope.cli serve           # dashboard at http://localhost:8787
python3 -m pytest tests/ -q                # scoring unit tests
```

## How it works

`subnetscope/chain.py` queries `SubtensorModule` storage (Incentive, Active,
ValidatorPermit, ValidatorTrust, LastUpdate, Tempo, Burn, emission state,
subnet identities) for every netuid via `raw JSON-RPC against
`wss://entrypoint-finney.opentensor.ai:443`. `subnetscope/score.py` is pure,
tested scoring logic. The dashboard is a static page over the snapshot JSON —
no build step, no backend to host.

## Roadmap

- Historical snapshots + trend/alerting (score drops, flag onset) via cron + webhook
- Weight-copying / collusion heuristics from the Weights matrix
- Hosted public instance + API for subnet owners and delegators
- Monetisation: free public dashboard; paid alerts/API tier for subnet teams

## Disclosure

Built during the hackathon (Dec 2026). No pre-existing code. MIT licensed.

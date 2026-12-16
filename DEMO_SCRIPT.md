# Demo video script (~2:30, screen recording + narration)

0:00 Hook — "140 subnets. Which ones are actually healthy? Raw explorers won't tell you."
0:15 Run `snapshot` live: fetching every subnet from the public Finney RPC, no API key.
0:40 `report --top 20`: ranked health table; point at component logic in README table.
1:05 Dashboard (`serve`): scroll ranking, filter a subnet, show score bar + flags.
1:35 The diagnosis moment: open a low-scoring subnet — near-zero activity, thin
     validators, incentive Gini flag — "this is a subnet dying in plain sight."
2:00 Score anatomy: five named components, every point attributable, unit-tested.
2:15 Roadmap + close: history/alerts, collusion heuristics, hosted API. "SubnetScope:
     diagnosis, not just data."

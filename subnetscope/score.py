"""Explainable subnet health scoring + anomaly flags. Pure functions, no I/O.

Every point of the 0-100 score is attributable to a named component so a
subnet owner can see exactly why a subnet scored the way it did.
"""

def gini(values):
    xs = sorted(v for v in values if v > 0)
    if not xs:
        return 1.0
    n, total = len(xs), sum(xs)
    cum = sum((i + 1) * x for i, x in enumerate(xs))
    return (2 * cum) / (n * total) - (n + 1) / n

def _clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))

def score_subnet(m):
    """m: metrics dict from chain.fetch_snapshot. Returns (score, components, flags)."""
    flags = []
    n = max(m["n_uids"], 1)

    # Activity: share of UIDs the chain marks active (25 pts)
    active_ratio = m["active_count"] / n
    activity = 25 * _clamp(active_ratio / 0.25)  # 25% active = full marks
    if active_ratio < 0.02:
        flags.append("near-zero activity: <2% of UIDs active")

    # Validator set: count + mean trust (25 pts)
    vcount = m["validator_count"]
    vscore = 15 * _clamp(vcount / 16)
    trust = m["mean_validator_trust"]  # 0..1
    vscore += 10 * _clamp(trust)
    if vcount < 4:
        flags.append(f"thin validator set: only {vcount} validator permits")
    if vcount and trust < 0.3:
        flags.append("low mean validator trust (<0.30)")

    # Incentive spread: penalise concentration among earners (20 pts)
    g = gini(m["incentive"])
    earners = sum(1 for x in m["incentive"] if x > 0)
    spread = 20 * (1 - g) * _clamp(earners / 16)
    if earners and g > 0.85:
        flags.append(f"incentive highly concentrated (Gini {g:.2f} among {earners} earners)")
    if earners == 0:
        flags.append("no UID earning incentive this epoch")

    # Freshness: median blocks since a UID last updated, vs tempo (15 pts)
    stale_epochs = m["median_stale_blocks"] / max(m["tempo"], 1)
    freshness = 15 * _clamp(1 - stale_epochs / 50)
    if stale_epochs > 50:
        flags.append(f"stale metagraph: median UID untouched for ~{stale_epochs:.0f} epochs")

    # Emission: enabled + actually receiving TAO emission (15 pts)
    emission = 0.0
    if m["emission_enabled"]:
        emission += 7
    else:
        flags.append("emission disabled for this subnet")
    if m["tao_in_emission"] > 0:
        emission += 8
    else:
        flags.append("zero TAO inflow emission")

    components = {
        "activity": round(activity, 1),
        "validators": round(vscore, 1),
        "incentive_spread": round(spread, 1),
        "freshness": round(freshness, 1),
        "emission": round(emission, 1),
    }
    return round(sum(components.values()), 1), components, flags

def rank(snapshot):
    rows = []
    for m in snapshot["subnets"]:
        score, components, flags = score_subnet(m)
        rows.append({**{k: m[k] for k in ("netuid", "name", "n_uids", "active_count",
                     "validator_count", "tempo", "burn_tao")},
                     "score": score, "components": components, "flags": flags})
    return sorted(rows, key=lambda r: -r["score"])

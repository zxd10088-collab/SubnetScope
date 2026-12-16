import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from subnetscope.score import gini, score_subnet, rank

BASE = dict(netuid=1, name="T", n_uids=256, active_count=64, validator_count=16,
            mean_validator_trust=0.9, incentive=[100]*32, median_stale_blocks=360,
            tempo=360, burn_tao=0.001, emission_enabled=True, tao_in_emission=1000)

def test_gini_equal_is_zero():
    assert abs(gini([5, 5, 5, 5])) < 1e-9

def test_healthy_subnet_scores_high_no_flags():
    score, comp, flags = score_subnet(BASE)
    assert score > 85 and flags == []

def test_dead_subnet_scores_low_with_flags():
    dead = {**BASE, "active_count": 0, "validator_count": 1, "mean_validator_trust": 0.1,
            "incentive": [0]*256, "median_stale_blocks": 360*200,
            "emission_enabled": False, "tao_in_emission": 0}
    score, comp, flags = score_subnet(dead)
    assert score < 15 and len(flags) >= 5

def test_concentration_flagged():
    m = {**BASE, "incentive": [10000] + [1]*31}
    _, _, flags = score_subnet(m)
    assert any("concentrated" in f for f in flags)

def test_rank_orders_desc():
    snap = {"block": 1, "subnets": [BASE, {**BASE, "netuid": 2, "active_count": 0}]}
    rows = rank(snap)
    assert rows[0]["netuid"] == 1 and rows[0]["score"] >= rows[1]["score"]

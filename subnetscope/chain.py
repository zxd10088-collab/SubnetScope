"""Fetch a live snapshot of every Bittensor subnet from the public Finney RPC.

Zero dependencies, no API key: raw JSON-RPC `state_queryStorageAt` over HTTPS
with manually computed SubtensorModule storage keys and SCALE decoding.
Map keys use the Identity hasher (netuid as u16 LE); identities use
Blake2_128Concat. Verified against substrate-interface output.
"""
import hashlib, json, statistics, struct, time, urllib.request

RPC = "https://entrypoint-finney.opentensor.ai"
MASK = (1 << 64) - 1

def _xxh64(data, seed=0):
    P1, P2, P3, P4, P5 = 11400714785074694791, 14029467366897019727, 1609587929392839161, 9650029242287828579, 2870177450012600261
    def rol(x, r): return ((x << r) | (x >> (64 - r))) & MASK
    def rnd(acc, inp): return (rol((acc + inp * P2) & MASK, 31) * P1) & MASK
    n, p = len(data), 0
    if n >= 32:
        v = [(seed + P1 + P2) & MASK, (seed + P2) & MASK, seed & MASK, (seed - P1) & MASK]
        while p + 32 <= n:
            for i in range(4):
                v[i] = rnd(v[i], struct.unpack_from("<Q", data, p + 8 * i)[0])
            p += 32
        h = (rol(v[0], 1) + rol(v[1], 7) + rol(v[2], 12) + rol(v[3], 18)) & MASK
        for x in v:
            h ^= rnd(0, x); h = (h * P1 + P4) & MASK
    else:
        h = (seed + P5) & MASK
    h = (h + n) & MASK
    while p + 8 <= n:
        h ^= rnd(0, struct.unpack_from("<Q", data, p)[0]); h = (rol(h, 27) * P1 + P4) & MASK; p += 8
    if p + 4 <= n:
        h ^= (struct.unpack_from("<I", data, p)[0] * P1) & MASK; h = (rol(h, 23) * P2 + P3) & MASK; p += 4
    while p < n:
        h ^= (data[p] * P5) & MASK; h = rol(h, 11) * P1 & MASK; p += 1
    h ^= h >> 33; h = h * P2 & MASK; h ^= h >> 29; h = h * P3 & MASK; h ^= h >> 32
    return h

def _twox128(data):
    return struct.pack("<QQ", _xxh64(data, 0), _xxh64(data, 1))

_PREFIX = _twox128(b"SubtensorModule")
def _key(item, netuid=None, blake=False):
    k = _PREFIX + _twox128(item.encode())
    if netuid is not None:
        raw = struct.pack("<H", netuid)
        k += (hashlib.blake2b(raw, digest_size=16).digest() + raw) if blake else raw
    return "0x" + k.hex()

def _rpc(method, params):
    req = urllib.request.Request(RPC, data=json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["result"]

def _compact(b, p):
    x = b[p] & 3
    if x == 0: return b[p] >> 2, p + 1
    if x == 1: return struct.unpack_from("<H", b, p)[0] >> 2, p + 2
    if x == 2: return struct.unpack_from("<I", b, p)[0] >> 2, p + 4
    n = (b[p] >> 2) + 4
    return int.from_bytes(b[p + 1:p + 1 + n], "little"), p + 1 + n

def _vec(b, fmt):
    if not b: return []
    n, p = _compact(b, 0)
    size = struct.calcsize(fmt)
    return [struct.unpack_from(fmt, b, p + i * size)[0] for i in range(n)]

def _identity_name(b):
    if not b: return None
    n, p = _compact(b, 0)  # first field: subnet_name Vec<u8> (no Option wrapper)
    return b[p:p + n].decode("utf-8", "replace") or None

# item -> decoder
DECODERS = {
    "Incentive": lambda b: _vec(b, "<H"),
    "Active": lambda b: [bool(x) for x in _vec(b, "<B")],
    "ValidatorPermit": lambda b: [bool(x) for x in _vec(b, "<B")],
    "ValidatorTrust": lambda b: _vec(b, "<H"),
    "LastUpdate": lambda b: _vec(b, "<Q"),
    "Tempo": lambda b: struct.unpack_from("<H", b)[0] if b else 360,
    "SubnetworkN": lambda b: struct.unpack_from("<H", b)[0] if b else 0,
    "Burn": lambda b: struct.unpack_from("<Q", b)[0] if b else 0,
    "SubnetEmissionEnabled": lambda b: bool(b and b[0]),
    "SubnetTaoInEmission": lambda b: struct.unpack_from("<Q", b)[0] if b else 0,
    "SubnetIdentitiesV3": _identity_name,
}

def fetch_snapshot(netuids=None):
    head = _rpc("chain_getHeader", [])
    block = int(head["number"], 16)
    total_raw = _rpc("state_getStorage", [_key("TotalNetworks")])
    total = struct.unpack("<H", bytes.fromhex(total_raw[2:]))[0]
    netuids = netuids if netuids is not None else list(range(total))
    keys, index = [], []
    for item in DECODERS:
        for n in netuids:
            keys.append(_key(item, n, blake=(item == "SubnetIdentitiesV3")))
            index.append((item, n))
    data = {n: {} for n in netuids}
    for i in range(0, len(keys), 250):
        chunk = keys[i:i + 250]
        result = _rpc("state_queryStorageAt", [chunk])
        changes = dict(result[0]["changes"])
        for (item, n), k in zip(index[i:i + 250], chunk):
            raw = changes.get(k)
            data[n][item] = DECODERS[item](bytes.fromhex(raw[2:]) if raw else b"")
    subnets = []
    for netuid in netuids:
        v = data[netuid]
        trust = [t / 65535 for t in v["ValidatorTrust"] if t > 0]
        # Freshness over UIDs that are actually participating (active or
        # validator-permitted); dead slots keep ancient LastUpdate values.
        live = [lu for lu, a, vp in zip(v["LastUpdate"], v["Active"], v["ValidatorPermit"]) if a or vp]
        last = live or v["LastUpdate"]
        subnets.append({
            "netuid": netuid,
            "name": v["SubnetIdentitiesV3"] or f"SN{netuid}",
            "n_uids": v["SubnetworkN"] or len(v["Incentive"]),
            "active_count": sum(v["Active"]),
            "validator_count": sum(v["ValidatorPermit"]),
            "mean_validator_trust": statistics.mean(trust) if trust else 0.0,
            "incentive": v["Incentive"],
            "median_stale_blocks": (block - statistics.median(last)) if last else 10**9,
            "tempo": v["Tempo"],
            "burn_tao": v["Burn"] / 1e9,
            "emission_enabled": v["SubnetEmissionEnabled"],
            "tao_in_emission": v["SubnetTaoInEmission"],
        })
    return {"block": block, "fetched_at": int(time.time()), "subnets": subnets}

import json, urllib.request, time, os, concurrent.futures as cf
DEP = "SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"
HASH160 = "099fb88926d82f30b2f40eaf3ee423cb725bdb3b"
HOST = "https://api.hiro.so"
def enc_contract_principal(name):
    nb = name.encode(); return "0x06" + "16" + HASH160 + format(len(nb), "02x") + nb.hex()
POS = enc_contract_principal("position-zest-v3")
def http(url, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent":"sdao-probe3/1.0","Accept":"application/json","Content-Type":"application/json"}, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=30) as r: return r.read()
def callread(contract, fn, args):
    url = f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
    body = json.dumps({"sender": DEP, "arguments": args}).encode()
    for a in range(5):
        try:
            d = json.loads(http(url, body))
            return d.get("result") if d.get("okay") else {"error": str(d)[:200]}
        except Exception as e:
            if a == 4: return {"exc": str(e)[:120]}
            time.sleep(1.5 * (a + 1))
def parse_principal(h):
    b = bytes.fromhex(h[2:])
    if b[0] == 0x05: return ("std", b[2:22].hex())
    if b[0] == 0x06:
        nl = b[22]; return ("ctr", b[2:22].hex(), b[23:23+nl].decode())
    return None
def parse_u16(h):
    b = bytes.fromhex(h[2:]); return int.from_bytes(b[1:17], "big") if b[0] == 0x01 else None
def parse_hp(h):
    b = bytes.fromhex(h[2:])
    if b[0] != 0x0c: return None
    n = int.from_bytes(b[1:5], "big"); i = 5; out = {}
    for _ in range(n):
        l = b[i]; i += 1; k = b[i:i+l].decode(); i += l; t = b[i]; i += 1
        if t == 0x01: out[k] = int.from_bytes(b[i:i+16], "big"); i += 16
        else: out[k] = None; i += 1
    return out
out = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
try:
    info = json.loads(http(HOST + "/v2/info")); out["tip"] = info.get("stacks_tip_height")
except Exception as e: out["info_err"] = str(e)[:120]
r = callread("ststxbtc-tracking-data-v2", "get-next-holder-index", [])
N = parse_u16(r); out["n_holders"] = N
r = callread("ststxbtc-tracking-data-v2", "get-supported-positions", [POS]); out["pos_zest_v3_raw"] = r
r = callread("ststxbtc-tracking-v2", "get-claims-enabled", []); out["claims_enabled_raw"] = r
r = callread("ststxbtc-tracking-data-v2", "get-cumm-reward", []); out["cumm_reward"] = parse_u16(r)
def get_holder(i):
    r = callread("ststxbtc-tracking-data-v2", "get-holders-index-to-address", ["0x" + format(i, "016x")])
    return i, r
def get_hp(idx_holder):
    i, h = idx_holder
    if not isinstance(h, str) or not h.startswith("0x05"): return (i, None, None, None)
    r = callread("ststxbtc-tracking-data-v2", "get-holder-position", [h, POS])
    hp = parse_hp(r) if isinstance(r, str) else None
    return (i, h, hp, r)
holders = []
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for i, r in ex.map(get_holder, range(N)):
        if isinstance(r, str) and r.startswith("0x05"):
            holders.append((i, r))
out["holders_found"] = len(holders)
pos_hits = []
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for i, h, hp, raw in ex.map(get_hp, holders):
        if hp and (hp.get("amount") or 0) > 0:
            pos_hits.append({"idx": i, "holder": h, "hp": hp})
out["pos_hits_count"] = len(pos_hits)
out["pos_hits"] = pos_hits[:200]
# for hits, fetch saved-rewards and pending
for x in out["pos_hits"]:
    x["saved"] = callread("ststxbtc-tracking-v2", "get-saved-rewards", [x["holder"], POS])
    x["pending"] = callread("ststxbtc-tracking-v2", "get-pending-rewards", [x["holder"], POS])
os.makedirs("/tmp/out", exist_ok=True)
json.dump(out, open("/tmp/out/probe3.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("ts","tip","n_holders","holders_found","pos_hits_count","cumm_reward","claims_enabled_raw")}))
print(json.dumps(out["pos_hits"][:10]))

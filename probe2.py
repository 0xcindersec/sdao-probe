import json, urllib.request, urllib.parse, time, os, glob

DEP = "SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"
HASH160 = "099fb88926d82f30b2f40eaf3ee423cb725bdb3b"   # from get-escrow-cores decoded hex (version 0x16)
HOST = "https://api.hiro.so"

def http(method, url, timeout=40, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent":"sdao-probe2/1.0","Accept":"application/json","Content-Type":"application/json"}, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()

def enc_contract_principal(name):
    nb = name.encode()
    return "0x06" + "16" + HASH160 + format(len(nb), "02x") + nb.hex()

def enc_standard():
    return "0x05" + "16" + HASH160

def callread(contract, fn, args):
    url = f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
    body = json.dumps({"sender": DEP, "arguments": args}).encode()
    try:
        s, b = http("POST", url, timeout=30, data=body)
        d = json.loads(b)
        return d.get("result") if d.get("okay") else {"error": d}
    except urllib.error.HTTPError as e:
        try: eb = e.read().decode()[:200]
        except Exception: eb=""
        return {"exc": str(e)[:100], "body": eb}
    except Exception as e:
        return {"exc": str(e)[:200]}

OUT = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
try:
    s, b = http("GET", HOST + "/v2/info", timeout=20)
    info = json.loads(b); OUT["tip"] = info.get("stacks_tip_height"); OUT["burn"] = info.get("burn_block_height")
except Exception as e:
    OUT["info_err"] = str(e)[:200]

# 1) enumerate candidate position principals: every contract name in the repo + guesses
names = set(['stacking-dao-core-stx-v2', 'stacking-dao-core-ststxbtc-v2', 'stacking-dao-core-stbtc-v1', 'swap-ststx-ststxbtc-v4', 'native-pool-v1', 'strategy-v6', 'signer-admin-v1', 'stx-reserve-v2', 'stbtc-reserve', 'data-stx-v2', 'data-stbtc-v1', 'data-pools-stbtc-v1', 'ststxbtc-data-v2', 'ststx-token', 'ststxbtc-token-v2', 'stbtc-token', 'rewards-stx-v2', 'rewards-pox5-v1', 'commission-sbtc-v1', 'signer-payout-v1', 'reward-split-calculator-v1', 'ststxbtc-tracking-v2', 'ststxbtc-tracking-data-v2', 'withdraw-data-stx-v2', 'withdraw-data-stbtc', 'stbtc-withdraw-nft', 'ststx-withdraw-nft-v4', 'ststxbtc-withdraw-nft-v3', 'dao', 'dao-executor', 'dao-multisig', 'dao-traits', 'consensus-staker-trait', 'stbtc-staker-trait', 'native-pool-signer-manager', 'signer-manager-stacking-dao-v1', 'signer-manager-bond-1-v1', 'stx-staker-stacking-dao-v2', 'stbtc-staker-bond-1-v2', 'ststxbtc-tracking-v1', 'ststxbtc-tracking-data', 'ststxbtc-token', 'ststxbtc-tracking-v2', 'position-trait-v1', 'position-zest-v2', 'position-zest-v1', 'ststxbtc-zest-position-v1', 'zest-position-v1', 'position-alex-v1', 'position-alex-v2', 'ststxbtc-lp-position-v1', 'ststxbtc-position-v1', 'ststxbtc-position', 'position-v1', 'position-v2', 'ststxbtc-stacking-position-v1', 'position-zest-v3', 'position-v3', 'zest-v2', 'mev-bot-v1'])
found = {}
for n in sorted(names):
    r = callread("ststxbtc-tracking-data-v2", "get-supported-positions", [enc_contract_principal(n)])
    found[n] = r
OUT["supported_positions_probe"] = found

# 2) deployer transactions (to find any contracts deployed after the repo / position contracts)
try:
    s, b = http("GET", f"{HOST}/extended/v1/address/{DEP}/transactions?limit=200", timeout=40)
    OUT["deployer_tx_status"] = s
    d = json.loads(b)
    rows = []
    for r in d.get("results", []):
        rows.append({"tx_type": r.get("tx_type"), "contract_call": (r.get("contract_call") or {}).get("contract_id"),
                     "fn": (r.get("contract_call") or {}).get("function_name"), "contract_id": r.get("smart_contract",{}).get("contract_id") if r.get("smart_contract") else None,
                     "block_height": r.get("block_height"), "sender": r.get("sender_address")})
    OUT["deployer_tx"] = rows[:200]
except Exception as e:
    OUT["deployer_tx_err"] = str(e)[:200]


# 3) tracking globals
OUT["globals"] = {}
for c,f in [("ststxbtc-tracking-data-v2","get-cumm-reward"),("ststxbtc-tracking-data-v2","get-total-supply"),
            ("ststxbtc-tracking-data-v2","get-next-holder-index"),("ststxbtc-tracking-v2","get-claims-enabled"),
            ("ststxbtc-tracking-data-v2","get-supported-positions")]:
    if f == "get-supported-positions": continue
    OUT["globals"][f] = callread(c, f, [])

os.makedirs("/tmp/out", exist_ok=True)
json.dump(OUT, open("/tmp/out/probe2.json", "w"), indent=1)
print(json.dumps(OUT)[:2000])

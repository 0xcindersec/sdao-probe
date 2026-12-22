import json, urllib.request, urllib.parse, time, os, hashlib

DEP = "SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"
HOSTS = ["https://api.hiro.so", "https://api.mainnet.hiro.so", "https://stacks-node-api.mainnet.stacks.co"]

def http(method, url, timeout=40, data=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "sdao-probe/1.0", "Accept": "application/json", "Content-Type": "application/json"}, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()

HOST = None
for h in HOSTS:
    try:
        s, b = http("GET", h + "/v2/info", timeout=15)
        if s == 200:
            HOST = h; INFO = json.loads(b); break
    except Exception as e:
        pass
OUT = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "host": HOST}
if HOST is None:
    OUT["error"] = "no host reachable"
else:
    OUT["info"] = {k: INFO.get(k) for k in ("network_id","stacks_tip_height","stacks_tip_burn_block_height","burn_block_height","stacks_tip_hash")}
    def call(contract, fn, args=None):
        url = f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
        body = json.dumps({"sender": DEP, "arguments": args or []}).encode()
        try:
            s, b = http("POST", url, timeout=30, data=body)
            d = json.loads(b)
            return d.get("result") if d.get("okay") else {"error": d}
        except urllib.error.HTTPError as e:
            try: eb = e.read().decode()[:300]
            except Exception: eb = ""
            return {"exc": str(e)[:120], "body": eb}
        except Exception as e:
            return {"exc": str(e)[:200]}
    # principal arg helper: standard principal Clarity value 0x05 + version(0x16) + hash160; we only call with DEP as sender and no principal args in this batch.
    CALLS = [
        ("dao", ["get-contracts-enabled"]),
        ("data-stx-v2", ["get-escrow-cores", "get-live-escrow", "get-stx-per-ststx", "get-stx-per-ststx-up"]),
        ("stx-reserve-v2", ["get-escrow-cores", "get-escrowed-ststxbtc", "get-stx-for-ststxbtc", "get-stx-for-ststxbtc-idle", "get-stx-for-withdrawals", "get-stx-for-withdrawals-ststxbtc", "get-stx-staking", "get-stx-balance", "get-total-stx", "get-stx-available"]),
        ("ststx-token", ["get-total-supply"]),
        ("ststxbtc-token", ["get-total-supply"]),
        ("ststxbtc-token-v2", ["get-total-supply"]),
        ("stbtc-token", ["get-total-supply"]),
        ("data-stbtc-v1", ["get-sbtc-per-stbtc", "get-sbtc-per-stbtc-up", "get-pending-shares"]),
        ("stbtc-reserve", ["get-sbtc-for-withdrawals", "get-sbtc-staking", "get-sbtc-balance", "get-total-sbtc", "get-sbtc-available"]),
        ("stacking-dao-core-stx-v2", ["get-shutdown-deposits", "get-shutdown-init-withdraw", "get-shutdown-withdraw", "get-shutdown-withdraw-idle", "get-withdraw-fee", "get-withdraw-idle-fee"]),
        ("stacking-dao-core-ststxbtc-v2", ["get-shutdown-deposits", "get-shutdown-init-withdraw", "get-shutdown-withdraw", "get-shutdown-withdraw-idle", "get-withdraw-fee", "get-withdraw-idle-fee", "get-treasury"]),
        ("stacking-dao-core-stbtc-v1", ["get-shutdown-deposits", "get-shutdown-init-withdraw", "get-shutdown-withdraw", "get-shutdown-withdraw-idle", "get-withdraw-fee", "get-withdraw-idle-fee", "get-treasury"]),
        ("strategy-v6", ["get-manager"]),
        ("rewards-stx-v2", ["get-keeper", "get-streaming-remaining", "get-ready-to-release", "get-stx-balance"]),
        ("rewards-pox5-v1", ["get-keeper", "get-streaming-remaining", "get-ready-to-release", "get-stx-reward-recipient", "get-stx-bps", "get-ststxbtc-bps", "get-sbtc-balance", "get-release-end-block"]),
        ("data-pools-stbtc-v1", ["get-pool-commission", "get-pool-owner-receiver", "get-pool-owner-share"]),
        ("ststxbtc-data-v2", ["get-withdraw-cooldown-blocks"]),
        ("withdraw-data-stx-v2", ["get-withdraw-unlock-burn-height"]),
        ("withdraw-data-stbtc", ["get-withdraw-unlock-burn-height"]),
        ("ststxbtc-tracking-v2", ["get-claims-enabled"]),
        ("ststxbtc-tracking-data-v2", ["get-total-supply", "get-next-holder-index", "get-cumm-reward"]),
        ("commission-sbtc-v1", ["get-signer-basispoints", "get-sbtc-balance"]),
        ("signer-payout-v1", ["get-keeper", "get-sbtc-balance"]),
        ("reward-split-calculator-v1", ["get-r-target", "get-alpha-max-bps", "get-gamma-bps", "get-lambda-bps", "get-ema-delta"]),
        ("signer-admin-v1", ["get-signer-admin"]),
    ]
    diag = {}
    for variant in ("plain",):
        try:
            s, b = http("POST", f"{HOST}/v2/contracts/call-read/{DEP}/ststx-token/get-total-supply", timeout=30, data=json.dumps({"sender": DEP, "arguments": []}).encode())
            diag["ok"] = b.decode()[:300]
        except urllib.error.HTTPError as e:
            diag["err"] = e.code; diag["body"] = e.read().decode()[:500]
        except Exception as e:
            diag["exc"] = str(e)[:200]
    OUT["diag"] = diag
    res = {}
    for c, fns in CALLS:
        res[c] = {}
        for fn in fns:
            res[c][fn] = call(c, fn)
    OUT["calls"] = res
    # fetch deployed sources for byte-for-byte comparison
    os.makedirs("/tmp/out/src", exist_ok=True)
    SRC = ["dao","data-stx-v2","stx-reserve-v2","ststx-token","ststxbtc-token-v2","stbtc-token","data-stbtc-v1","stbtc-reserve",
           "stacking-dao-core-stx-v2","stacking-dao-core-ststxbtc-v2","stacking-dao-core-stbtc-v1","swap-ststx-ststxbtc-v4",
           "native-pool-v1","strategy-v6","native-pool-signer-manager","signer-manager-stacking-dao-v1","signer-manager-bond-1-v1",
           "signer-admin-v1","stx-staker-stacking-dao-v2","stx-staker-blockdaemon-v2","stbtc-staker-bond-1-v2","rewards-stx-v2","rewards-pox5-v1",
           "commission-sbtc-v1","signer-payout-v1","reward-split-calculator-v1","ststxbtc-tracking-data-v2","ststxbtc-tracking-v2",
           "ststxbtc-data-v2","withdraw-data-stx-v2","withdraw-data-stbtc","ststx-withdraw-nft-v4","ststxbtc-withdraw-nft-v3","stbtc-withdraw-nft",
           "dao-executor","dao-multisig","data-pools-stbtc-v1","consensus-staker-trait","stbtc-staker-trait"]
    SRCRES = {}
    for c in SRC:
        try:
            s, b = http("GET", f"{HOST}/v2/contracts/source/{DEP}/{c}", timeout=40)
            d = json.loads(b)
            src = d.get("source", "")
            open(f"/tmp/out/src/{c}.clar", "w").write(src)
            SRCRES[c] = {"len": len(src), "sha256": hashlib.sha256(src.encode()).hexdigest(), "publish_height": d.get("publish_height")}
        except Exception as e:
            SRCRES[c] = {"exc": str(e)[:200]}
    OUT["sources"] = SRCRES

os.makedirs("/tmp/out", exist_ok=True)
json.dump(OUT, open("/tmp/out/results.json", "w"), indent=1)
print(json.dumps(OUT)[:3000])

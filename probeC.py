import json, urllib.request, time, os
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; H="099fb88926d82f30b2f40eaf3ee423cb725bdb3b"; HOST="https://api.hiro.so"
def cp(name):
    nb=name.encode(); return "0x06"+"16"+H+format(len(nb),"02x")+nb.hex()
def u(n): return "0x01"+format(n,"032x")
def callread(contract, fn, args, dep=DEP):
    url=f"{HOST}/v2/contracts/call-read/{dep}/{contract}/{fn}"
    body=json.dumps({"sender":DEP,"arguments":args}).encode()
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"sdao-probeC/1.0","Accept":"application/json","Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=30) as r: d=json.loads(r.read())
        return d.get("result") if d.get("okay") else {"error":str(d)[:200]}
    except Exception as e: return {"exc":str(e)[:120]}
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
try:
    req=urllib.request.Request(HOST+"/v2/info",headers={"User-Agent":"x"}); i=json.loads(urllib.request.urlopen(req,timeout=20).read()); out["tip"]=i.get("stacks_tip_height"); out["burn"]=i.get("burn_block_height")
except Exception as e: out["info_err"]=str(e)[:100]
R={}
C=["stacking-dao-core-v6","stacking-dao-core-btc-v3","stacking-dao-core-stx-v1","stacking-dao-core-ststxbtc-v1","stacking-dao-core-v4","stacking-dao-core-v5","stacking-dao-core-btc-v1","stacking-dao-core-btc-v2","stacking-dao-core-stx-v2","stacking-dao-core-ststxbtc-v2","stacking-dao-core-stbtc-v1"]
for c in C:
    for fn in ["get-shutdown-init-withdraw","get-shutdown-withdraw-idle","get-shutdown-deposits","get-shutdown-withdraw"]:
        R[f"{c}.{fn}"]=callread(c,fn,[])
for cyc in [149,150,151]:
    R[f"data-core-v2.get-stx-idle({cyc})"]=callread("data-core-v2","get-stx-idle",[u(cyc)])
for fn in ["get-unstack-fee","get-withdraw-idle-fee","get-idle-cycle"]:
    R[f"core-v6.{fn}"]=callread("stacking-dao-core-v6",fn,[])
R["data-core-v3.get-stx-per-ststx(stx-reserve-v2)"]=callread("data-core-v3","get-stx-per-ststx",[cp("stx-reserve-v2")])
R["data-core-v2.get-stx-per-ststx(stx-reserve-v2)"]=callread("data-core-v2","get-stx-per-ststx",[cp("stx-reserve-v2")])
for name in ["stx-reserve","stx-reserve-v1","reserve-v1","stx-withdraw-nft-v2","ststx-withdraw-nft-v2","data-direct-stacking-v1","ststxbtc-token","ststxbtc-tracking","ststxbtc-tracking-data","ststxbtc-withdraw-nft","stx-reserve-v2","stacking-dao-core-v6","stacking-dao-core-btc-v3","stacking-dao-core-stx-v1","stacking-dao-core-ststxbtc-v1","ststxbtc-migration-v1","commission-v1","commission-v2","commission-btc-v1","direct-helpers-v4","data-core-v2","rewards-v5","swap-ststx-ststxbtc-v2","ststxbtc-tracking-v2","ststxbtc-tracking-data-v2"]:
    R[f"dao.active.{name}"]=callread("dao","get-contract-active",[cp(name)])
for fn in ["get-total-direct-stacking"]:
    R[f"data-direct-stacking-v1.{fn}"]=callread("data-direct-stacking-v1",fn,[])
out["reads"]=R
os.makedirs("/tmp/out",exist_ok=True); json.dump(out,open("/tmp/out/probeC.json","w"),indent=1)
print(json.dumps(out)[:2000])

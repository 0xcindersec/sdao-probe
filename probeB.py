import json, urllib.request, time, os
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; H="099fb88926d82f30b2f40eaf3ee423cb725bdb3b"; HOST="https://api.hiro.so"
def cp(name):
    nb=name.encode(); return "0x06"+"16"+H+format(len(nb),"02x")+nb.hex()
def callread(contract, fn, args, sender=DEP, dep=DEP):
    url=f"{HOST}/v2/contracts/call-read/{dep}/{contract}/{fn}"
    body=json.dumps({"sender":sender,"arguments":args}).encode()
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"sdao-probeB/1.0","Accept":"application/json","Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=30) as r: d=json.loads(r.read())
        return d.get("result") if d.get("okay") else {"error":str(d)[:240]}
    except Exception as e: return {"exc":str(e)[:160]}
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
try:
    req=urllib.request.Request(HOST+"/v2/info",headers={"User-Agent":"x"}); out["info"]={k:v for k,v in json.loads(urllib.request.urlopen(req,timeout=20).read()).items() if k in ("stacks_tip_height","burn_block_height","network_id")}
except Exception as e: out["info_err"]=str(e)[:120]
C=["stacking-dao-core-v6","stacking-dao-core-v5","stacking-dao-core-v4","stacking-dao-core-btc-v1","stacking-dao-core-btc-v2","stacking-dao-core-btc-v3","stacking-dao-core-stx-v1","stacking-dao-core-ststxbtc-v1","stacking-dao-core-v1","stacking-dao-core-v2","stacking-dao-core-v3"]
R={}
R["pox4_current_pox_reward_cycle"]=callread("pox-4","current-pox-reward-cycle",[],dep="SP000000000000000000002Q6VF78")
for fn in ["get-idle-cycle","get-shutdown-deposits","get-shutdown-withdraw","get-stack-fee","get-commission-address","get-commission-address-v2","get-pool-commission"]:
    R[f"core-v6.{fn}"]=callread("stacking-dao-core-v6",fn,[])
for c in C:
    for fn in ["get-shutdown-deposits","get-shutdown-withdraw"]:
        R[f"{c}.{fn}"]=callread(c,fn,[])
for fn in ["get-cycle-withdraw-offset"]:
    R[f"data-core-v1.{fn}"]=callread("data-core-v1",fn,[])
for d in ["data-core-v2","data-core-v3"]:
    for fn in ["get-cycle-withdraw-offset","get-stx-per-ststx","get-stx-per-ststx-up"]:
        R[f"{d}.{fn}"]=callread(d,fn,[])
R["data-stx-v2.get-stx-per-ststx"]=callread("data-stx-v2","get-stx-per-ststx",[])
R["data-stx-v2.get-stx-per-ststx-up"]=callread("data-stx-v2","get-stx-per-ststx-up",[])
for name in ["commission-v2","direct-helpers-v4","data-core-v1","data-core-v2","data-core-v3","direct-helpers-v2","direct-helpers-v3","commission-v1","commission-btc-v1","rewards-v5","ststxbtc-migration-v1","swap-ststx-ststxbtc-v2","stx-reserve-v2","data-stx-v2","ststx-token","ststxbtc-token-v2"]+C:
    R[f"dao.active.{name}"]=callread("dao","get-contract-active",[cp(name)])
out["reads"]=R
os.makedirs("/tmp/out",exist_ok=True)
json.dump(out,open("/tmp/out/probeB.json","w"),indent=1)
print(json.dumps(out)[:3000])

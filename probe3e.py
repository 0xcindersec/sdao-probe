import json, urllib.request, time, os, concurrent.futures as cf
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; HASH160="099fb88926d82f30b2f40eaf3ee423cb725bdb3b"; HOST="https://api.hiro.so"
T0=time.time()
def cp(name):
    nb=name.encode(); return "0x06"+"16"+HASH160+format(len(nb),"02x")+nb.hex()
POS=cp("position-zest-v3")
def u(n): return "0x01"+format(n,"032x")
def callread(contract, fn, args):
    url=f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
    body=json.dumps({"sender":DEP,"arguments":args}).encode()
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"sdao-probe3e/1.0","Accept":"application/json","Content-Type":"application/json"},method="POST")
    for a in range(4):
        try:
            with urllib.request.urlopen(req,timeout=25) as r:
                txt=r.read()
            try:
                d=json.loads(txt)
            except Exception:
                return {"exc":"nonjson:"+txt[:80].decode("latin1")}
            return d.get("result") if d.get("okay") else {"error":str(d)[:160]}
        except Exception as e:
            if a==3: return {"exc":str(e)[:100]}
            time.sleep(2.0+3.0*a)
def dec_u(h):
    if isinstance(h,str) and h.startswith("0x"):
        b=bytes.fromhex(h[2:])
        if b[0]==0x01: return int.from_bytes(b[1:17],"big")
    return None
def parse_resp_u(h):
    # responses inside list: 0x07 = ok, 0x08 = err
    if not isinstance(h,str) or not h.startswith("0x"): return h
    b=bytes.fromhex(h[2:])
    if b[0] in (0x07,0x08) and len(b)>=18 and b[1]==0x01: return int.from_bytes(b[2:18],"big")
    return None
def parse_hp(h):
    if not isinstance(h,str) or not h.startswith("0x0c"): return None
    b=bytes.fromhex(h[2:]); n=int.from_bytes(b[1:5],"big"); i=5; out={}
    for _ in range(n):
        l=b[i]; i+=1; k=b[i:i+l].decode(); i+=l; t=b[i]; i+=1
        if t==0x01: out[k]=int.from_bytes(b[i:i+16],"big"); i+=16
        else: out[k]=None; i+=1
    return out
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
try:
    req=urllib.request.Request(HOST+"/v2/info",headers={"User-Agent":"x"}); i=json.loads(urllib.request.urlopen(req,timeout=20).read()); out["tip"]=i.get("stacks_tip_height"); out["burn"]=i.get("burn_block_height")
except Exception as e: out["info_err"]=str(e)[:100]
out["cumm_reward"]=dec_u(callread("ststxbtc-tracking-data-v2","get-cumm-reward",[]))
out["claims_enabled"]=callread("ststxbtc-tracking-v2","get-claims-enabled",[])
out["pos_zest_v3"]=callread("ststxbtc-tracking-data-v2","get-supported-positions",[POS])
out["sample_idx0_raw"]=callread("ststxbtc-tracking-data-v2","get-holders-index-to-address",[u(0)])
N=dec_u(callread("ststxbtc-tracking-data-v2","get-next-holder-index",[])) or 0
out["n_holders"]=N
holders=[]
def gh(i):
    r=callread("ststxbtc-tracking-data-v2","get-holders-index-to-address",[u(i)])
    return i,r
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for i,r in ex.map(gh, range(N)):
        if isinstance(r,str):
            if r.startswith("0x0a"): holders.append((i,"0x"+r[4:]))   # some(principal)
            elif r.startswith("0x09"): pass                              # none
            elif r.startswith("0x05"): holders.append((i,r))
out["holders_found"]=len(holders); out["elapsed_s1"]=round(time.time()-T0)
positives=[]; errors=0
def gh2(ih):
    i,h=ih
    return i,h,callread("ststxbtc-tracking-data-v2","get-holder-position",[h,POS])
with cf.ThreadPoolExecutor(max_workers=8) as ex:
    for i,h,raw in ex.map(gh2, holders):
        hp=parse_hp(raw)
        if hp is None: errors+=1; continue
        if (hp.get("amount") or 0)>0:
            positives.append({"idx":i,"holder":h,"amount":hp.get("amount"),"stored_cumm":hp.get("cumm-reward"),"raw":raw if len(str(raw))<200 else str(raw)[:200]})
out["positives_count"]=len(positives); out["hp_errors"]=errors; out["elapsed_s2"]=round(time.time()-T0)
out["positives"]=positives[:300]
# per-positive pending/saved
for x in out["positives"]:
    x["pending_raw"]=callread("ststxbtc-tracking-v2","get-pending-rewards",[x["holder"],POS])
    x["pending"]=parse_resp_u(x["pending_raw"])
    x["saved_raw"]=callread("ststxbtc-tracking-v2","get-saved-rewards",[x["holder"],POS])
    x["saved"]=dec_u(x["saved_raw"])
    x["stored_cumm_lt_188092"]= (x["stored_cumm"] is not None and x["stored_cumm"]<188092)
out["frozen_candidates"]=[x for x in out["positives"] if x.get("stored_cumm_lt_188092") and (x.get("pending") or 0)>0]
out["elapsed"]=round(time.time()-T0)
os.makedirs("/tmp/out",exist_ok=True); json.dump(out,open("/tmp/out/probe3c.json","w"),indent=1)
print(json.dumps({k:out.get(k) for k in ("ts","tip","n_holders","holders_found","positives_count","hp_errors","elapsed_s1","elapsed_s2","cumm_reward","sample_idx0_raw")})[:1500])
print(json.dumps(out["positives"][:10])[:1500])

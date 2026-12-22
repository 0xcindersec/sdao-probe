import json, urllib.request, time, os, concurrent.futures as cf, threading
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; HASH160="099fb88926d82f30b2f40eaf3ee423cb725bdb3b"; HOST="https://api.hiro.so"
T0=time.time()
def enc_cp(name):
    nb=name.encode(); return "0x06"+"16"+HASH160+format(len(nb),"02x")+nb.hex()
POS=enc_cp("position-zest-v3")
def callread(contract, fn, args):
    url=f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
    body=json.dumps({"sender":DEP,"arguments":args}).encode()
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"sdao-probe3b/1.0","Accept":"application/json","Content-Type":"application/json"},method="POST")
    for a in range(3):
        try:
            with urllib.request.urlopen(req,timeout=20) as r: d=json.loads(r.read())
            return d.get("result") if d.get("okay") else {"error":str(d)[:160]}
        except Exception as e:
            if a==2: return {"exc":str(e)[:100]}
            time.sleep(0.4*(a+1))
def parse_u16(h):
    b=bytes.fromhex(h[2:]); return int.from_bytes(b[1:17],"big") if isinstance(h,str) and b[0]==0x01 else None
def parse_hp(h):
    if not isinstance(h,str) or not h.startswith("0x0c"): return None
    b=bytes.fromhex(h[2:]); n=int.from_bytes(b[1:5],"big"); i=5; out={}
    for _ in range(n):
        l=b[i]; i+=1; k=b[i:i+l].decode(); i+=l; t=b[i]; i+=1
        if t==0x01: out[k]=int.from_bytes(b[i:i+16],"big"); i+=16
        else: out[k]=None; i+=1
    return out
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"elapsed":0}
try:
    req=urllib.request.Request(HOST+"/v2/info",headers={"User-Agent":"x"}); info=json.loads(urllib.request.urlopen(req,timeout=20).read()); out["tip"]=info.get("stacks_tip_height")
except Exception as e: out["info_err"]=str(e)[:100]
N=parse_u16(callread("ststxbtc-tracking-data-v2","get-next-holder-index",[])) or 0
out["n_holders"]=N
out["cumm_reward"]=parse_u16(callread("ststxbtc-tracking-data-v2","get-cumm-reward",[]))
out["claims_enabled"]=callread("ststxbtc-tracking-v2","get-claims-enabled",[])
# stage 1: holder addresses
holders=[]; lock=threading.Lock()
def gh(i):
    r=callread("ststxbtc-tracking-data-v2","get-holders-index-to-address",["0x01"+format(i,"032x")])
    return i,r
with cf.ThreadPoolExecutor(max_workers=32) as ex:
    for i,r in ex.map(gh, range(N)):
        if isinstance(r,str) and r.startswith("0x05"): holders.append((i,r))
out["holders_found"]=len(holders); out["elapsed_s1"]=round(time.time()-T0)
# stage 2: holder-position for position-zest-v3
hits=[]; cnt=0
def gh2(ih):
    i,h=ih
    r=callread("ststxbtc-tracking-data-v2","get-holder-position",[h,POS])
    return i,h,parse_hp(r),r
with cf.ThreadPoolExecutor(max_workers=32) as ex:
    for i,h,hp,raw in ex.map(gh2, holders):
        cnt+=1
        if hp and (hp.get("amount") or 0)>0: hits.append({"idx":i,"holder":h,"hp":hp})
out["pos_hits_count"]=len(hits); out["pos_hits"]=hits[:300]; out["elapsed_s2"]=round(time.time()-T0)
for x in out["pos_hits"]:
    x["saved"]=callread("ststxbtc-tracking-v2","get-saved-rewards",[x["holder"],POS])
    x["pending"]=callread("ststxbtc-tracking-v2","get-pending-rewards",[x["holder"],POS])
out["elapsed"]=round(time.time()-T0)
os.makedirs("/tmp/out",exist_ok=True); json.dump(out,open("/tmp/out/probe3b.json","w"),indent=1)
print(json.dumps({k:out.get(k) for k in ("ts","tip","n_holders","holders_found","pos_hits_count","elapsed_s1","elapsed_s2","cumm_reward","claims_enabled")}))
print(json.dumps(out["pos_hits"][:10]))

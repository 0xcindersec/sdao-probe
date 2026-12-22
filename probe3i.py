import json, urllib.request, time, os, concurrent.futures as cf
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; HASH160="099fb88926d82f30b2f40eaf3ee423cb725bdb3b"; HOST="https://api.hiro.so"
T0=time.time()
def cp(name):
    nb=name.encode(); return "0x06"+"16"+HASH160+format(len(nb),"02x")+nb.hex()
POS=cp("position-zest-v3"); POS_HEX=POS[2:]
def u(n): return "0x01"+format(n,"032x")
def callread(contract, fn, args, raw=False):
    url=f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
    body=json.dumps({"sender":DEP,"arguments":args}).encode()
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"sdao-probe3i/1.0","Accept":"application/json","Content-Type":"application/json"},method="POST")
    for a in range(4):
        try:
            with urllib.request.urlopen(req,timeout=25) as r: txt=r.read()
            try: d=json.loads(txt)
            except Exception: return {"exc":"nonjson:"+txt[:80].decode("latin1")}
            if raw: return d
            return d.get("result") if d.get("okay") else {"error":str(d)[:160]}
        except Exception as e:
            if a==3: return {"exc":str(e)[:120]}
            time.sleep(1.5+2.5*a)
def parse_u(h):
    if isinstance(h,str) and h.startswith("0x"):
        b=bytes.fromhex(h[2:])
        if b[0]==0x01: return int.from_bytes(b[1:17],"big")
    return None
def enc_item(holder_hex):
    return "0c"+"00000002"+"06"+"686f6c646572"+holder_hex+"08"+"706f736974696f6e"+POS_HEX
def enc_list(hs):
    body="".join(enc_item(h[2:]) for h in hs)
    return "0x0b"+format(len(hs),"08x")+body
def parse_pending_list(h):
    if not (isinstance(h,str) and h.startswith("0x0b")): return None
    b=bytes.fromhex(h[2:]); n=int.from_bytes(b[1:5],"big"); i=5; out=[]
    for _ in range(n):
        t=b[i]; i+=1
        if t in (0x07,0x08) and b[i]==0x01:
            out.append((t==0x07, int.from_bytes(b[i+1:i+17],"big"))); i+=17
        else: out.append((None,None))
    return out
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
try:
    req=urllib.request.Request(HOST+"/v2/info",headers={"User-Agent":"x"}); i=json.loads(urllib.request.urlopen(req,timeout=20).read()); out["tip"]=i.get("stacks_tip_height")
except Exception as e: out["info_err"]=str(e)[:100]
out["cumm_reward"]=parse_u(callread("ststxbtc-tracking-data-v2","get-cumm-reward",[]))
out["claims_enabled"]=callread("ststxbtc-tracking-v2","get-claims-enabled",[])
N=parse_u(callread("ststxbtc-tracking-data-v2","get-next-holder-index",[])) or 0
out["n_holders"]=N
holders=[]
def gh(i):
    return i, callread("ststxbtc-tracking-data-v2","get-holders-index-to-address",[u(i)])
with cf.ThreadPoolExecutor(max_workers=12) as ex:
    for i,r in ex.map(gh, range(N)):
        if isinstance(r,str) and r.startswith("0x0a"): holders.append("0x"+r[4:])
out["holders_found"]=len(holders); out["elapsed_s1"]=round(time.time()-T0)
batches=[]; hits=[]; bool_errors=0
for bi in range(0,len(holders),25):
    batch=holders[bi:bi+25]
    r=callread("ststxbtc-tracking-v2","get-pending-rewards-many",[enc_list(batch)])
    parsed=parse_pending_list(r)
    if parsed is None:
        bool_errors+=1; batches.append({"from":bi,"n":len(batch),"raw":str(r)[:160]}); continue
    nz=[(batch[k],v) for k,(ok,v) in enumerate(parsed) if ok and v>0]
    batches.append({"from":bi,"n":len(batch),"nonzero":len(nz)})
    for h,v in nz: hits.append({"holder":h,"pending":v})
out["batch_errors"]=bool_errors; out["batches"]=batches; out["hits_count"]=len(hits); out["hits"]=hits[:200]
for x in out["hits"]:
    hp=callread("ststxbtc-tracking-data-v2","get-holder-position",[x["holder"],POS])
    x["hp_raw"]=hp
    x["saved"]=parse_u(callread("ststxbtc-tracking-v2","get-saved-rewards",[x["holder"],POS]))
    if isinstance(hp,str) and hp.startswith("0x0c"):
        b=bytes.fromhex(hp[2:]); n=int.from_bytes(b[1:5],"big"); i=5; d={}
        for _ in range(n):
            l=b[i]; i+=1; k=b[i:i+l].decode(); i+=l; t=b[i]; i+=1
            if t==0x01: d[k]=int.from_bytes(b[i:i+16],"big"); i+=16
            else: i+=1
        x["hp"]=d

# stage 3: full holder-position scan for positives (amount>0) + stored cumm
positives=[]; hp_err=0
def hp_one(h):
    return h, callread("ststxbtc-tracking-data-v2","get-holder-position",[h,POS])
pos_hp = {}
with cf.ThreadPoolExecutor(max_workers=12) as ex:
    for h,raw in ex.map(hp_one, holders):
        if isinstance(raw,str) and raw.startswith("0x0c"):
            pos_hp[h]=raw
        else: hp_err+=1
for h,raw in pos_hp.items():
    b=bytes.fromhex(raw[2:]); n=int.from_bytes(b[1:5],"big"); i=5; d={}
    for _ in range(n):
        l=b[i]; i+=1; k=b[i:i+l].decode(); i+=l; t=b[i]; i+=1
        if t==0x01: d[k]=int.from_bytes(b[i:i+16],"big"); i+=16
        else: i+=1
    if (d.get("amount") or 0)>0:
        positives.append({"holder":h,"amount":d.get("amount"),"stored_cumm":d.get("cumm-reward"),"stored_lt_188092":(d.get("cumm-reward") is not None and d.get("cumm-reward")<188092),"stored_ge_188092":(d.get("cumm-reward") is not None and d.get("cumm-reward")>=188092)})
out["hp_errors_stage3"]=hp_err; out["positives_count"]=len(positives); out["positives"]=positives[:300]
out["positives_lt_deact"]=[x for x in positives if x["stored_lt_188092"]]
out["positives_ge_deact"]=[x for x in positives if x["stored_ge_188092"]]

out["elapsed"]=round(time.time()-T0)
os.makedirs("/tmp/out",exist_ok=True); json.dump(out,open("/tmp/out/probe3f.json","w"),indent=1)
print(json.dumps({k:out.get(k) for k in ("ts","tip","n_holders","holders_found","batch_errors","hits_count","elapsed")}), flush=True)
print(json.dumps(out["hits"][:10])[:1500], flush=True)

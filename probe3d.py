import json, urllib.request, time, os
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; HASH160="099fb88926d82f30b2f40eaf3ee423cb725bdb3b"; HOST="https://api.hiro.so"
def cp(name):
    nb=name.encode(); return "0x06"+"16"+HASH160+format(len(nb),"02x")+nb.hex()
POS=cp("position-zest-v3")
def u(n): return "0x01"+format(n,"032x")
def callread(contract, fn, args):
    url=f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
    body=json.dumps({"sender":DEP,"arguments":args}).encode()
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"sdao-probe3d/1.0","Accept":"application/json","Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=25) as r: d=json.loads(r.read())
        return d if not d.get("okay") else {"okay":True,"result":d.get("result")}
    except Exception as e: return {"exc":str(e)[:160]}
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
h1=callread("ststxbtc-tracking-data-v2","get-holders-index-to-address",[u(1)]); out["idx1"]=h1
h2=callread("ststxbtc-tracking-data-v2","get-holders-index-to-address",[u(100)]); out["idx100"]=h2
def holder_arg(h):
    r=h.get("result","")
    return "0x"+r[4:] if r.startswith("0x0a") else None
for i,h in [("h1",h1),("h100",h2)]:
    ha=holder_arg(h); out["holder_arg_"+i]=ha
    if ha:
        out["hp_"+i]=callread("ststxbtc-tracking-data-v2","get-holder-position",[ha,POS])
        out["pending_"+i]=callread("ststxbtc-tracking-v2","get-pending-rewards",[ha,POS])
        out["saved_"+i]=callread("ststxbtc-tracking-v2","get-saved-rewards",[ha,POS])
        out["h2i_"+i]=callread("ststxbtc-tracking-data-v2","get-holders-address-to-index",[ha])
out["hp_dep"]=callread("ststxbtc-tracking-data-v2","get-holder-position",["0x0516"+HASH160,POS])
os.makedirs("/tmp/out",exist_ok=True); json.dump(out,open("/tmp/out/probe3d.json","w"),indent=1)
print(json.dumps(out)[:2000])

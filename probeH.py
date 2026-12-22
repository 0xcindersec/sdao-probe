import json, urllib.request, time, os
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; HASH160="099fb88926d82f30b2f40eaf3ee423cb725bdb3b"; HOST="https://api.hiro.so"
T0=time.time()
def cp(name):
    nb=name.encode(); return "0x06"+"16"+HASH160+format(len(nb),"02x")+nb.hex()
POS=cp("position-zest-v3")
C32="0123456789ABCDEFGHJKMNPQRSTVWXYZ"
def c32_to_hex(addr):
    s=addr.strip().upper()
    # Stacks c32 address may include prefix like 'SP' -> strip leading 'S' + version char? standard addr is c32 data itself starting with 'SP'
    n=0
    for ch in s:
        n=n*32+C32.index(ch)
    length=(len(s)*5+7)//8
    b=n.to_bytes(length,"big")
    if len(b)>21: b=b[-21:]
    return "0x05"+b.hex()
def callread(contract, fn, args):
    url=f"{HOST}/v2/contracts/call-read/{DEP}/{contract}/{fn}"
    body=json.dumps({"sender":DEP,"arguments":args}).encode()
    req=urllib.request.Request(url,data=body,headers={"User-Agent":"sdao-probeH/1.0","Accept":"application/json","Content-Type":"application/json"},method="POST")
    try:
        with urllib.request.urlopen(req,timeout=25) as r: d=json.loads(r.read())
        return d.get("result") if d.get("okay") else {"error":str(d)[:160]}
    except Exception as e: return {"exc":str(e)[:140]}
def get(u):
    req=urllib.request.Request(u,headers={"User-Agent":"sdao-probeH/1.0","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=25) as r: return r.read()
    except Exception as e: return ("ERR "+str(e)[:200]).encode()
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
for tok in ["SP3YCQZYWQR0CA6TT35301B28DV9D926VBZBBJWR7.vault-ststxbtc","SP2VCQJGH7PHP2DJK7Z0V48AGBHQAW3R3ZW1QF4N.zststxbtc-v2-token"]:
    raw=get(f"{HOST}/extended/v1/token/{tok}/holders?limit=200")
    try:
        j=json.loads(raw)
        hs=[x.get("address") for x in j.get("results",[])]
        out[tok]={"total":j.get("total"),"n":len(hs),"addresses":hs[:200]}
    except Exception as e:
        out[tok]={"raw":raw[:300].decode("latin1","replace")}
# for vault holders, query tracking
res=[]
vh=out.get("SP3YCQZYWQR0CA6TT35301B28DV9D926VBZBBJWR7.vault-ststxbtc",{}).get("addresses",[])
for addr in vh:
    hx=c32_to_hex(addr)
    hp=callread("ststxbtc-tracking-data-v2","get-holder-position",[hx,POS])
    pend=callread("ststxbtc-tracking-v2","get-pending-rewards",[hx,POS])
    saved=callread("ststxbtc-tracking-v2","get-saved-rewards",[hx,POS])
    res.append({"addr":addr,"hex":hx,"hp":hp,"pending":pend,"saved":saved})
out["holder_reads"]=res
out["elapsed"]=round(time.time()-T0)
os.makedirs("/tmp/out",exist_ok=True); json.dump(out,open("/tmp/out/probeH.json","w"),indent=1)
print(json.dumps(out)[:2500])

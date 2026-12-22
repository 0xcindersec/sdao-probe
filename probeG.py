import json, urllib.request, time, os
DEP="SP4SZE494VC2YC5JYG7AYFQ44F5Q4PYV7DVMDPBG"; HOST="https://api.hiro.so"
out={"ts":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())}
def get(u):
    req=urllib.request.Request(u,headers={"User-Agent":"sdao-probeG/1.0","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=25) as r: return r.read().decode("utf-8","replace")
    except Exception as e: return "ERR "+str(e)[:160]
out["position_zest_v3_source"]=get(f"{HOST}/v2/contracts/source/{DEP}/position-zest-v3")
out["position_zest_v2_source"]=get(f"{HOST}/v2/contracts/source/{DEP}/position-zest-v2")
os.makedirs("/tmp/out",exist_ok=True); json.dump(out,open("/tmp/out/probeG.json","w"),indent=1)
print(json.dumps(out)[:1500])

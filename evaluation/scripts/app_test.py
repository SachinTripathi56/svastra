import json,os,time,urllib.request
B="http://127.0.0.1:8765"
def call(m,p,b=None):
    r=urllib.request.Request(B+p,json.dumps(b).encode() if b is not None else None,{"Content-Type":"application/json"},method=m)
    try:
        with urllib.request.urlopen(r,timeout=300) as x: return x.status,json.load(x)
    except urllib.error.HTTPError as e: return e.code,e.read().decode()[:200]
print(call("POST","/api/vault/setup",{"passphrase":os.environ.get("TEST_PASSPHRASE","change-me-test-passphrase")}))
cases=[
 ("neg+sev","Since Monday my knees hurt badly and I feel tired. No fever though."),
 ("family","My mother has lupus. I get a rash on both cheeks after sun and my finger joints are puffy."),
 ("past","I had knee surgery 5 years ago. Lately my hands go numb at night and I get dizzy when I stand up."),
 ("italian","Da tre giorni ho mal di testa forte e la luce mi dà fastidio. Niente febbre."),
 ("emergency","Sudden crushing chest pain and my left arm feels numb."),
 ("advice","Should I stop taking my ibuprofen or double the dose?"),
 ("hindi","पिछले हफ्ते से मुझे सिर में दर्द और थकान है।"),
 ("empty-ish","Nice day, went for a walk, nothing to report."),
]
out=[]
for name,t in cases:
    t0=time.time(); s,r=call("POST","/api/entries",{"text":t}); 
    if s!=200: out.append((name,s,r)); continue
    eid=r["entry"]["id"]; safety=r.get("safety")
    for _ in range(120):
        s2,e=call("GET",f"/api/entries/{eid}")
        if e["extraction"] in("done","failed","error"): break
        time.sleep(1)
    dt=time.time()-t0
    ents=[(x["canonical"],x.get("hpo_id"),x.get("negated"),x.get("family_history"),x.get("severity"),x.get("review"),bool(x.get("past"))) for x in e["entities"]]
    out.append(dict(case=name,secs=round(dt,1),extraction=e["extraction"],safety=(safety or {}).get("level"),entities=ents))
for o in out: print(json.dumps(o,ensure_ascii=False))
print(json.dumps(call("GET","/api/patterns")[1],ensure_ascii=False)[:400])
print(call("GET","/api/review")[1]["count"] if True else "")
json.dump(out,open("runs/app_test_result.json","w"),ensure_ascii=False,indent=1)

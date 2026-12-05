import json, os, pathlib, sys, urllib.request, urllib.parse, re, hashlib
from pathlib import Path
root=Path.cwd()
tmp=Path(os.environ["RUNNER_TEMP"])
sys.path.insert(0,str(root/"engine/builder"))
import source_acceptance as m
p=root/"skills/authored/user-collaboration-profile-composer"
contract=json.loads((tmp/"composer-source-contract-candidate.json").read_text())
assert len(contract["source_blobs"])==43 and len(contract["cases"])==30
for host in m.compat.HOSTS:
    report=m.plan(contract,p,host)
    q=report["plan"]
    assert len(q["cases"])==30 and {c["status"] for c in q["cases"]}=={"NOT_RUN"}
    assert q["script_resource_coverage"]==["personality-assessment/scripts/score.py"]
    assert not q["host_execution_observed"] and not q["consumer_accepted"]
    print("PASS: canonical source acceptance plan",host,report["plan_sha256"],"30 cases NOT_RUN")
for mutate in ("missing-nested","missing-resource","missing-dependency","bad-pin"):
    c=json.loads(json.dumps(contract))
    if mutate=="missing-nested":
        c["cases"]=[x for x in c["cases"] if x["id"]!="nested-personality-assessment"]
    elif mutate=="missing-resource":
        c["cases"]=[x for x in c["cases"] if x["id"]!="optional-scorer"]
    elif mutate=="missing-dependency":
        next(x for x in c["cases"] if x["id"]=="scorer-unavailable").pop("resource_paths")
    else: c["source_blobs"]["SKILL.md"]="0"*40
    try: m.plan(c,p,"openai-codex")
    except ValueError as e: print("PASS: rejected",mutate,str(e))
    else: raise AssertionError("mutation passed: "+mutate)
# Verify public routes separately from author candidate qualification.
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Skillz-readonly-public-qualification"})
    with urllib.request.urlopen(req,timeout=20) as resp:
        data=resp.read(4*1024*1024+1)
        assert len(data)<=4*1024*1024 and resp.status==200
        return data,resp.geturl()
try:
    home,homeurl=fetch("https://knapp-kevin.github.io/skillz/")
    match=re.search(r'url=([^"<>;]+)',home.decode(),re.I)
    site=urllib.parse.urljoin(homeurl,match.group(1).strip()) if match else homeurl
    page,site=fetch(site)
    assert b"catalog.js" in page and b"app.js" in page
    catalog,_=fetch(urllib.parse.urljoin(site,"catalog.js"))
    app,_=fetch(urllib.parse.urljoin(site,"app.js"))
    d=json.loads(catalog.decode().removeprefix("globalThis.SKILLZ_SNAPSHOT = ").strip().removesuffix(";"))
    assert b"raw.githubusercontent.com/Knapp-Kevin/skillz/main/registry/" in app
    prefix="https://raw.githubusercontent.com/Knapp-Kevin/skillz/"
    for name in ("authored-skills-index.json","governed-review-name-index.json"):
        raw,_=fetch(prefix+"9e5fe1a45ef7d921339c47cbb54e01db85203e00/registry/"+name)
        latest,_=fetch(prefix+"main/registry/"+name)
        assert raw==latest==(root/"registry"/name).read_bytes(),name
        print("PASS: anonymous current and pinned registry bytes",name,hashlib.sha256(raw).hexdigest())
    expected={"communication-style-assessment":"1.0.0","personality-assessment":"1.0.0","motivation-focus-assessment":"1.0.0","technical-competency-calibration":"1.3.0"}
    rows={x["id"]:x.get("package_version") for x in d["authored"]["skills"]}
    print("PUBLIC_WORKBENCH_SOURCE",json.dumps({"url":site,"index_revision":d.get("index_revision"),"bundled_authored":len(rows),"assessment_rows":{n:rows.get(n) for n in expected},"default_catalog_current":all(rows.get(n)==v for n,v in expected.items()),"refresh_source_verified":True,"browser_interaction":"NOT_RUN"}))
except Exception as e:
    print("PUBLIC_WORKBENCH_READBACK_HOLD",type(e).__name__,str(e))

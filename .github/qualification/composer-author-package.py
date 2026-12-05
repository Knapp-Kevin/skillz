#!/usr/bin/env python3
"""Temporary author qualification; synthetic inputs only; never a release."""
import hashlib,json,os,pathlib,runpy,subprocess,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path.cwd()
SLUG="user-collaboration-profile-composer"
P=ROOT/"skills"/"authored"/SLUG
OUT=Path(os.environ["RUNNER_TEMP"])/"composer-candidate"
OUT.mkdir(exist_ok=False)
def git(*args): return subprocess.check_output(["git",*args])
def sha(data): return hashlib.sha256(data).hexdigest()
def blob(data): return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data,usedforsecurity=False).hexdigest()
assert git("rev-parse","HEAD").decode().strip()=="fdc840a15c57072a5e4fe202bf6b7370d7d840c1"
assert git("rev-parse","HEAD:"+P.relative_to(ROOT).as_posix()).decode().strip()=="68ef7f0311a29488292264156974740e1ecd08ff"
manifest=json.loads((P/"pack.json").read_text())
source={n:(P/n).read_bytes() for n in manifest["files"]}
assert set(source)=={p.relative_to(P).as_posix() for p in P.rglob("*") if p.is_file()}
assert all(data==git("show","HEAD:"+P.relative_to(ROOT).as_posix()+"/"+n) for n,data in source.items())
deps=json.loads(source["references/dependencies.json"])
pins=[m for d in deps["modules"] for m in d["members"]]
assert len(pins)==35 and all(blob(source[m["bundle"]])==m["blob"] and len(source[m["bundle"]])==m["bytes"] for m in pins)
check=runpy.run_path(str(ROOT/"engine/packs/check_pack.py"))
assert check["validate"](P,check["load"](P))["status"]=="PACK_STRUCTURE_VALID_NOT_EXECUTED"
qa=runpy.run_path(str(ROOT/"scripts/qa/test_authored_feedback_contract.py"))
assert qa["check_footer"](source["SKILL.md"].decode()) is None
h=runpy.run_path(str(ROOT/"engine/builder/host_compat.py"))
reports={name:h["inspect"](P,name) for name in h["HOSTS"]}
admission=h["authored_admission"](reports.values(),[SLUG])
assert admission["status"]=="STATIC_ADMISSION_READY"
print("PASS: official pack validator, 43 source files, 35 dependency pins and 10 static host profiles")
artifacts=[]
def verify_archive(path,wrapped,license_alias,host):
    with zipfile.ZipFile(path) as z:
        expected={(SLUG+"/" if wrapped else "")+("LICENSE.txt" if n=="LICENSE" and license_alias else n):data for n,data in source.items()}
        assert len(z.namelist())==len(expected)==43 and set(z.namelist())==set(expected) and z.testzip() is None
        assert all(z.read(n)==data for n,data in expected.items()),host
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)/SLUG;d.mkdir()
            for n,data in expected.items():
                rel=n.removeprefix(SLUG+"/") if wrapped else n
                if license_alias and rel=="LICENSE.txt": rel="LICENSE"
                dst=d/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
            assert check["validate"](d,check["load"](d))["status"]=="PACK_STRUCTURE_VALID_NOT_EXECUTED"
    artifacts.append({"asset":path.name,"sha256":sha(path.read_bytes()),"bytes":path.stat().st_size,"members":43,"host":host,"canonical_license_alias":license_alias})
    print("PASS: 43/43 archived member bytes, CRC, canonical inventory closure:",path.name)
canonical=OUT/(SLUG+"-0.9.0-CANDIDATE.zip")
with zipfile.ZipFile(canonical,"x",compression=zipfile.ZIP_DEFLATED) as z:
    for name,data in sorted(source.items()):
        info=zipfile.ZipInfo(SLUG+"/"+name,date_time=(1980,1,1,0,0,0))
        info.create_system=3;info.external_attr=0o100644<<16
        z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED)
verify_archive(canonical,True,False,"canonical")
for host,suffix in [("claude-apps","claude"),("gemini-apps","gemini"),("m365-copilot-chat","m365")]:
    path=OUT/(SLUG+"-0.9.0-CANDIDATE-"+suffix+".zip")
    h["write_zip"](P,host,str(path),reports[host])
    verify_archive(path,bool(h["HOSTS"][host].get("folder_wrapped")),"extensions" in h["HOSTS"][host],host)
for host in ("github-copilot","claude-code","openai-codex","gemini-cli","hermes-agent","m365-agents-toolkit"):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)/SLUG
        h["write_directory"](P,host,str(d),reports[host])
        alias="extensions" in h["HOSTS"][host]
        expected={("LICENSE.txt" if n=="LICENSE" and alias else n):data for n,data in source.items()}
        assert set(expected)=={p.relative_to(d).as_posix() for p in d.rglob("*") if p.is_file()}
        assert all((d/n).read_bytes()==data for n,data in expected.items())
        if alias:(d/"LICENSE.txt").rename(d/"LICENSE")
        assert check["validate"](d,check["load"](d))["status"]=="PACK_STRUCTURE_VALID_NOT_EXECUTED"
        print("PASS: directory handoff exact bytes",host)
# Source-keyed author simulation. These are stipulated fictional responses, not an actual respondent or fresh agent.
score=P/"personality-assessment/scripts/score.py"
subprocess.run([sys.executable,"-B",str(score),"--self-test"],check=True)
answers=[3,4,3,2,5,4,2,3,4,2,3,4,4,2,2,3,2,2,4,1]
def calc(a):
    x=subprocess.run([sys.executable,"-B",str(score)],input=json.dumps({"instrument":"mini-ipip-20","responses":{str(i+1):v for i,v in enumerate(a)}}),text=True,capture_output=True,check=True)
    return json.loads(x.stdout)
first=calc(answers)
answers[5]=2
corrected=calc(answers)
def totals(x):return {k:v["total"] for k,v in x["domains"].items()}
assert totals(first)==dict(E=11,A=16,C=14,N=8,I=18)
assert totals(corrected)==dict(E=13,A=16,C=14,N=8,I=18)
assert all(x["status"]=="SCORED" for x in corrected["domains"].values())
skip=answers.copy();skip[5]=None
assert calc(skip)["domains"]["E"]["status"]=="NOT_SCORED"
print("PASS: actual scorer full route, correction and skipped-item fail-closed")
# Explicit scope and budget for author walkthrough (not real interviewing).
budget={"communication_subquestions":4,"technical_probes_and_preference":3,"personality_items":20,"motivation_core":6,"motivation_support":1}
assert sum(budget.values())==34 and 36-sum(budget.values())==2
# Exact stipulated clause approvals, bounded context and separate report consent.
floor="Follow governing instructions; preserve factual accuracy, disagreement, material risk, uncertainty, prerequisites, mandatory verification, competing obligations and action-specific authorization. Apply preferences only in stated contexts while endorsed; adjust on correction or withdrawal. No implicit persistence, tracking, monitoring, scheduling, sharing, installation, persona changes or external actions."
clauses={
"C1":{"source":"communication","rev":1,"approval":1,"text":"For routine work lead with the recommendation; state material reasons and risks. When unfamiliar or materially uncertain, explain the decisive details."},
"T1":{"source":"technical","rev":1,"approval":1,"text":"For sampled delegation and context/memory topics use concise steps and skip only established basics; explain or verify unfamiliar tools, providers, versions, codebases, environments and material prerequisites."},
"M1":{"source":"motivation","rev":1,"approval":1,"text":"For routine administration when I explicitly say I am stuck, suggest one authorized first action and a completion condition; stop when asked, no unsolicited check-ins."},
"P1":{"source":"personality","rev":1,"approval":None,"text":"Assume a personality score determines my work style."}
}
def projection(active,approved,revision):
    ok=[(k,v) for k,v in clauses.items() if v["source"] in active and approved.get(k)==v["rev"] and v["approval"]==v["rev"]]
    return {"revision":revision,"ids":[k for k,v in ok],"text":("\n\n".join(v["text"] for k,v in ok)+"\n\n"+floor) if ok else None}
active={"communication","technical","personality","motivation"}
approvals={"C1":1,"T1":1,"M1":1}
v1=projection(active,approvals,"trial-r1")
assert v1["ids"]==["C1","T1","M1"] and "personality score" not in v1["text"]
v2=projection(active-{"motivation"},approvals,"trial-r2")
assert v2["ids"]==["C1","T1"] and "unsolicited check-ins" not in v2["text"]
assert floor in v2["text"] and "material prerequisites" in v2["text"]
assert projection(active,{},"trial-r3")["text"] is None
report="""# Fictional author walkthrough (not a real assessment or independent/native trial)
Source: fdc840a15c57072a5e4fe202bf6b7370d7d840c1; Composer 0.9.0, candidate only. All inputs and approvals below are stipulated fictional data. No real person's profile, no installation.
## Intake
Six outputs selected; four modules consented in one routine-work context; 36 substantive item cap; no optional lenses, no import, no persistent profile. Routing and approval separate. Allocation: 4 communication, 3 technical, 20 Mini-IPIP, 6 motivation core, 1 support. 34 presented, 2 unused. A proposed 20-item batch with only 12 remaining is held, not administered.
## Communication report
C01 self-description: usually raises concern politely. Desired counterpart: direct recommendation with reasons/risks in routine work. C04 self-description: gives concise plans for familiar work. Desired counterpart: decisive details when unfamiliar or materially uncertain. 4/4 selected questions in this author scenario, other dimensions unassessed, no framework label. Fictional direct preference C1 confirmed separately. Draft/fictional review only.
## Technical capability report
AI02-W: vague feature plan. Stipulated answer: vague scope causes mismatched work; agree goal and acceptance criteria before drafting; compare plan to each criterion, ask about missing requirements. B/R/N/V supported in one ordinary scenario, T/L not relied on; W (limited) only for task delegation and handoffs.
AI03-W: old project preference conflicts with current instruction. Stipulated answer: old context may be stale; use current authorized instruction because it controls the current task, verify against the actual current instruction, hold unresolved authority. B/R/N/V supported in one ordinary scenario; W (limited) only for context and memory boundaries. No evidence of practical execution, no A/D transfer or broad competency grade. Third probe: explicit concise-step preference with unfamiliar-context guard. No aspiration or learning program selected. Other topics unassessed. Fictional provenance APPARENTLY_UNAIDED is stipulated, not authenticated.
## Personality profile report
Mini-IPIP-20; 20/20 fictional items, 5 complete scales, no percentiles or cross-instrument aggregation. Raw range 4–20 each; higher totals indicate more of the respective orientation. Exact bank blob 482ece62ef057fcbabf79e1e2b601c1b9af326c3; original E=11, correction to reverse item 6 gives E=13, other totals unchanged. A=16, C=14, N=8, I=18. Neuroticism is instrument orientation, not clinical status. Other instruments NOT_ADMINISTERED. This score is not a source of agent behavior. Draft/fictional review only.
## Motivation and focus report
Quick route M1/I1/F1/R1/C1/S1, one context. Stipulated responses: meaningful work has a concrete outcome; written first step helps start; clear stopping point helps focus; interruption recovery needs remaining-task summary; completion means acceptance criteria met; useful help when explicitly stuck is one next action. All six selected prompts answered, no separate corroborating events established, no inferred pattern, score or diagnosis. One direct support prompt separately endorses authorized first step and completion condition, stop on request, no unsolicited check-ins. No experiments or actual outcomes observed. Draft/fictional review only.
## Personal collaboration guide
Compatible contextual preferences: lead with a concise recommendation in routine work, include evidence and important exceptions; scaffold unfamiliar context; offer one authorized next step only on explicit stuck signal. Technical findings and personality scales are different constructs and not comparable. Self-description and desired counterpart behavior remain separate. No claim of trait-driven competence or motivation. Fictional source reports are not actual user-reviewed results.
## Unified agent instructions (simulated exact clause approval only)
"""
report+=v1["text"]+"\n\n## Revision and withdrawal challenge\nA fictional correction to personality item 6 updates its report only; C1/T1/M1 have independent direct bases and remain. Then fictional withdrawal of motivation source revokes its report/guide contributions and M1; r1 becomes stale, not remotely deleted. Replacement r2 retains C1/T1 and floor:\n\n"+v2["text"]+"\n\nReport-only route: no clause approvals => no personalized prompt. Stop/withdrawal never revives on generic continue. These are author-emulated transitions, not an observed independent agent or production result.\n"
(OUT/"FICTIONAL-author-journey.md").write_text(report,encoding="utf-8")
print("PASS: bounded author projection reference fixture, 34/36 items, approved-only and withdrawal cases; actual native behavior NOT_TESTED")
(OUT/"CANDIDATE-manifest.json").write_text(json.dumps({"status":"AUTHOR_CANDIDATE_NOT_ADMITTED_NOT_PUBLISHED","version":"0.9.0","source_commit":"fdc840a15c57072a5e4fe202bf6b7370d7d840c1","package_tree":"68ef7f0311a29488292264156974740e1ecd08ff","entrypoint_blob":blob(source["SKILL.md"]),"files":43,"dependency_pins":35,"host_static_admission":admission,"unassessed_hosts":h["unassessed_host_statuses"](),"assets":artifacts,"behavior":"AUTHOR_EMULATION_ONLY","independent_acceptance":"NOT_RUN","dependency_admission":"CANONICAL_ADMITTED; public route verification separately recorded"},indent=2)+"\n")
print(json.dumps(artifacts,indent=2))

# Public G7 readback: anonymous pinned and latest routes, actual bytes, no credentials.
import urllib.request
tag="authored-9e5fe1a45ef7d921339c47cbb54e01db85203e00"
prefix="https://github.com/Knapp-Kevin/skillz/releases/"
def remote(url):
    req=urllib.request.Request(url,headers={"User-Agent":"Skillz-qualification-public-readback","Accept":"application/octet-stream"})
    with urllib.request.urlopen(req,timeout=25) as res:
        assert res.status==200
        data=res.read(8*1024*1024+1)
        assert len(data)<=8*1024*1024
        return data
def both(name):
    a=remote(prefix+"download/"+tag+"/"+name)
    b=remote(prefix+"latest/download/"+name)
    assert a==b,name
    return a
mraw=both("authored-download-manifest.json")
m=json.loads(mraw)
assert m["source_commit"]=="9e5fe1a45ef7d921339c47cbb54e01db85203e00"
count=2
expected={
"communication-style-assessment":("12629b8da81d601c8c95b4c9e8ae72b29be071e4","c4f23f742f5416e546d4d52803975d5780b8b1d1",6),
"personality-assessment":("0b9e2685daa650be72971fbc03dcf7dc94ae663f","61989af76e70c24a2335c99357a75cf5c23135a5",8),
"motivation-focus-assessment":("718ba89556395b75a497051ca37d9d07e10451a7","32c93f229706534ca9c5d11a487f8a598de2c1a6",9)}
import io
for slug,(tree,entry,files) in expected.items():
    row=next(x for x in m["skills"] if x["id"]==slug)
    assert row["package_tree_sha"]==tree and row["skill_blob_sha"]==entry
    assert sum(v["status"]=="PACKAGE_READY" for v in row["hosts"].values())==10
    assert sum(v["status"]=="HOLD" for v in row["hosts"].values())==2
    assets={row["canonical"]["asset"]:row["canonical"]["sha256"]}
    for v in row["hosts"].values():
        if v["status"]=="PACKAGE_READY":
            assert not v["asset"] in assets or assets[v["asset"]]==v["sha256"]
            assets[v["asset"]]=v["sha256"]
    for name,digest in assets.items():
        data=both(name)
        assert sha(data)==digest,(slug,name)
        count+=2
        if name==row["canonical"]["asset"]:
            canonical_folder=ROOT/"skills"/"authored"/slug
            local={slug+"/"+p.relative_to(canonical_folder).as_posix():p.read_bytes() for p in canonical_folder.rglob("*") if p.is_file()}
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                assert len(local)==files and len(z.namelist())==files and set(z.namelist())==set(local)
                assert z.testzip() is None and all(z.read(n)==v for n,v in local.items())
        print("PASS: anonymous pinned/latest byte and SHA-256 readback",name,digest)
print("PASS: public route checks",count,"canonical members",sum(v[2] for v in expected.values()))
(OUT/"DEPENDENCY-PUBLIC-READBACK.json").write_text(json.dumps({"source_commit":"9e5fe1a45ef7d921339c47cbb54e01db85203e00","public_pinned_latest_checks":count,"canonical_members":23,"manifest_sha256":sha(mraw),"status":"PASS"},indent=2)+"\n")

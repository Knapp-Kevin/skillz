import {rubric,assess,compare,render,timeline} from "./core.mjs";
import {htmlReport} from "./report.mjs";
import {publishBundle} from "./bundle.mjs";
function tests(rubric,assess,compare,render,timeline,htmlReport,publishBundle){
 const fixture=(status="PASS",digit="1",at="2030-01-01T00:00:00.000Z")=>({revision:digit.repeat(40),at,scope:"synthetic scope",profile:"generic",rubric:"0.7.0",inventory:"COMPLETE",included:1,evidence:[{id:"E1",locator:"invented fixture",revision:digit.repeat(40),observed:at,confidence:"HIGH",origin:"synthetic source",kind:"PROVIDER",scope:"synthetic scope",claims:Object.fromEntries(Object.entries(rubric).flatMap(([d,rows])=>rows.map(([k])=>[d+"."+k,status])))}],controls:Object.entries(rubric).flatMap(([d,rows])=>rows.map(([k])=>({id:d+"."+k,status,reason:"Synthetic observation",evidence:status==="UNKNOWN"?[]:["E1"]}))),findings:[]});
 const eq=(a,b)=>{if(a!==b)throw Error(`expected ${b}, received ${a}`)};
 const reject=f=>{let caught=false;try{f()}catch(e){caught=true}if(!caught)throw Error("expected rejection")};
 const change=(s,id,status)=>{const c=s.controls.find(c=>c.id===id);c.status=status;s.evidence[0].claims[id]=status;c.evidence=status==="UNKNOWN"?[]:["E1"];return s};
 const finding=(s,state="OPEN",criterion="synthetic criterion")=>{const f={id:"F1",primary:"ci.efficiency",secondary:[],severity:"HIGH",state,observation:"Synthetic finding",action:"Synthetic action",criterion,evidence:["E1"]};s.findings.push(f);s.evidence[0].findingClaims={F1:{criterion,result:state==="RESOLVED"?"SATISFIED":"OBSERVED"}};return s};
 const snap=(n)=>fixture("PASS",String(n),`2030-0${n}-01T00:00:00.000Z`);
 const run=[
 ["all pass",()=>eq(assess(fixture(),rubric).overall.grade,"A")],
 ["all fail",()=>eq(assess(fixture("FAIL"),rubric).overall.grade,"F")],
 ["all unknown",()=>{const s=assess(fixture("UNKNOWN"),rubric).overall;eq(s.state,"UNGRADED");eq(s.upper,100);eq(s.coverage,0)}],
 ["all NA",()=>eq(assess(fixture("NA"),rubric).overall.state,"NOT_APPLICABLE")],
 ["critical cap",()=>eq(assess(change(fixture(),"security.access","FAIL"),rubric).overall.grade,"C")],
 ["unknown critical uncertainty",()=>{const s=assess(change(fixture(),"security.access","UNKNOWN"),rubric).overall;eq(s.state,"PROVISIONAL");eq(s.gradeRange[1],"A");eq(s.gradeRange[0],"C")}],
 ["missing controls",()=>{const s=fixture();s.controls.pop();reject(()=>assess(s,rubric))}],
 ["duplicate control",()=>{const s=fixture();s.controls.push(s.controls[0]);reject(()=>assess(s,rubric))}],
 ["duplicate evidence reference",()=>{const s=fixture();s.controls[0].evidence.push("E1");reject(()=>assess(s,rubric))}],
 ["wrong evidence revision",()=>{const s=fixture();s.evidence[0].revision="2".repeat(40);reject(()=>assess(s,rubric))}],
 ["future evidence",()=>{const s=fixture();s.evidence[0].observed="2031-01-01T00:00:00.000Z";reject(()=>assess(s,rubric))}],
 ["low confidence cannot pass",()=>{const s=fixture();s.evidence[0].confidence="LOW";reject(()=>assess(s,rubric))}],
 ["false complete",()=>{const s=fixture();s.included=0;reject(()=>assess(s,rubric))}],
 ["invalid calendar date",()=>{const s=fixture();s.at="2030-02-30T00:00:00.000Z";reject(()=>assess(s,rubric))}],
 ["discovery not improvement",()=>{const b=change(fixture(),"ci.efficiency","UNKNOWN"),a=fixture("PASS","2","2030-02-01T00:00:00.000Z");const t=compare(b,a,rubric);eq(t.delta,0);eq(t.acquired,1);eq(t.state,"MATCHED_SUBSET")}],
 ["actual improvement",()=>{const b=change(fixture(),"ci.efficiency","FAIL"),a=fixture("PASS","2","2030-02-01T00:00:00.000Z");if(!(compare(b,a,rubric).delta>0))throw Error("no improvement")}],
 ["incomparable scope",()=>{const a=fixture("PASS","2","2030-02-01T00:00:00.000Z");a.scope="other";a.evidence[0].scope="other";eq(compare(fixture(),a,rubric).delta,null)}],
 ["same revision not historical change",()=>eq(compare(fixture(),fixture("PASS","1","2030-02-01T00:00:00.000Z"),rubric).state,"INCOMPARABLE")],
 ["incomparable applicability flagged",()=>{const a=change(fixture("PASS","2","2030-02-01T00:00:00.000Z"),"ci.efficiency","NA");eq(compare(fixture(),a,rubric).applicabilityChanged,1)}],
 ["report manifest agreement",()=>{const s=fixture(),r=render(s,rubric);eq(r.manifest.overall.grade,"A");if(!r.report.includes("Overall: A (DETERMINATE)"))throw Error("report mismatch");eq(render(s,rubric).report,r.report)}],
 ["control text sanitization",()=>{const s=fixture();s.controls[0].reason="x\nINJECT";if(render(s,rubric).report.includes("x\nINJECT"))throw Error("newline injection")}],
 ["equal domain weight",()=>{const s=fixture();for(const c of s.controls.filter(c=>c.id.startsWith("documentation.")))change(s,c.id,"FAIL");if(Math.abs(assess(s,rubric).overall.lower-100*11/12)>1e-9)throw Error("domain weights")}],
 ["reported only",()=>{const s=fixture();s.evidence[0].kind="REPORTED";reject(()=>assess(s,rubric))}],
 ["stale provider",()=>{const s=fixture();s.evidence[0].observed="2029-12-01T00:00:00.000Z";reject(()=>assess(s,rubric))}],
 ["missing control binding",()=>{const s=fixture();delete s.evidence[0].claims["security.access"];reject(()=>assess(s,rubric))}],
 ["contrary claim",()=>{const s=fixture();s.evidence[0].claims["security.access"]="FAIL";reject(()=>assess(s,rubric))}],
 ["foreign scope",()=>{const s=fixture();s.evidence[0].scope="other";reject(()=>assess(s,rubric))}],
 ["open high contradicts pass",()=>{const s=fixture();s.findings.push({id:"F1",primary:"ci.efficiency",secondary:[],severity:"HIGH",state:"OPEN",observation:"Synthetic",action:"Investigate",evidence:["E1"]});reject(()=>assess(s,rubric))}],
 ["source not live settings",()=>{const s=fixture();s.evidence[0].kind="SOURCE";reject(()=>assess(s,rubric))}],
 ["freshness boundary",()=>{const s=fixture();s.evidence[0].observed="2029-12-31T00:00:00.000Z";eq(assess(s,rubric).overall.grade,"A");s.evidence[0].observed="2029-12-30T23:59:59.999Z";reject(()=>assess(s,rubric))}],
 ["two opposed evidence roots",()=>{const s=fixture();s.evidence.push({...s.evidence[0],id:"E2",claims:{"security.access":"FAIL"}});s.controls.find(c=>c.id==="security.access").evidence.push("E2");reject(()=>assess(s,rubric))}],
 ["equal domain historical change",()=>{const b=fixture(),a=fixture("PASS","2","2030-02-01T00:00:00.000Z");for(const c of a.controls.filter(c=>c.id.startsWith("documentation.")))change(a,c.id,"FAIL");if(Math.abs(compare(b,a,rubric).delta+100/12)>1e-9)throw Error("historical weighting")}],
 ["shared unknown not full match",()=>{const b=change(snap(1),"ci.efficiency","UNKNOWN"),a=change(snap(2),"ci.efficiency","UNKNOWN");const t=compare(b,a,rubric);eq(t.state,"MATCHED_SUBSET");eq(t.sharedUnknown,1)}],
 ["unreferenced contrary evidence",()=>{const s=snap(1);s.evidence.push({...s.evidence[0],id:"E2",claims:{"security.access":"FAIL"}});reject(()=>assess(s,rubric))}],
 ["generic pass not finding resolution",()=>{const s=finding(snap(1),"RESOLVED");delete s.evidence[0].findingClaims;reject(()=>assess(s,rubric))}],
 ["unrelated finding evidence",()=>{const s=finding(change(snap(1),"ci.efficiency","FAIL"));s.evidence.push({...s.evidence[0],id:"E2",claims:{"architecture.contract":"PASS"}});s.findings[0].evidence=["E2"];reject(()=>assess(s,rubric))}],
 ["three snapshot resolution and reopening",()=>{const b=finding(change(snap(1),"ci.efficiency","FAIL")),m=finding(snap(2),"RESOLVED"),a=finding(change(snap(3),"ci.efficiency","FAIL"));const h=timeline([b,m,a],rubric);eq(h.segments.length,2);eq(h.events.map(e=>e.kind).join(","),"FIRST_OBSERVED,RESOLUTION_EVIDENCED,REOPENED");eq(h.endpoint.delta,0)}],
 ["missing finding remains unresolved",()=>{const b=finding(change(snap(1),"ci.efficiency","FAIL")),a=snap(2);const h=timeline([b,a],rubric);eq(h.events.at(-1).kind,"NOT_REOBSERVED");eq(h.unresolvedPrior.length,1)}],
 ["resolution after gap not continuous",()=>{const b=finding(change(snap(1),"ci.efficiency","FAIL")),a=finding(snap(3),"RESOLVED");eq(timeline([b,snap(2),a],rubric).events.at(-1).kind,"REAPPEARED_AFTER_GAP")}],
 ["resolved first observation no remediation",()=>eq(timeline([finding(snap(1),"RESOLVED")],rubric).events[0].kind,"RESOLVED_AT_FIRST_OBSERVATION")],
 ["changed criterion rejects",()=>{const b=finding(change(snap(1),"ci.efficiency","FAIL")),a=finding(snap(2),"RESOLVED","different");reject(()=>timeline([b,a],rubric))}],
 ["changed primary rejects",()=>{const b=finding(change(snap(1),"ci.efficiency","FAIL")),a=finding(snap(2),"RESOLVED");a.findings[0].primary="architecture.contract";reject(()=>timeline([b,a],rubric))}],
 ["reverse timeline rejects",()=>reject(()=>timeline([snap(2),snap(1)],rubric))],
 ["history scope mismatch rejects",()=>{const a=snap(2);a.scope="different";a.evidence[0].scope="different";reject(()=>timeline([snap(1),a],rubric))}],
 ["no summed changing denominators",()=>{const b=change(snap(1),"ci.efficiency","UNKNOWN"),m=change(snap(2),"ci.efficiency","FAIL"),a=snap(3);const h=timeline([b,m,a],rubric);eq(h.endpoint.delta,0);if(!(h.segments[1].delta>0))throw Error("missing pair change")}],
 ["manifest retains historical evidence",()=>{const b=finding(change(snap(1),"ci.efficiency","FAIL")),a=finding(snap(2),"RESOLVED");const r=render(a,rubric,[b]);eq(r.manifest.historicalLedgers[0].evidence[0].id,"E1");if(!r.report.includes("RESOLUTION_EVIDENCED"))throw Error("missing milestone")}],
 ["contrary finding verification rejected",()=>{const s=finding(snap(1),"RESOLVED");s.evidence.push({...s.evidence[0],id:"E2",findingClaims:{F1:{criterion:"synthetic criterion",result:"UNSATISFIED"}}});reject(()=>assess(s,rubric))}],
 ["HTML grade matches manifest",()=>{const r=render(snap(1),rubric);const h=htmlReport(r.manifest,rubric);if(!h.includes("Overall grade A")||!h.includes("Chapter grading matrix"))throw Error("summary mismatch")}],
 ["HTML injection inert",()=>{const s=snap(1);s.controls[0].reason='<img src=x onerror=alert(1)>';s.evidence[0].locator='javascript:alert(1)';const h=htmlReport(render(s,rubric).manifest,rubric);if(h.includes("<img src")||h.includes('href="javascript:')||!h.includes("&lt;img"))throw Error("unsafe markup")}],
 ["HTML evidence anchors unique and valid",()=>{const r=render(snap(2),rubric,[snap(1)]),h=htmlReport(r.manifest,rubric);const ids=[...h.matchAll(/ id="([^"]+)"/g)].map(x=>x[1]);eq(new Set(ids).size,ids.length);for(const m of h.matchAll(/href="#([^"]+)"/g))if(!ids.includes(m[1]))throw Error("dangling link "+m[1])}],
 ["HTML all chapters",()=>{const h=htmlReport(render(snap(1),rubric).manifest,rubric);eq([...h.matchAll(/class="chapter" id="chapter-/g)].length,12)}],
 ["HTML historical finding",()=>{const b=finding(change(snap(1),"ci.efficiency","FAIL")),a=finding(snap(2),"RESOLVED");const h=htmlReport(render(a,rubric,[b]).manifest,rubric);if(!h.includes("RESOLUTION_EVIDENCED")||!h.includes('href="#ev-0-0"')||!h.includes('href="#ev-1-0"'))throw Error("history missing")}],
 ["HTML all NA",()=>{const h=htmlReport(render(fixture("NA"),rubric).manifest,rubric);if(!h.includes("Overall grade N/A")||h.includes("NaN"))throw Error("not applicable rendering")}],
 ["HTML deterministic",()=>{const r=render(snap(1),rubric);eq(htmlReport(r.manifest,rubric),htmlReport(r.manifest,rubric))}],
 ["bundle completion marker last",()=>{const calls=[];publishBundle({mkdir:p=>calls.push(p),write:(p,n,v)=>calls.push(n)},"new",{"report.txt":"x","report.html":"y","manifest.json":"z"});eq(calls.join(","),"new,report.txt,report.html,manifest.json,COMPLETE")}],
 ["bundle failure no marker",()=>{const calls=[];reject(()=>publishBundle({mkdir:()=>{},write:(p,n)=>{calls.push(n);if(n==="manifest.json")throw Error("synthetic failure")}},"new",{"report.txt":"x","report.html":"y","manifest.json":"z"}));eq(calls.includes("COMPLETE"),false)}],
 ["existing output rejected before write",()=>{let writes=0;reject(()=>publishBundle({mkdir:()=>{throw Error("exists")},write:()=>writes++},"existing",{"report.txt":"x","report.html":"y","manifest.json":"z"}));eq(writes,0)}],
 ["invalid critical finding",()=>{const s=fixture();s.findings.push({id:"F1",primary:"ci.efficiency",secondary:[],severity:"CRITICAL",state:"OPEN",observation:"Synthetic",action:"Investigate",evidence:["E1"]});reject(()=>assess(s,rubric))}]
 ];
 return run.map(([name,fn])=>{try{fn();return {name,pass:true}}catch(e){return {name,pass:false,error:String(e)}}});
}
const results=tests(rubric,assess,compare,render); for(const r of results) console.log(JSON.stringify(r)); if(results.some(r=>!r.pass))process.exitCode=1;

function assertLedgerShape(s){
 const check=(ok)=>{if(!ok)throw Error("Unexpected, malformed or oversized ledger field")};
 const record=(v,fields)=>{check(v!==null&&typeof v==="object"&&!Array.isArray(v)&&Object.keys(v).every(k=>fields.includes(k)));for(const x of Object.values(v))if(typeof x==="string")check(x.length<=8192)};
 const array=(v,limit)=>{check(Array.isArray(v)&&v.length<=limit);return v};
 record(s,["revision","at","scope","profile","rubric","inventory","included","inventoryRows","evidence","controls","findings"]);
 for(const r of array(s.inventoryRows,6))record(r,["family","state","reason","total","enumerated","reviewed","evidence"]);
 for(const e of array(s.evidence,4096)){
  record(e,["id","locator","revision","observed","confidence","origin","scope","kind","claims","environment","inventoryClaims","findingClaims","approvalClaims"]);
  if(e.environment!==undefined)check(typeof e.environment==="string");
  if(e.inventoryClaims!==undefined){check(e.inventoryClaims!==null&&typeof e.inventoryClaims==="object"&&!Array.isArray(e.inventoryClaims)&&Object.keys(e.inventoryClaims).length<=6);for(const c of Object.values(e.inventoryClaims))record(c,["state","total","enumerated","reviewed"])}
  if(e.findingClaims!==undefined){check(e.findingClaims!==null&&typeof e.findingClaims==="object"&&!Array.isArray(e.findingClaims)&&Object.keys(e.findingClaims).length<=1024);for(const c of Object.values(e.findingClaims))record(c,["criterion","result"])}
  if(e.approvalClaims!==undefined){check(e.approvalClaims!==null&&typeof e.approvalClaims==="object"&&!Array.isArray(e.approvalClaims)&&Object.keys(e.approvalClaims).length<=1024);for(const c of Object.values(e.approvalClaims))record(c,["decision","authority"])}
 }
 for(const c of array(s.controls,60))record(c,["id","status","reason","evidence"]);
 for(const x of array(s.findings,1024)){record(x,["id","primary","secondary","severity","state","observation","action","criterion","evidence","approval"]);if(x.approval!==undefined)record(x.approval,["decision","authority","evidence"])}
}
const families=["source","work","provider","verification","release","dependencies"];
const profiles={"generic":"No repository-type assumptions","library":"Public API, compatibility, packaging and dependency rights","service":"Effective access, deployment, observability, recovery and service outcomes","tool":"Supported environments, installation, user workflow and safe failure"};
function inventory(snapshot,evidence,usableEvidence){
 const check=(ok,msg)=>{if(!ok)throw Error(msg)}, rows=snapshot.inventoryRows, nonempty=x=>typeof x==="string"&&x.trim().length>0, count=n=>Number.isSafeInteger(n)&&n>=0;
 check(Array.isArray(rows)&&rows.length===families.length,"Inventory family ledger required");
 for(const e of evidence.values())if(e.inventoryClaims!==undefined)check(e.inventoryClaims&&typeof e.inventoryClaims==="object"&&!Array.isArray(e.inventoryClaims)&&Object.entries(e.inventoryClaims).every(([id,v])=>families.includes(id)&&v&&["INCLUDED","EXCLUDED"].includes(v.state)&&count(v.enumerated)&&count(v.reviewed)&&v.reviewed<=v.enumerated&&(v.total===null||count(v.total)&&v.total>=v.enumerated)&&(v.state!=="EXCLUDED"||v.total===null&&v.enumerated===0&&v.reviewed===0)),"Invalid inventory evidence claim");
 const seen=new Set();let enumerated=0,reviewed=0,full=true,applicable=0,unknown=0;
 for(const row of rows){
  check(row&&families.includes(row.family)&&!seen.has(row.family)&&["INCLUDED","EXCLUDED","UNKNOWN"].includes(row.state)&&nonempty(row.reason)&&count(row.enumerated)&&count(row.reviewed)&&row.reviewed<=row.enumerated&&(row.total===null||count(row.total)&&row.total>=row.enumerated)&&Array.isArray(row.evidence)&&new Set(row.evidence).size===row.evidence.length&&row.evidence.every(id=>evidence.has(id)),"Invalid inventory family");
  seen.add(row.family);
  const matching=e=>usableEvidence(e)&&Object.hasOwn(e.inventoryClaims??{},row.family);
  const agrees=e=>{const v=e.inventoryClaims[row.family];return v.state===row.state&&v.total===row.total&&v.enumerated===row.enumerated&&v.reviewed===row.reviewed;};
  if(row.state==="EXCLUDED"||row.state==="UNKNOWN"){
   check(row.total===null&&row.enumerated===0&&row.reviewed===0,"Excluded/unknown inventory cannot assert counts");
   if(row.state==="UNKNOWN"){unknown++;applicable++;full=false}
   else {check(row.evidence.map(id=>evidence.get(id)).filter(matching).some(agrees),"Exclusion lacks bound evidence");check([...evidence.values()].filter(matching).every(agrees),"Contrary exclusion claims");}
   continue;
  }
  applicable++;
  check(row.evidence.map(id=>evidence.get(id)).filter(matching).some(agrees),"Inventory counts lack bound evidence");
  check([...evidence.values()].filter(matching).every(agrees),"Contrary inventory claims");
  if(row.total===null||row.total!==row.enumerated)full=false;
  enumerated+=row.enumerated;reviewed+=row.reviewed;
 }
 check(count(enumerated)&&count(reviewed)&&snapshot.included===enumerated,"Inventory included count mismatch");
 const state=applicable>0&&full?"COMPLETE":enumerated>0?"PARTIAL":"UNKNOWN";
 check(snapshot.inventory===state,"Inventory status contradicts family ledger");
 return {state,enumerated,reviewed,reviewFraction:enumerated?reviewed/enumerated:null,applicableFamilies:applicable,unknownFamilies:unknown,excludedFamilies:rows.filter(r=>r.state==="EXCLUDED").length,rows,nonClaim:"Enumeration and declared substantive inspection differ from scored control coverage; counts, review claims and exclusion authority require analyst authentication."};
}
export function gradeSensitivity(domains){
 const applicable=Object.entries(domains).filter(([,d])=>d.total>0);
 const scenarios=[
 {id:"baseline",emphasis:[],thresholds:[90,80,70,60],minimum:60},
 {id:"assurance-emphasis",emphasis:["security","verification","governance","dependencies"],thresholds:[90,80,70,60],minimum:60},
 {id:"delivery-emphasis",emphasis:["ci","release","operations","coordination"],thresholds:[90,80,70,60],minimum:60},
 {id:"stricter-thresholds",emphasis:[],thresholds:[95,85,75,65],minimum:70},
 {id:"lenient-thresholds",emphasis:[],thresholds:[85,75,65,55],minimum:50}];
 const results=scenarios.map(s=>{
 if(!applicable.length)return {...s,grade:null,state:"NOT_APPLICABLE",lower:null,upper:null,coverage:null};
 const scale=applicable.reduce((n,[,d])=>n*BigInt(d.total),1n),weight=id=>s.emphasis.includes(id)?2n:1n;
 const t=scale*applicable.reduce((n,[id])=>n+weight(id),0n);
 const sum=field=>applicable.reduce((n,[id,d])=>n+weight(id)*BigInt(d[field])*(scale/BigInt(d.total)),0n);
 const p=sum("points"),k=sum("known"),cap=Math.max(...applicable.map(([,d])=>"ABCDF".indexOf(d.ceiling))),potential=Math.max(...applicable.map(([,d])=>"ABCDF".indexOf(d.potentialCeiling)));
 const rank=v=>{const i=s.thresholds.findIndex(x=>100n*v>=2n*t*BigInt(x));return i<0?4:i};
 const lo=Math.max(rank(p),cap,potential),hi=Math.max(rank(p+2n*(t-k)),cap);
 const state=k===0n?"UNGRADED":lo===hi?"DETERMINATE":100n*k>=BigInt(s.minimum)*t?"PROVISIONAL":"UNGRADED";
 return {...s,grade:state==="UNGRADED"?null:"ABCDF"[lo],state,gradeRange:["ABCDF"[lo],"ABCDF"[hi]],lower:50*Number(p)/Number(t),upper:50*Number(p+2n*(t-k))/Number(t),coverage:Number(k)/Number(t)};
 });
 const b=results[0];return {policy:"Illustrative stress scenarios only; not empirical calibration or alternative official grades. Critical ceilings remain unchanged.",sensitive:results.some(r=>r.grade!==b.grade||r.state!==b.state||JSON.stringify(r.gradeRange)!==JSON.stringify(b.gradeRange)),scenarios:results};
}
export const rubric = {
  "architecture": [
    [
      "contract",
      3,
      1,
      "Architecture and implementation alignment"
    ],
    [
      "boundaries",
      3,
      1,
      "Trust and dependency boundaries"
    ],
    [
      "decisions",
      2,
      0,
      "Decision provenance and supersession"
    ],
    [
      "modularity",
      2,
      0,
      "Coupling and extensibility"
    ],
    [
      "evolution",
      2,
      0,
      "Migration and compatibility"
    ]
  ],
  "governance": [
    [
      "authority",
      3,
      1,
      "Decision and exception authority"
    ],
    [
      "enforcement",
      3,
      1,
      "Effective provider policy"
    ],
    [
      "review",
      3,
      0,
      "Independent approval and stale review"
    ],
    [
      "intake",
      2,
      0,
      "Work admission"
    ],
    [
      "audit",
      2,
      0,
      "Accountability and policy lifecycle"
    ]
  ],
  "hygiene": [
    [
      "inventory",
      2,
      0,
      "Accurate issue and PR inventory"
    ],
    [
      "duplication",
      2,
      0,
      "Duplicate and superseded obligations"
    ],
    [
      "ancestry",
      3,
      0,
      "Branch and integration ancestry"
    ],
    [
      "ratchet",
      2,
      0,
      "Work in progress and delivery"
    ],
    [
      "generated",
      2,
      0,
      "Generated and canonical source consistency"
    ]
  ],
  "implementation": [
    [
      "correctness",
      3,
      1,
      "Behavioral contract"
    ],
    [
      "maintainability",
      2,
      0,
      "Maintainability and complexity"
    ],
    [
      "errors",
      2,
      0,
      "Failure handling"
    ],
    [
      "portability",
      2,
      0,
      "Supported environments"
    ],
    [
      "integrity",
      3,
      0,
      "Data and concurrency invariants"
    ]
  ],
  "verification": [
    [
      "coverage",
      3,
      1,
      "Acceptance and risk coverage"
    ],
    [
      "identity",
      3,
      1,
      "Exact tested source and environment"
    ],
    [
      "negative",
      2,
      0,
      "Negative and adversarial checks"
    ],
    [
      "repeatability",
      2,
      0,
      "Repeatability and flakiness"
    ],
    [
      "evidence",
      2,
      0,
      "Evidence independence and limitations"
    ]
  ],
  "security": [
    [
      "access",
      3,
      1,
      "Effective authorization and authentication"
    ],
    [
      "secrets",
      3,
      1,
      "Secrets and trust boundaries"
    ],
    [
      "vulnerabilities",
      3,
      0,
      "Vulnerability identification and response"
    ],
    [
      "supply",
      2,
      0,
      "Supply chain controls"
    ],
    [
      "incident",
      2,
      0,
      "Security incident readiness"
    ]
  ],
  "ci": [
    [
      "qualification",
      3,
      1,
      "Required exact-source checks"
    ],
    [
      "routing",
      3,
      1,
      "Impact classification and fail-closed routing"
    ],
    [
      "reliability",
      2,
      0,
      "Reliability and actionable failures"
    ],
    [
      "efficiency",
      2,
      0,
      "Matched resource and latency evidence"
    ],
    [
      "delivery",
      3,
      0,
      "Deployment and rollback safeguards"
    ]
  ],
  "release": [
    [
      "identity",
      3,
      1,
      "Version source and qualification correspondence"
    ],
    [
      "provenance",
      3,
      1,
      "Artifact identity and provenance"
    ],
    [
      "publication",
      2,
      0,
      "Publication failure containment"
    ],
    [
      "consumer",
      2,
      0,
      "Install and first-use acceptance"
    ],
    [
      "support",
      2,
      0,
      "Release notes and rollback"
    ]
  ],
  "documentation": [
    [
      "accuracy",
      3,
      0,
      "Documentation matches behavior"
    ],
    [
      "onboarding",
      2,
      0,
      "Onboarding and usage"
    ],
    [
      "architecture",
      2,
      0,
      "Architecture and decisions discoverable"
    ],
    [
      "operations",
      2,
      0,
      "Operational instructions"
    ],
    [
      "maintenance",
      2,
      0,
      "Documentation freshness"
    ]
  ],
  "dependencies": [
    [
      "inventory",
      3,
      0,
      "Dependency and lockfile inventory"
    ],
    [
      "licenses",
      3,
      1,
      "Rights and license obligations"
    ],
    [
      "security",
      3,
      1,
      "Dependency risk and remediation"
    ],
    [
      "updates",
      2,
      0,
      "Update and compatibility policy"
    ],
    [
      "reproduce",
      2,
      0,
      "Reproducible dependency resolution"
    ]
  ],
  "operations": [
    [
      "observability",
      3,
      0,
      "Observable outcomes and alerts"
    ],
    [
      "recovery",
      3,
      1,
      "Recovery and restoration"
    ],
    [
      "capacity",
      2,
      0,
      "Resource and capacity limits"
    ],
    [
      "incidents",
      2,
      0,
      "Incident response and ownership"
    ],
    [
      "service",
      2,
      0,
      "Service outcome evidence"
    ]
  ],
  "coordination": [
    [
      "ownership",
      3,
      0,
      "Work ownership and dependencies"
    ],
    [
      "review",
      3,
      0,
      "Review routing and bottlenecks"
    ],
    [
      "handoff",
      2,
      0,
      "Handoff and continuity"
    ],
    [
      "decisions",
      2,
      0,
      "Decision communication"
    ],
    [
      "outcomes",
      2,
      0,
      "Contributor coordination outcomes"
    ]
  ]
};
export function assess(snapshot, rubric) {
 assertLedgerShape(snapshot);
 const check=(ok,msg)=>{if(!ok)throw Error(msg)};
 const nonempty=x=>typeof x==="string"&&x.trim().length>0;
 const revision=x=>typeof x==="string"&&/^(?:[0-9a-f]{40}|[0-9a-f]{64})$/.test(x);
 const date=x=>typeof x==="string"&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(x)&&Number.isFinite(Date.parse(x))&&new Date(x).toISOString()===x;
 check(snapshot&&revision(snapshot.revision)&&date(snapshot.at)&&nonempty(snapshot.scope)&&nonempty(snapshot.profile),"Invalid snapshot identity");
 check(snapshot.rubric==="0.9.0","Invalid rubric identity");
 check(Object.hasOwn(profiles,snapshot.profile),"Unsupported repository profile");
 check(["COMPLETE","PARTIAL","UNKNOWN"].includes(snapshot.inventory)&&Number.isSafeInteger(snapshot.included)&&snapshot.included>=0,"Invalid inventory");
 check(Array.isArray(snapshot.evidence)&&Array.isArray(snapshot.controls)&&Array.isArray(snapshot.findings),"Missing ledger");
 const evidence=new Map();
 for(const e of snapshot.evidence){check(e&&nonempty(e.id)&&!evidence.has(e.id)&&nonempty(e.locator)&&revision(e.revision)&&e.revision===snapshot.revision&&date(e.observed)&&e.observed<=snapshot.at&&["HIGH","MEDIUM","LOW"].includes(e.confidence),"Invalid or duplicate evidence");evidence.set(e.id,e)}
 const catalog=new Map(Object.entries(rubric).flatMap(([d,rows])=>rows.map(([id,w,critical,label])=>[d+"."+id,{d,w,critical,label}])));
 for(const e of evidence.values()){
  check(nonempty(e.origin)&&e.scope===snapshot.scope&&["SOURCE","PROVIDER","TEST","REPORTED"].includes(e.kind)&&e.claims&&typeof e.claims==="object"&&!Array.isArray(e.claims)&&Object.keys(e.claims).length>0&&Object.entries(e.claims).every(([id,status])=>catalog.has(id)&&["PASS","PARTIAL","FAIL","NA","UNKNOWN"].includes(status)),"Invalid evidence provenance or control binding");
  if(e.kind==="TEST")check(nonempty(e.environment),"Test environment missing");
  if(e.findingClaims!==undefined)check(e.findingClaims&&typeof e.findingClaims==="object"&&!Array.isArray(e.findingClaims)&&Object.entries(e.findingClaims).every(([id,v])=>nonempty(id)&&v&&nonempty(v.criterion)&&["OBSERVED","SATISFIED","UNSATISFIED"].includes(v.result)),"Invalid finding claim");
 }
 const approvalValid=a=>a&&["APPROVED","REJECTED","DEFERRED"].includes(a.decision)&&nonempty(a.authority);
 for(const e of evidence.values())if(e.approvalClaims!==undefined)check(Object.entries(e.approvalClaims).every(([id,a])=>nonempty(id)&&approvalValid(a)),"Invalid approval claim");
 const usableEvidence=e=>e.kind!=="REPORTED"&&e.confidence!=="LOW"&&(e.kind!=="PROVIDER"||Date.parse(snapshot.at)-Date.parse(e.observed)<=86400000);
 const inventoryDetail=inventory(snapshot,evidence,usableEvidence);
 const byControl=new Map([...catalog.keys()].map(id=>[id,[]]));
 for(const e of evidence.values())if(usableEvidence(e))for(const id of Object.keys(e.claims))byControl.get(id).push(e);
 const controls=new Map();
 for(const c of snapshot.controls){check(c&&catalog.has(c.id)&&!controls.has(c.id)&&["PASS","PARTIAL","FAIL","UNKNOWN","NA"].includes(c.status)&&nonempty(c.reason)&&Array.isArray(c.evidence)&&new Set(c.evidence).size===c.evidence.length&&c.evidence.every(id=>evidence.has(id)),"Invalid control");
 const usable=c.evidence.map(id=>evidence.get(id)).filter(e=>e.kind!=="REPORTED"&&e.confidence!=="LOW"&&(e.kind!=="PROVIDER"||Date.parse(snapshot.at)-Date.parse(e.observed)<=86400000)&&Object.hasOwn(e.claims,c.id));
 if(c.status!=="UNKNOWN"){
  check(usable.some(e=>e.claims[c.id]===c.status),"Unsupported control assertion");
  check(byControl.get(c.id).every(e=>e.claims[c.id]===c.status||e.claims[c.id]==="UNKNOWN"),"Unresolved contrary evidence in supplied ledger");
  if(["PASS","NA"].includes(c.status)&&["governance.enforcement","security.access"].includes(c.id))check(usable.some(e=>e.kind==="PROVIDER"&&e.claims[c.id]===c.status),"Live provider evidence required");
 }
 controls.set(c.id,c)}
 check(controls.size===catalog.size,"Incomplete control inventory");
 const unadjudicatedContrary=[];
 for(const e of evidence.values())if(!usableEvidence(e))for(const [control,claimedStatus] of Object.entries(e.claims)){const status=controls.get(control).status;if(status!=="UNKNOWN"&&claimedStatus!=="UNKNOWN"&&claimedStatus!==status)unadjudicatedContrary.push({control,id:e.id,kind:e.kind,confidence:e.confidence,claimedStatus,observed:e.observed});}
 const findings=new Set();
 for(const f of snapshot.findings){check(f&&nonempty(f.id)&&!findings.has(f.id)&&catalog.has(f.primary)&&Array.isArray(f.secondary)&&new Set(f.secondary).size===f.secondary.length&&f.secondary.every(d=>Object.hasOwn(rubric,d)&&d!==catalog.get(f.primary).d)&&["CRITICAL","HIGH","MEDIUM","LOW"].includes(f.severity)&&["OPEN","RESOLVED","CONDITIONAL","REPORTED"].includes(f.state)&&nonempty(f.observation)&&nonempty(f.action)&&Array.isArray(f.evidence)&&new Set(f.evidence).size===f.evidence.length&&f.evidence.length>0&&f.evidence.every(id=>evidence.has(id)),"Invalid finding");
 if(f.state==="OPEN")check(["FAIL","PARTIAL"].includes(controls.get(f.primary).status),"Open defect contradicts primary control");
 check(nonempty(f.criterion),"Finding verification criterion required");
 const bound=f.evidence.map(id=>evidence.get(id)).filter(e=>Object.hasOwn(e.claims,f.primary));
 check(bound.length>0,"Finding evidence must bind primary control");
 const claims=[...evidence.values()].filter(e=>usableEvidence(e)&&Object.hasOwn(e.findingClaims??{},f.id));
 if(f.state==="REPORTED"){
  check(bound.some(e=>e.kind==="REPORTED"&&Object.hasOwn(e.findingClaims??{},f.id)&&e.findingClaims[f.id].criterion===f.criterion&&e.findingClaims[f.id].result==="OBSERVED"),"Reported finding lacks bound reported claim");
  check(claims.length===0,"Usable finding evidence requires adjudication");
 }else if(f.state!=="CONDITIONAL"){
  const required=f.state==="RESOLVED"?"SATISFIED":"OBSERVED";
  const supporting=bound.filter(e=>usableEvidence(e)&&Object.hasOwn(e.findingClaims??{},f.id)&&e.findingClaims[f.id].criterion===f.criterion&&e.findingClaims[f.id].result===required&&e.claims[f.primary]===controls.get(f.primary).status);
  check(supporting.length>0,"Finding-specific supporting evidence required");
  check(claims.every(e=>e.findingClaims[f.id].criterion===f.criterion&&Object.hasOwn(e.claims,f.primary)&&(f.state==="RESOLVED"?e.findingClaims[f.id].result==="SATISFIED":e.findingClaims[f.id].result!=="SATISFIED")),"Contrary, unbound or changed finding verification; reconcile or classify conditional");
 }
 if(f.approval!==undefined){
  const a=f.approval,e=evidence.get(a.evidence);
  const agrees=x=>Object.hasOwn(x.approvalClaims??{},f.id)&&x.approvalClaims[f.id].decision===a.decision&&x.approvalClaims[f.id].authority===a.authority&&Object.hasOwn(x.claims,f.primary);
  check(approvalValid(a)&&e&&usableEvidence(e)&&agrees(e),"Approval lacks bound usable evidence");
  check([...evidence.values()].filter(x=>usableEvidence(x)&&Object.hasOwn(x.approvalClaims??{},f.id)).every(agrees),"Contrary approval claims");
 }
 if(f.state==="OPEN"&&f.severity==="CRITICAL")check(["FAIL","PARTIAL"].includes(controls.get(f.primary).status)&&catalog.get(f.primary).critical,"Critical finding lacks critical failing control");
 findings.add(f.id)}
 const grade=(points,total)=>[90,80,70,60].findIndex(t=>100*points>=2*total*t);
 const rank=(p,t)=>{const i=grade(p,t);return i===-1?4:i};
 const summary=ids=>{
  let total=0,known=0,points=0,cap=0,potential=0; const confidence={HIGH:0,MEDIUM:0};
  for(const id of ids){const {w,critical}=catalog.get(id),{status}=controls.get(id);
   if(status==="NA")continue;
   total+=w;
   if(status==="UNKNOWN"){if(critical)potential=2;continue}
   known+=w;points+=w*({PASS:2,PARTIAL:1,FAIL:0}[status]);
   const refs=controls.get(id).evidence.map(eid=>evidence.get(eid)).filter(e=>e.kind!=="REPORTED"&&e.confidence!=="LOW"&&Object.hasOwn(e.claims,id)&&e.claims[id]===status&&(e.kind!=="PROVIDER"||Date.parse(snapshot.at)-Date.parse(e.observed)<=86400000));
   confidence[refs.some(e=>e.confidence==="HIGH")?"HIGH":"MEDIUM"]+=w;
   if(critical&&status!=="PASS")cap=2;
  }
  if(!total)return {grade:null,state:"NOT_APPLICABLE",total,known,coverage:null,lower:null,upper:null};
  const lowerRank=Math.max(rank(points,total),cap,potential),upperRank=Math.max(rank(points+2*(total-known),total),cap);
  const lower=100*points/(2*total),upper=100*(points+2*(total-known))/(2*total),coverage=known/total;
  const state=known===0?"UNGRADED":lowerRank===upperRank?"DETERMINATE":5*known>=3*total?"PROVISIONAL":"UNGRADED";
  return {grade:state==="UNGRADED"?null:"ABCDF"[lowerRank],state,total,known,points,confidence,potentialCeiling:"ABCDF"[potential],coverage,lower,upper,gradeRange:["ABCDF"[lowerRank],"ABCDF"[upperRank]],ceiling:"ABCDF"[cap],assessedOnly:known?100*points/(2*known):null};
 };
 const domains=Object.fromEntries(Object.keys(rubric).map(d=>[d,summary([...catalog.keys()].filter(id=>catalog.get(id).d===d))]));
 const applicable=Object.values(domains).filter(d=>d.total>0);
 let overall=summary([...catalog.keys()]);
 if(applicable.length){
  const scale=applicable.reduce((n,d)=>n*BigInt(d.total),1n);
  const sum=(field)=>applicable.reduce((n,d)=>n+BigInt(d[field])*(scale/BigInt(d.total)),0n);
  const p=sum("points"),k=sum("known"),t=scale*BigInt(applicable.length);
  const exactRank=(v)=>{const i=[90n,80n,70n,60n].findIndex(x=>100n*v>=2n*t*x);return i<0?4:i};
  const cap=Math.max(...applicable.map(d=>"ABCDF".indexOf(d.ceiling))),potential=Math.max(...applicable.map(d=>"ABCDF".indexOf(d.potentialCeiling)));
  const lo=Math.max(exactRank(p),cap,potential),hi=Math.max(exactRank(p+2n*(t-k)),cap);
  const state=k===0n?"UNGRADED":lo===hi?"DETERMINATE":5n*k>=3n*t?"PROVISIONAL":"UNGRADED";
  overall={...overall,aggregation:"EQUAL_APPLICABLE_DOMAINS",applicableDomains:applicable.length,state,grade:state==="UNGRADED"?null:"ABCDF"[lo],gradeRange:["ABCDF"[lo],"ABCDF"[hi]],coverage:Number(k)/Number(t),lower:50*Number(p)/Number(t),upper:50*Number(p+2n*(t-k))/Number(t),assessedOnly:k?50*Number(p)/Number(k):null};
 }
 overall.excludedCritical=[...catalog.keys()].filter(id=>catalog.get(id).critical&&controls.get(id).status==="NA");
 return {unadjudicatedContrary,revision:snapshot.revision,at:snapshot.at,scope:snapshot.scope,profile:snapshot.profile,rubric:snapshot.rubric,inventory:snapshot.inventory,inventoryDetail,profileGuidance:profiles[snapshot.profile],overall,domains,sensitivity:gradeSensitivity(domains),findings:snapshot.findings};
}
export function compare(before,after,rubric){
 assess(before,rubric);assess(after,rubric);
 if(before.scope!==after.scope||before.profile!==after.profile||before.rubric!==after.rubric||before.at>=after.at||before.revision===after.revision)return {state:"INCOMPARABLE",delta:null,domains:{}};
 const value={PASS:2,PARTIAL:1,FAIL:0}, b=new Map(before.controls.map(c=>[c.id,c])),a=new Map(after.controls.map(c=>[c.id,c]));
 let matched=0,normalizedMatched=0,normalizedChange=0,acquired=0,lost=0,applicabilityChanged=0,sharedUnknown=0;
 const domains={};
 for(const [d,rows] of Object.entries(rubric)){
  let wsum=0,delta=0,unionWeight=0;const transitions=[];
  for(const [k,w] of rows){const id=d+"."+k,x=b.get(id).status,y=a.get(id).status;
   if(x!=="NA"||y!=="NA")unionWeight+=w;
   if((x==="NA")!==(y==="NA")){applicabilityChanged++;continue}
   if(x==="UNKNOWN"&&Object.hasOwn(value,y)){acquired++;continue}
   if(y==="UNKNOWN"&&Object.hasOwn(value,x)){lost++;continue}
   if(x==="UNKNOWN"&&y==="UNKNOWN")sharedUnknown++;
   if(!Object.hasOwn(value,x)||!Object.hasOwn(value,y))continue;
   wsum+=w;delta+=w*(value[y]-value[x]);if(x!==y)transitions.push({id,from:x,to:y});
  }
  matched+=wsum;if(unionWeight){normalizedMatched+=wsum/unionWeight;normalizedChange+=delta/unionWeight;}domains[d]={matchedWeight:wsum,unionWeight,delta:wsum?50*delta/wsum:null,transitions};
 }
 return {state:matched?(applicabilityChanged||acquired||lost||sharedUnknown?"MATCHED_SUBSET":"MATCHED"):"NO_MATCHED_EVIDENCE",matchedWeight:matched,matchedDomainEquivalents:normalizedMatched,delta:normalizedMatched?50*normalizedChange/normalizedMatched:null,acquired,lost,applicabilityChanged,sharedUnknown,domains};
}
export function timeline(snapshots,rubric){
 if(!Array.isArray(snapshots)||snapshots.length<1||snapshots.length>100)throw Error("History requires 1–100 ordered snapshots");
 const assessed=snapshots.map(s=>assess(s,rubric));
 const identity=snapshots[0];
 const segments=[],events=[],lastSeen=new Map();
 for(let i=0;i<snapshots.length;i++){
  const current=snapshots[i];
  if(current.scope!==identity.scope||current.profile!==identity.profile||current.rubric!==identity.rubric)throw Error("History scope/profile/rubric mismatch");
  if(i&&snapshots[i-1].at>=current.at)throw Error("History timestamps must increase strictly");
  const previous=i?snapshots[i-1]:null;
  if(previous)segments.push({from:previous.revision,to:current.revision,fromAt:previous.at,toAt:current.at,...compare(previous,current,rubric)});
  const currentFindings=new Map(current.findings.map(f=>[f.id,f]));
  const priorFindings=new Map((previous?.findings??[]).map(f=>[f.id,f]));
  const add=(id,kind,f,prior)=>events.push({id,kind,at:current.at,revision:current.revision,primary:f.primary,criterion:f.criterion,state:f.state,evidence:f.evidence,prior:prior?{revision:prior.revision,at:prior.at,evidence:prior.finding.evidence,state:prior.finding.state}:null});
  for(const f of current.findings){
   const prior=lastSeen.get(f.id);
   if(prior&&(prior.finding.primary!==f.primary||prior.finding.criterion!==f.criterion))throw Error("Finding identity or criterion changed; use new ID with explicit human reconciliation");
   if(!prior)add(f.id,({RESOLVED:"RESOLVED_AT_FIRST_OBSERVATION",REPORTED:"FIRST_REPORTED",CONDITIONAL:"FIRST_CONDITIONAL",OPEN:"FIRST_OBSERVED"})[f.state],f,null);
   else if(!priorFindings.has(f.id))add(f.id,"REAPPEARED_AFTER_GAP",f,prior);
   else if(f.state!==prior.finding.state){
    const type=f.state==="RESOLVED"&&prior.finding.state==="OPEN"?"RESOLUTION_EVIDENCED":f.state==="OPEN"&&prior.finding.state==="RESOLVED"?"REOPENED":"DISPOSITION_CHANGED";
    add(f.id,type,f,prior);
   }
   lastSeen.set(f.id,{finding:f,at:current.at,revision:current.revision});
  }
  for(const [id,f] of priorFindings)if(!currentFindings.has(id))add(id,"NOT_REOBSERVED",f,lastSeen.get(id));
 }
 // An absent finding is not closed. Never sum adjacent deltas: matched subsets may differ.
 const latest=new Set(snapshots.at(-1).findings.map(f=>f.id));
 const unresolvedPrior=[...lastSeen.entries()].filter(([id,v])=>!latest.has(id)&&v.finding.state!=="RESOLVED").map(([id,v])=>({id,primary:v.finding.primary,state:v.finding.state,lastAt:v.at,lastRevision:v.revision,evidence:v.finding.evidence}));
 const endpoint=snapshots.length>1?compare(snapshots[0],snapshots.at(-1),rubric):null;
 return {snapshots:assessed.map(s=>({at:s.at,revision:s.revision,overall:s.overall,domains:s.domains,inventory:s.inventory})),segments,endpoint,events,unresolvedPrior,nonClaim:"Transitions reflect supplied evidence; no causal or independent verification is implied. Missing findings are not remediation."};
}
// Display coverage without rounding upward across an applicable policy minimum.
export function formatCoverage(value,minimum=60){
 if(value===null||value===undefined)return "not established";
 const percent=value*100,rounded=percent.toFixed(1);
 return value<minimum/100&&Number(rounded)>=minimum?String(percent):rounded;
}
export function render(snapshot,rubric,previous=null){
 const historyInputs=previous===null?[]:Array.isArray(previous)?previous:[previous];
 const history=timeline([...historyInputs,snapshot],rubric),result=assess(snapshot,rubric),trend=history.segments.at(-1)??null;
 const fmt=x=>x===null?"not established":x.toFixed(1);
 const score=x=>x===null?"not established":[60,70,80,90].some(t=>x<t&&Number(x.toFixed(1))>=t)?String(x):fmt(x);
 const line=(d,s)=>`${d}: ${s.grade??"ungraded"} (${s.state}); range ${score(s.lower)}–${score(s.upper)}; assessed weight ${s.known}/${s.total}; coverage ${formatCoverage(s.coverage)}%`;
 const clean=x=>String(x).replace(/[\u0000-\u001f\u007f-\u009f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069]/g," ");
 const lines=["REPOSITORY HEALTH ASSESSMENT",`Revision: ${result.revision} | ${result.at}`,`Scope: ${clean(result.scope)} | Profile: ${clean(result.profile)} | Inventory: ${result.inventory} (${result.inventoryDetail.excludedFamilies} excluded families)`,line("Overall",result.overall),`Excluded critical controls: ${result.overall.excludedCritical.join(", ")||"none"}`,`Unadjudicated contrary claims: ${result.unadjudicatedContrary.length} (not scored; reconcile before reliance)`,`Inventory: enumerated ${result.inventoryDetail.enumerated}; declared reviewed ${result.inventoryDetail.reviewed}`,`Profile guidance: ${result.profileGuidance}`,`Grade policy sensitivity: ${result.sensitivity.sensitive?"sensitive":"no change in tested scenarios"}; ${result.sensitivity.policy}`, ...result.sensitivity.scenarios.map(s=>`Policy ${s.id}: ${s.grade??"ungraded"} (${s.state}); coverage ${formatCoverage(s.coverage,s.minimum)}%`),"Grade bounds reflect evidence uncertainty, not probability. Overall weights normalize equally across applicable domains; raw assessed weights are shown separately. Supplied evidence is not authenticated by this calculator.","Chapter grading matrix",...Object.entries(result.domains).map(([d,s])=>line(d,s)),`Open findings: ${result.findings.filter(f=>f.state==="OPEN").length}`,"Major risks:"];
 for(const f of result.findings.filter(f=>["OPEN","CONDITIONAL"].includes(f.state)&&["CRITICAL","HIGH"].includes(f.severity)))lines.push(`${clean(f.id)} | ${f.state} | ${f.severity} | ${clean(f.observation)} | ${clean(f.action)}`);
 lines.push("Historical findings",...history.events.map(e=>`${e.at} | ${clean(e.id)} | ${e.kind} | ${clean(e.criterion)} | evidence ${e.kind==="NOT_REOBSERVED"?"no current evidence":e.evidence.map(clean).join(", ")} | prior evidence ${e.prior?.evidence.map(clean).join(", ")||"none"}`),...history.unresolvedPrior.map(e=>`Unresolved prior finding not reobserved: ${clean(e.id)} | ${e.lastAt}`),history.nonClaim);
 lines.push("Timeline",...history.snapshots.map(s=>`${s.at} | ${s.revision} | ${line("Overall",s.overall)}`),...history.segments.map(s=>`${s.fromAt} -> ${s.toAt} | ${s.state} | matched change ${fmt(s.delta)} points | matched domain equivalents ${fmt(s.matchedDomainEquivalents??null)}`),trend?`${trend.state}: matched change ${fmt(trend.delta)} points; newly assessed ${trend.acquired??0}; lost ${trend.lost??0}; applicability changes ${trend.applicabilityChanged??0}; shared unknown ${trend.sharedUnknown??0}`:"No comparison supplied");
 for(const [d,s] of Object.entries(result.domains)){lines.push("",line(d,s));for(const c of snapshot.controls.filter(c=>c.id.startsWith(d+".")))lines.push(`${c.id}: ${c.status} | ${clean(c.reason)} | evidence ${c.evidence.map(clean).join(", ")||"none"}`);for(const e of result.unadjudicatedContrary.filter(e=>e.control.startsWith(d+".")))lines.push(`Unadjudicated contrary: ${e.control} | ${clean(e.id)} | ${e.kind} | ${e.confidence} | ${e.claimedStatus} | ${e.observed}`);for(const f of result.findings.filter(f=>f.primary.startsWith(d+".")||f.secondary.includes(d)))lines.push(`${clean(f.id)} | ${f.state} | ${f.severity} | ${clean(f.observation)} | ${clean(f.action)} | criterion ${clean(f.criterion)} | approval (not authenticated) ${f.approval?clean(f.approval.decision)+" / "+clean(f.approval.authority)+" / evidence "+clean(f.approval.evidence):"not recorded"}`);for(const t of trend?.domains[d]?.transitions??[])lines.push(`Matched transition: ${t.id} ${t.from} -> ${t.to}`)}
 lines.push("Evidence appendix",...snapshot.evidence.map(e=>`${clean(e.id)} | ${clean(e.locator)} | ${e.revision} | ${e.observed} | ${e.confidence} | ${e.kind} | ${clean(e.origin)}`));
 return {report:lines.join("\n")+"\n",manifest:{...result,trend,history,historicalLedgers:historyInputs,evidence:snapshot.evidence,controls:snapshot.controls}};
}

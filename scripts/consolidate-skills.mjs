#!/usr/bin/env node
// One-time migration of existing discovery and evaluation evidence into one CSV.
// No external fetches, execution of skill content, or invented scores.
// Run from a repository checkout: node scripts/consolidate-skills.mjs <exact-source-commit>
// Review the output before publishing; the legacy export is a dated snapshot.
import { readFile, writeFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
async function build(read, sourceCommit) {
  const manifest=JSON.parse(await read("registry/exports/skill-mason-v1/discovery-manifests.json"));
  const ledger=JSON.parse(await read("registry/discovery/pinned-4813-review-progress-20261101.json"));
  const authored=JSON.parse(await read("registry/authored-skills-index.json"));
  const reviews=(await read("registry/exports/skill-mason-v1/governed.ndjson")).trim().split("\n").filter(Boolean).map(JSON.parse);
  const rows=new Map();
  const normalize=s=>(s||"").replace(/^https:\/\/github\.com\//i,"").replace(/\.git$/,"").replace(/\/$/,"");
  const identity=(repo,path,pin)=>JSON.stringify([normalize(repo).toLowerCase(),path,pin||""]);
  const leaf=p=>p.split("/").slice(-2,-1)[0]||p;
  const validHash=h=>/^[0-9a-f]{40}$/.test(h||"");
  const validScore=v=>/^\d+$/.test(String(v??""))&&Number(v)>=0&&Number(v)<=20;
  const lineage=(repo,path)=>JSON.stringify([normalize(repo).toLowerCase(),path]);
  let historicalFirstParty=0;
  const put=x=>{
    const k=x.repository&&x.path&&x.revision?identity(x.repository,x.path,x.revision):JSON.stringify(["review",x.record_id]);
    const old=rows.get(k);
    if(old){
      if(old.blob&&x.blob&&old.blob!==x.blob||old.tree&&x.tree&&old.tree!==x.tree)throw Error("Conflicting fingerprints: "+k);
      old.blob ||= x.blob;
      old.tree ||= x.tree;
      old.inventory=[...new Set([...old.inventory.split(";"),...x.inventory.split(";")])].join(";");
      return old;
    }
    rows.set(k,x);return x;
  };
  const keyDecision=(source,path,blob,tree)=>JSON.stringify([source,path,blob,tree]);
  const decisions=new Map(ledger.reviewed_path_decisions.map(d=>[keyDecision(d.source_id,d.path,d.skill_blob,d.package_tree),d]));
  if(decisions.size!==ledger.reviewed_path_decisions.length)throw Error("Duplicate candidate decision keys");
  let discoveryCount=0,frontierCount=0,matchedDecisions=0;
  for(const shard of manifest.g1_g3_shards){
    const a=JSON.parse(await read(shard.path)).records;
    if(a.length!==shard.record_count)throw Error("Incomplete shard: "+shard.path);
    for(const x of a){discoveryCount++;put({repository:x.repository,path:x.path,revision:x.pinned_revision,blob:x.skill_blob,tree:x.package_tree,kind:x.path_kind,origin:"external",name:leaf(x.path),category:x.heuristic_domain||"",category_basis:x.heuristic_domain?"heuristic":"",status:"pending",inventory:"G1-G3"});}
  }
  for(const f of manifest.four_source_frontier){
    for(const part of f.parts){
      const a=JSON.parse(await read(part.path)).entries;
      if(a.length!==part.record_count)throw Error("Incomplete frontier: "+part.path);
      for(const [path,blob,tree,size,shape] of a){
        frontierCount++;
        const x=put({repository:f.repository,path,revision:f.pin,blob,tree,kind:shape.startsWith("direct")?"frontier-direct":"frontier-other",origin:"external",name:leaf(path),status:"pending",inventory:"frontier"});
        const d=decisions.get(keyDecision(f.source_id,path,blob,tree));
        if(d){
          matchedDecisions++;
          x.status=d.candidate_decision==="DEFER"?"deferred":"evaluated-static-candidate";
          if(d.candidate_decision!=="DEFER"&&(!validScore(d.grade_20)||!d.review_evidence_path))throw Error("Invalid candidate score/evidence: "+path);
          x.score=d.candidate_decision==="DEFER"?"":String(d.grade_20);
          x.decision=d.candidate_decision;x.evidence=d.review_evidence_path;x.review_scope="static-candidate";
        }
      }
    }
  }
  if(matchedDecisions!==decisions.size)throw Error("Unmatched candidate review evidence");
  for(const g of reviews){
    if(g.source_class==="first-party"){
      // Dated first-party export includes retired or relocated packages. Never
      // promote its scores to the current authored package index.
      historicalFirstParty++;
      const x={record_id:g.record_id,repository:normalize(g.origin.repository),path:g.origin.path,revision:g.origin.first_party_snapshot_pin||g.origin.recorded_pin,blob:g.identity.entrypoint_git_blob_sha1,tree:g.identity.package_git_tree_sha1,fingerprint:g.identity.recorded_fingerprint,fingerprint_algorithm:g.identity.recorded_fingerprint_algorithm,kind:"historical-first-party",origin:"first-party-historical",name:g.declared_identity.skill_name,status:"historical",inventory:"review-export",license:g.rights.recorded_license,historical_score:g.review.rubric_score,historical_decision:g.review.semantic_status,historical_evidence:g.evidence.verification};
      const k=JSON.stringify(["historical-first-party",g.record_id]);
      if(rows.has(k))throw Error("Duplicate historical record "+g.record_id);
      rows.set(k,x);
      continue;
    }
    if(g.source_class!=="third-party")throw Error("Unknown source class "+g.source_class);
    const repo=normalize(g.origin.repository),path=g.origin.path,pin=g.origin.recorded_pin,blob=g.identity.entrypoint_git_blob_sha1,tree=g.identity.package_git_tree_sha1;
    const existing=rows.get(identity(repo,path,pin));
    // Preserve conflicting historical review evidence separately; never attach a grade to a different fingerprint.
    const conflict=existing&&(existing.blob&&blob&&existing.blob!==blob||existing.tree&&tree&&existing.tree!==tree);
    const exactReview=validHash(pin)&&(validHash(blob)||validHash(tree))&&(!existing||(validHash(blob)&&existing.blob===blob)||(validHash(tree)&&existing.tree===tree));
    const separate=conflict||(existing&&!exactReview)||(existing&&existing.record_id&&existing.record_id!==g.record_id);
    const record={record_id:g.record_id,repository:repo,path,revision:pin,blob:blob||"",tree:tree||"",fingerprint:g.identity.recorded_fingerprint,fingerprint_algorithm:g.identity.recorded_fingerprint_algorithm,kind:"reviewed-source",origin:"external",name:g.declared_identity.skill_name,status:"pending",inventory:"review-export"};
    let x;
    if(separate){x=record;const k=JSON.stringify(["review-conflict",g.record_id]);if(rows.has(k))throw Error("Duplicate review identity "+g.record_id);rows.set(k,x);}
    else x=put(record);
    x.record_id ||= g.record_id;
    x.fingerprint ||= g.identity.recorded_fingerprint;
    x.fingerprint_algorithm ||= g.identity.recorded_fingerprint_algorithm;
    if(!x.category){x.category=[...new Set([...(g.capability_mapping.evidence_linked_paths||[]),...(g.review.tags?.use_case||[])])].join(";");x.category_basis=x.category?"recorded-review":"";}
    x.license ||= g.rights.recorded_license||"";
    x.historical_evidence=g.evidence.verification;
    x.historical_score=g.review.rubric_score;
    x.historical_decision=g.review.semantic_status;
    if(!x.score&&x.status!=="deferred"&&/^\d+\/20$/.test(g.review.rubric_score)&&validScore(g.review.rubric_score.split("/")[0])&&!separate&&exactReview&&g.evidence.verification&&path&&repo){
      x.score=g.review.rubric_score.split("/")[0];x.status="evaluated-static-snapshot";x.decision=g.review.semantic_status;x.evidence=g.evidence.verification;x.review_scope=validHash(tree)?"recorded-tree-review":"recorded-entrypoint-review";x.reviewed=g.review.original_review_date||g.review.recorded_last_verified_at||"";
    }
  }
  for(const a of authored.skills){
    const body=await read(a.entrypoint);
    const fm=body.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
    const description=fm?.[1].match(/^description:\s*([^\r\n]+)$/m)?.[1]||"";
    const x=put({record_id:a.id,repository:"Knapp-Kevin/skillz",path:a.entrypoint,revision:sourceCommit,blob:a.skill_blob_sha,tree:a.package_tree_sha,kind:"authored",origin:"authored",name:a.display_name,description:/^[|>]/.test(description)?"":description.replace(/^["']|["']$/g,""),category:(a.capability_paths||[]).join(";"),category_basis:"authored-declared",status:a.review_status||"pending",inventory:"authored",version:a.package_version,license:a.license_spdx,evidence:a.verification_path,review_scope:"current-authored-index"});
    if(x.status==="verified"&&/^\d+\/20$/.test(a.review_score)&&validScore(a.review_score.split("/")[0])&&validHash(a.skill_blob_sha)&&validHash(a.package_tree_sha)&&a.verification_path)x.score=a.review_score.split("/")[0];
  }
  const list=[...rows.values()].sort((a,b)=>JSON.stringify([a.repository,a.path,a.revision,a.record_id]).localeCompare(JSON.stringify([b.repository,b.path,b.revision,b.record_id]),"en"));
  const baseline=list.filter(x=>x.inventory.split(";").includes("G1-G3"));
  if(baseline.length!==discoveryCount)throw Error("Discovery observation identity collision");
  if(list.filter(x=>x.origin==="authored").length!==authored.skills.length)throw Error("Authored inventory mismatch");
  if(list.filter(x=>x.inventory.split(";").includes("frontier")).length!==frontierCount)throw Error("Frontier identity collision");
  for(const x of list)x.lineage_id=x.repository&&x.path?lineage(x.repository,x.path):"";
  const fields=["lineage_id","record_id","name","description","repository","path","revision","origin","kind","category","category_basis","version","blob","tree","fingerprint","fingerprint_algorithm","status","score","decision","review_scope","evidence","license","reviewed","historical_score","historical_decision","historical_evidence","inventory"];
  // Spreadsheet formula injection: preserve source values in archival evidence;
  // prefix formula-like text cells before CSV serialization. Scores are nonnegative.
  const escape=v=>{let s=String(v??"");if(/^[\s\uFEFF]*[=+\-@]|^[\t\r\n]/.test(s))s="'"+s;return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;};
  const csv=fields.join(",")+"\n"+list.map(x=>fields.map(f=>escape(x[f])).join(",")).join("\n")+"\n";
  const first=baseline.filter(x=>x.kind==="first-class-candidate");
  return {csv,counts:{recorded_skill_paths:baseline.length,first_class_skill_paths:first.length,source_repositories:new Set(baseline.map(x=>x.repository)).size,authored_skills:authored.skills.length,historical_first_party_review_records:historicalFirstParty,union_rows:list.length,distinct_source_path_lineages:new Set(list.map(x=>x.lineage_id).filter(Boolean)).size,first_class_with_static_candidate_score:first.filter(x=>x.review_scope==="static-candidate"&&x.score!=="").length,first_class_with_entrypoint_only_score:first.filter(x=>x.review_scope==="recorded-entrypoint-review").length,first_class_with_tree_review_score:first.filter(x=>x.review_scope==="recorded-tree-review").length,first_class_with_recorded_score:first.filter(x=>x.score!==undefined&&x.score!=="").length,authored_with_recorded_score:list.filter(x=>x.origin==="authored"&&x.score!==undefined&&x.score!=="").length}};
}
const commit=process.argv[2];
if(!/^[0-9a-f]{40}$/.test(commit||"")||execFileSync("git",["rev-parse","HEAD"],{encoding:"utf8"}).trim()!==commit)throw Error("Supply the exact checked-out source commit");
if(execFileSync("git",["status","--porcelain","--untracked-files=no"],{encoding:"utf8"}).trim())throw Error("Tracked input files must be clean");
const result=await build(path=>readFile(path,"utf8"),commit);
await writeFile("registry/skills.csv",result.csv,{encoding:"utf8",flag:"wx"});
console.log(JSON.stringify(result.counts,null,2));

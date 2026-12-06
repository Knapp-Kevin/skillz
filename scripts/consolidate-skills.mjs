#!/usr/bin/env node
// One-time migration of existing discovery and evaluation evidence into one CSV.
// No external fetches, execution of skill content, or invented scores.
// Run from a repository checkout: node scripts/consolidate-skills.mjs <exact-source-commit>
// Review the output before publishing; the legacy export is a dated snapshot.
import { readFile, writeFile } from "node:fs/promises";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
const stableId=(value)=>createHash("sha256").update(value,"utf8").digest("hex");
// Parse the supported frontmatter scalar forms without executing source text.
// Fail closed on unsupported/missing authored descriptions.
function authoredDescription(body) {
  const fm=body.match(/^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
  if(!fm)throw Error("Missing authored frontmatter");
  const lines=fm[1].split(/\r?\n/);
  const matches=lines.map((l,i)=>/^description:[ \t]*/.test(l)?i:-1).filter(i=>i>=0);
  if(matches.length!==1)throw Error("Missing or duplicate authored description");
  const i=matches[0],raw=lines[i].replace(/^description:[ \t]*/,"").trim();
  if(/^[>|][+-]?$/.test(raw)){
    const chunks=[];
    for(let j=i+1;j<lines.length;j++){
      if(lines[j].trim()&&!/^[ \t]/.test(lines[j]))break;
      chunks.push(lines[j].trim());
    }
    const result=chunks.filter(Boolean).join(" ");
    if(result)return result;
  }else if(raw&&!/^[>|]/.test(raw)){
    if(raw.startsWith('"'))return JSON.parse(raw);
    if(raw.startsWith("'")&&raw.endsWith("'"))return raw.slice(1,-1).replace(/''/g,"'");
    return raw;
  }
  throw Error("Unsupported or empty authored description");
}
function negativeEligibility(x) {
  if(x.exact_negative_review==="retired")return "retired";
  if(x.record_role==="evidence-only")return "historical-only";
  const decisions=[x.decision,x.exact_negative_review,x.authored_publication_status,...(x.supplemental_receipts||[]).map(r=>r.decision)].map(v=>String(v||"").toUpperCase().replace(/[-_]/g," "));
  if(decisions.some(v=>/\bREJECT(?:ED)?\b/.test(v)))return "rejected";
  if(decisions.some(v=>/\bREFERENCE ONLY\b|\bRESEARCH ONLY\b|\bREFERENCE NOT FEATURED\b|\bVALUABLE REFERENCE\b/.test(v)))return "reference-only";
  return "unassessed";
}

// Content digest independent of repository commit, version label and package location.
// Hash canonical Git object bytes, including file paths and executable/symlink modes.
// Never download, execute or follow symlinks in an authored package.
function authoredPackageSha256(a, sourceCommit) {
  const root=a.package_path;
  if(typeof root!=="string"||!root.startsWith("skills/authored/")||root.includes("..")||a.entrypoint!==root+"/SKILL.md")throw Error("Invalid authored package path: "+a.id);
  const tree=execFileSync("git",["rev-parse",sourceCommit+":"+root],{encoding:"utf8"}).trim();
  const blob=execFileSync("git",["rev-parse",sourceCommit+":"+a.entrypoint],{encoding:"utf8"}).trim();
  if(tree!==a.package_tree_sha||blob!==a.skill_blob_sha)throw Error("Authored fingerprint drift: "+a.id);
  const listing=execFileSync("git",["ls-tree","-r","-z",tree],{encoding:"utf8",maxBuffer:32*1024*1024});
  const manifest=listing.split("\0").filter(Boolean).map(line=>{
    const m=line.match(/^(100644|100755|120000) blob ([0-9a-f]{40})\t(.+)$/s);
    if(!m)throw Error("Unsupported authored tree entry: "+a.id);
    const data=execFileSync("git",["cat-file","blob",m[2]],{maxBuffer:32*1024*1024});
    return [m[1],m[3],createHash("sha256").update(data).digest("hex")];
  });
  if(!manifest.length)throw Error("Empty authored package: "+a.id);
  return stableId("skillz-package-manifest-v1\n"+JSON.stringify(manifest));
}

async function build(read, sourceCommit) {
  const manifest=JSON.parse(await read("registry/exports/skill-mason-v1/discovery-manifests.json"));
  const v2Manifest=JSON.parse(await read("registry/exports/skill-mason-v2/discovery-manifests.json"));
  const v2Export="registry/exports/skill-mason-v2/governed.ndjson";
  const v2Reviews=(await read(v2Export)).trim().split("\n").filter(Boolean).map(JSON.parse);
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
  // Q1-Q5 are separately adjudicated exact-pin candidate ledgers, not governed reviews.
  // Read their records, not the derived routing or macro summary counts.
  const familyPaths=v2Manifest.all_discovery_artifacts.filter(p=>/^registry\/discovery\/q[1-5]-.*-static-20261103\.json$/.test(p)).sort();
  let familyCount=0,familyTerminal=0,familyDeferred=0;
  const familyKeys=new Set();
  for(const p of familyPaths){
    const j=JSON.parse(await read(p));
    if(!Array.isArray(j.records)||j.rubric_dimensions?.length!==10||!validHash(j.source_pin)||!j.source_repository)throw Error("Unknown family review schema: "+p);
    const observed=new Map(j.source_manifest.paths.map(m=>[m.path,m]));
    if(observed.size!==j.source_manifest.paths.length||observed.size!==j.source_manifest.skill_md_paths_at_pin||observed.size!==j.records.length)throw Error("Incomplete family manifest: "+p);
    for(const [i,d] of j.records.entries()){
      const m=observed.get(d.canonical_path);
      if(d.source_repository!==j.source_repository||d.source_pin!==j.source_pin||!m||!validHash(d.skill_blob)||!validHash(d.package_tree)||m.skill_blob!==d.skill_blob||m.package_tree!==d.package_tree)throw Error("Family source identity mismatch: "+p+"#"+i);
      const k=identity(d.source_repository,d.canonical_path,d.source_pin);
      if(familyKeys.has(k))throw Error("Duplicate family decision: "+k);
      familyKeys.add(k);familyCount++;
      if(!["REFERENCE-ONLY","REJECT","DEFER"].includes(d.candidate_decision)||!validScore(d.score_20)||!Array.isArray(d.rubric_scores)||d.rubric_scores.length!==10||d.rubric_scores.some(v=>!Number.isInteger(v)||v<0||v>2)||d.rubric_scores.reduce((a,b)=>a+b,0)!==d.score_20)throw Error("Invalid family score/decision: "+p+"#"+i);
      const receipt=p+"#/records/"+i;
      const x=put({repository:d.source_repository,path:d.canonical_path,revision:d.source_pin,blob:d.skill_blob,tree:d.package_tree,kind:"family-"+d.shape,origin:"external",name:d.name,description:d.purpose_and_nontrigger,category:[d.capability_domain,d.capability_subdomain].filter(Boolean).join("/"),category_basis:"recorded-candidate-review",status:"pending",inventory:"Q1-Q5"});
      x.description ||= d.purpose_and_nontrigger;
      x.category ||= [d.capability_domain,d.capability_subdomain].filter(Boolean).join("/");
      if(!x.category_basis&&x.category)x.category_basis="recorded-candidate-review";
      if(x.score!==undefined||x.decision)throw Error("Overlapping static candidate decisions require adjudication: "+k);
      x.decision=d.candidate_decision;x.evidence=receipt;x.review_scope="static-candidate";x.reviewed=j.date;x.review_snapshot="Q1-Q5";
      if(d.candidate_decision==="DEFER"){familyDeferred++;x.status="deferred";x.score="";x.historical_score=String(d.score_20);x.historical_decision="DEFER";x.historical_evidence=receipt;}
      else{familyTerminal++;x.status="evaluated-static-candidate";x.score=String(d.score_20);}
    }
  }
  if(familyCount!==familyKeys.size||familyCount!==familyTerminal+familyDeferred)throw Error("Family decision accounting mismatch");
  // Recover supplemental static receipts without upgrading qualification or
  // transferring grades between source identities or package boundaries.
  const supplementalPaths=v2Manifest.all_discovery_artifacts.filter(p=>/\/q(?:6|8|10)-.*(?:static(?:-reviews)?|qualification-batch.*)-2026110[34]\.json$|\/q7-grant-proposal-cross-domain-reviews-20261103\.json$/.test(p)).sort();
  let supplementalGraded=0,supplementalUngraded=0;
  const supplementalKeys=new Set();
  for(const p of supplementalPaths){
    const j=JSON.parse(await read(p));
    const records=j.records||[j];
    for(const [i,d] of records.entries()){
      const s=d.source||d.scope||{};
      const repo=d.source_repository||d.repo||s.repository||s.source_repository;
      const pin=d.source_pin||d.pin||s.pin||s.commit||s.source_pin;
      const path=d.canonical_path||d.canonical_skill_path||d.skill_path||d.path||s.entrypoint||s.owned_skill_entrypoint||(s.package_path?s.package_path+"/SKILL.md":s.root_skill_blob?"SKILL.md":"");
      const blob=d.skill_blob||d.skill_blob_sha||d.blob||s.entrypoint_blob_sha||s.owned_skill_blob||s.entrypoint_blob||s.root_skill_blob;
      const tree=d.package_tree||d.complete_package_tree_sha||d.complete_source_package_tree_sha||d.complete_package_git_tree_sha||d.tree||s.package_tree_sha||s.package_tree||s.owned_package_tree||"";
      const score=d.score_20??d.grade_20??d.rubric_score_20??d.grade;
      const decision=d.candidate_decision||d.qualification_decision||d.static_disposition||d.disposition||d.final_decision||d.decision||d.status;
      const rubric=d.rubric_scores||d.ten_axis_scores;
      const axes=Array.isArray(rubric)?rubric:Object.values(rubric||{});
      if(!repo||!path||!validHash(pin)||!validHash(blob)||tree&&!validHash(tree)||!decision)throw Error("Supplemental identity invalid: "+p+"#"+i);
      const receipt=p+(j.records?"#/records/"+i:"#");
      if(supplementalKeys.has(receipt))throw Error("Duplicate supplemental receipt: "+receipt);
      supplementalKeys.add(receipt);
      const graded=score!==undefined;
      if(graded&&(!validScore(score)||axes.length!==10||axes.some(v=>!Number.isInteger(v)||v<0||v>2)||axes.reduce((a,b)=>a+b,0)!==score))throw Error("Supplemental rubric invalid: "+receipt);
      if(!graded&&decision!=="DISCOVERY ONLY; ungraded")throw Error("Missing supplemental score: "+receipt);
      if(graded)supplementalGraded++;else supplementalUngraded++;
      const k=identity(repo,path,pin),old=rows.get(k);
      // Preserve differing fingerprints separately, never merge their scores.
      const conflict=old&&(old.blob&&old.blob!==blob||old.tree&&tree&&old.tree!==tree);
      const record={repository:repo,path,revision:pin,blob,tree,kind:"supplemental-source",origin:"external",name:d.name||leaf(path),status:"pending",inventory:"Q6-Q10"};
      let x;
      if(conflict){x=record;rows.set(JSON.stringify(["supplemental-conflict",receipt]),x);}
      else x=put(record);
      const entry={receipt,score:graded?score:null,decision,scope:"recorded-static-review",date:j.date||j.as_of||"",blob,tree};
      (x.supplemental_receipts||=[]).push(entry);
      // Earlier candidate scores and separate qualification decisions remain
      // distinct. Supplemental grades are historical receipts, not eligibility.
    }
  }
  // Standalone aviation and robotics reviews are separate from the frontier.
  const standalonePaths=[
    "registry/discovery/aviation-four-pinned-static-20261102.json",
    "registry/discovery/robotics-two-complete-package-static-20261102.json",
    "registry/discovery/robotics-two-remote-image-complete-static-20261102.json"
  ];
  let standaloneGraded=0;
  for(const p of standalonePaths){
    const j=JSON.parse(await read(p));
    const aviation=p.includes("/aviation-"),remote=p.includes("-remote-image-");
    const records=aviation?j.source_vetting_records:j.results;
    if(!Array.isArray(records)||records.length!==(aviation?4:2))throw Error("Standalone ledger shape: "+p);
    for(const [i,d] of records.entries()){
      const repo=aviation?d.repository:remote?d.source_repo:j.source;
      const pin=aviation||remote?d.source_commit:d.source_revision;
      const path=aviation?d.skill_path:d.path+"/SKILL.md";
      const blob=aviation?d.entrypoint_blob_sha:remote?d.entrypoint_git_blob_sha:d.entrypoint_sha;
      const tree=d.package_tree_sha;
      const score=aviation?d.rubric?.score:remote?d.total:d.score_total;
      const axes=aviation?Object.values(d.rubric?.dimensions||{}):remote?Object.values(d.dimension_scores||{}).map(v=>v.score):d.scores;
      const decision=aviation?d.static_candidate_disposition:remote?d.disposition:d.static_disposition;
      const receipt=p+"#/"+(aviation?"source_vetting_records":"results")+"/"+i;
      if(!repo||repo!==j.source||!path.endsWith("/SKILL.md")||!validHash(pin)||pin!==(j.source_revision||j.pin||j.source_pin)||!validHash(blob)||!validHash(tree)||!validScore(score)||!["REFERENCE-ONLY","REJECT_UNCHANGED"].includes(decision))throw Error("Standalone identity/grade invalid: "+receipt);
      if(!Array.isArray(axes)||axes.length!==10||axes.some(v=>!Number.isInteger(v)||v<0||v>2)||axes.reduce((a,b)=>a+b,0)!==score)throw Error("Standalone rubric invalid: "+receipt);
      const k=identity(repo,path,pin),old=rows.get(k);
      const conflict=old&&(old.blob&&old.blob!==blob||old.tree&&old.tree!==tree);
      const record={repository:repo,path,revision:pin,blob,tree,kind:"standalone-source",origin:"external",name:leaf(path),status:"pending",inventory:"standalone-reviews"};
      let x;
      if(conflict){x=record;rows.set(JSON.stringify(["standalone-conflict",receipt]),x);}
      else x=put(record);
      if(supplementalKeys.has(receipt))throw Error("Duplicate standalone receipt: "+receipt);
      supplementalKeys.add(receipt);
      (x.supplemental_receipts||=[]).push({receipt,score,decision,scope:"recorded-static-review",rubric_validation:"ten-axis-arithmetic",date:j.date||"",blob,tree});
      standaloneGraded++;
    }
  }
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
    if(!separate&&exactReview){
      x.evidence_linked_routes=[...new Set(g.capability_mapping.evidence_linked_paths||[])];
      if(["rejected","retired"].includes(g.review.semantic_status))x.exact_negative_review=g.review.semantic_status;
    }
    x.license ||= g.rights.recorded_license||"";
    x.review_snapshot="registry/exports/skill-mason-v1/governed.ndjson#record="+g.record_id;
    if(!x.historical_evidence)x.historical_evidence=g.evidence.verification;
    x.historical_score=g.review.rubric_score;
    x.historical_decision=g.review.semantic_status;
    if(!x.score&&x.status!=="deferred"&&/^\d+\/20$/.test(g.review.rubric_score)&&validScore(g.review.rubric_score.split("/")[0])&&!separate&&exactReview&&g.evidence.verification&&path&&repo){
      x.score=g.review.rubric_score.split("/")[0];x.status="evaluated-static-snapshot";x.decision=g.review.semantic_status;x.evidence=g.evidence.verification;x.review_scope=validHash(tree)?"recorded-tree-review":"recorded-entrypoint-review";x.reviewed=g.review.original_review_date||g.review.recorded_last_verified_at||"";
    }
  }
  // Preserve changed/added successor receipts as historical snapshots. Unchanged
  // records reuse the v1 receipt; historical first-party scores never become current.
  const oldReviews=new Map(reviews.map(g=>[g.record_id,g]));
  if(oldReviews.size!==reviews.length)throw Error("Duplicate v1 review IDs");
  const v2Ids=new Set();let v2Added=0,v2Changed=0,v2Unchanged=0;
  for(const [i,g] of v2Reviews.entries()){
    if(v2Ids.has(g.record_id))throw Error("Duplicate v2 review ID "+g.record_id);
    v2Ids.add(g.record_id);
    const old=oldReviews.get(g.record_id);
    if(old&&JSON.stringify(old)===JSON.stringify(g)){v2Unchanged++;continue;}
    if(old)v2Changed++;else v2Added++;
    if(!["first-party","third-party"].includes(g.source_class))throw Error("Unknown v2 source class");
    const x={record_id:g.record_id,repository:normalize(g.origin.repository),path:g.origin.path,revision:g.origin.first_party_snapshot_pin||g.origin.recorded_pin,blob:g.identity.entrypoint_git_blob_sha1,tree:g.identity.package_git_tree_sha1,fingerprint:g.identity.recorded_fingerprint,fingerprint_algorithm:g.identity.recorded_fingerprint_algorithm,kind:"historical-review-successor",origin:g.source_class==="first-party"?"first-party-historical":"external",name:g.declared_identity.skill_name,status:"historical",inventory:"review-export-v2",license:g.rights.recorded_license,historical_score:g.review.rubric_score,historical_decision:g.review.semantic_status,historical_evidence:g.evidence.verification,review_snapshot:v2Export+"#line="+(i+1)};
    if(g.source_class==="first-party")historicalFirstParty++;
    rows.set(JSON.stringify(["review-export-v2",g.record_id]),x);
  }
  const v2Removed=reviews.filter(g=>!v2Ids.has(g.record_id)).length;
  if(v2Added+v2Changed+v2Unchanged!==v2Reviews.length||v2Changed+v2Unchanged+v2Removed!==reviews.length)throw Error("Review snapshot accounting mismatch");
  for(const a of authored.skills){
    const body=await read(a.entrypoint);
    const description=authoredDescription(body);
    const package_sha256=authoredPackageSha256(a,sourceCommit);
    const x=put({record_id:a.id,repository:"Knapp-Kevin/skillz",path:a.entrypoint,revision:sourceCommit,blob:a.skill_blob_sha,tree:a.package_tree_sha,kind:"authored",origin:"authored",name:a.display_name,description,category:(a.capability_paths||[]).join(";"),category_basis:"authored-declared",status:a.review_status||"pending",inventory:"authored",version:a.package_version,license:a.license_spdx,evidence:a.verification_path,review_scope:"current-authored-index",package_sha256,authored_publication_status:a.publication_status});
    if(x.status==="verified"&&/^\d+\/20$/.test(a.review_score)&&validScore(a.review_score.split("/")[0])&&validHash(a.skill_blob_sha)&&validHash(a.package_tree_sha)&&a.verification_path)x.score=a.review_score.split("/")[0];
  }
  const list=[...rows.values()].sort((a,b)=>JSON.stringify([a.repository,a.path,a.revision,a.record_id]).localeCompare(JSON.stringify([b.repository,b.path,b.revision,b.record_id]),"en"));
  const baseline=list.filter(x=>x.inventory.split(";").includes("G1-G3"));
  if(baseline.length!==discoveryCount)throw Error("Discovery observation identity collision");
  if(list.filter(x=>x.origin==="authored").length!==authored.skills.length)throw Error("Authored inventory mismatch");
  if(list.filter(x=>x.inventory.split(";").includes("frontier")).length!==frontierCount)throw Error("Frontier identity collision");
  for(const x of list)x.lineage_id=x.repository&&x.path?lineage(x.repository,x.path):"";
  // Legacy evidence cannot establish new quality or eligibility.
  const qualityDimensions=["effectiveness","completeness","reliability","activation_precision","efficiency","resilience","adaptability","usability","self_sufficiency","added_value"];
  const classificationFields=["capability_domain","capability_subdomain","industry","function","task_type","intended_outcome","lifecycle_stage","classification_basis"];
  const compatibilityFields=["target_model_family","target_model_version","target_agent_host","required_capabilities","reasoning_requirements","operating_system","dependencies","model_assumptions","portability","tested_environments","compatibility_evidence"];
  const qualificationFields=["security_gate","authority_gate","privacy_gate","rights_gate","dependency_gate","host_gate","source_integrity_gate","originality","evidence_maturity","usage_eligibility","qualification_scope"];
  const availabilityFields=["source_access","acquisition_terms","license_scope","license_evidence","rights_use","rights_adapt","rights_redistribute","commercial_use","license_obligations","availability_status"];
  for(const [key,x] of rows){
    x.index_row_id=stableId(key);
    x.skill_id=stableId(x.origin==="authored"?JSON.stringify(["authored",x.record_id]):x.lineage_id||key);
    x.revision_id=stableId(JSON.stringify([x.skill_id,x.revision||"",x.blob||"",x.tree||""]));
    x.record_role=x.exact_negative_review==="retired"||x.status==="historical"||x.origin==="first-party-historical"||key.startsWith('["review-conflict"')||key.startsWith('["supplemental-conflict"')||key.startsWith('["standalone-conflict"')?"evidence-only":"candidate";
    x.classification_basis=x.category_basis||"unknown";
    // Preserve observed classifications, including explicitly heuristic labels.
    const routes=x.evidence_linked_routes?.length?x.evidence_linked_routes:String(x.category||"").split(";").map(v=>v.trim()).filter(Boolean);
    const domains=[...new Set(routes.map(v=>v.split("/")[0]))];
    const subdomains=[...new Set(routes.filter(v=>v.includes("/")).map(v=>v.split("/").slice(1).join("/")))];
    if(x.evidence_linked_routes?.length||["heuristic","authored-declared","recorded-candidate-review"].includes(x.category_basis)){
      if(x.evidence_linked_routes?.length)x.classification_basis="recorded-evidence-linked";
      x.capability_domain=domains;
      x.capability_subdomain=subdomains;
    }
    for(const f of qualityDimensions)x[f]="";
    for(const f of qualificationFields)x[f]="unknown";
    // License labels are historical declarations, not permission or access receipts.
    for(const f of availabilityFields)x[f]="unknown";
    x.license_evidence="";
    x.license_obligations="";
    x.availability_status=x.record_role==="evidence-only"?"historical-only":"unknown";
    x.usage_eligibility=negativeEligibility(x);
    x.evidence_maturity=x.evidence||x.historical_evidence||x.supplemental_receipts?.length?"historical-static-recorded":"unassessed";
    x.legacy_score=x.score??"";
    x.legacy_decision=x.decision??"";
  }
  const fields=["skill_id","revision_id","index_row_id","record_role","name","description","version","repository","path","revision","origin","kind","blob","tree","package_sha256","evaluated_package_sha256",...classificationFields,...qualityDimensions,...compatibilityFields,...availabilityFields,...qualificationFields,"quality_evidence","record_id","category","category_basis","fingerprint","fingerprint_algorithm","status","legacy_score","legacy_decision","review_scope","evidence","license","reviewed","historical_score","historical_decision","historical_evidence","review_snapshot","supplemental_receipts","inventory"];
  // Spreadsheet formula injection: preserve source values in archival evidence;
  // prefix formula-like text cells before CSV serialization. Scores are nonnegative.
  const escape=v=>{let s=String(Array.isArray(v)?JSON.stringify(v):v??"");if(/^[\s\uFEFF]*[=+\-@]|^[\t\r\n]/.test(s))s="'"+s;return /[",\r\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s;};
  const csv=fields.join(",")+"\n"+list.map(x=>fields.map(f=>escape(x[f])).join(",")).join("\n")+"\n";
  const first=baseline.filter(x=>x.kind==="first-class-candidate");
  return {csv,counts:{recorded_skill_paths:baseline.length,first_class_skill_paths:first.length,source_repositories:new Set(baseline.map(x=>x.repository)).size,authored_skills:authored.skills.length,historical_first_party_review_records:historicalFirstParty,family_evaluation_records:familyCount,family_terminal_evaluations:familyTerminal,family_deferred:familyDeferred,supplemental_graded_receipts:supplementalGraded,supplemental_ungraded_receipts:supplementalUngraded,standalone_graded_receipts:standaloneGraded,v2_added_receipts:v2Added,v2_changed_receipts:v2Changed,v2_unchanged_receipts:v2Unchanged,v2_removed_retained:v2Removed,union_rows:list.length,distinct_source_path_lineages:new Set(list.map(x=>x.lineage_id).filter(Boolean)).size,first_class_with_static_candidate_score:first.filter(x=>x.review_scope==="static-candidate"&&x.score!==undefined&&x.score!=="").length,first_class_with_entrypoint_only_score:first.filter(x=>x.review_scope==="recorded-entrypoint-review").length,first_class_with_tree_review_score:first.filter(x=>x.review_scope==="recorded-tree-review").length,first_class_with_recorded_score:first.filter(x=>x.score!==undefined&&x.score!=="").length,authored_with_recorded_score:list.filter(x=>x.origin==="authored"&&x.score!==undefined&&x.score!=="").length}};
}
const commit=process.argv[2];
if(!/^[0-9a-f]{40}$/.test(commit||"")||execFileSync("git",["rev-parse","HEAD"],{encoding:"utf8"}).trim()!==commit)throw Error("Supply the exact checked-out source commit");
if(execFileSync("git",["status","--porcelain","--untracked-files=no"],{encoding:"utf8"}).trim())throw Error("Tracked input files must be clean");
const result=await build(path=>readFile(path,"utf8"),commit);
await writeFile(process.argv[3]||"registry/skills.csv",result.csv,{encoding:"utf8",flag:"wx"});
console.log(JSON.stringify(result.counts,null,2));

#!/usr/bin/env node
// Skillz Q8 direct-source review graphic. Deterministic, network-free, no source scripts executed.
// Add each new exact-source review ledger to this manifest; counts derive from actual records.
import {readFileSync,writeFileSync} from "node:fs";
import {resolve,dirname} from "node:path";
import {fileURLToPath} from "node:url";
const ROOT=resolve(dirname(fileURLToPath(import.meta.url)),"..");
const FILE=p=>JSON.parse(readFileSync(resolve(ROOT,p),"utf8"));
const HISTORICAL="registry/security/q12-featured-security-evidence-reconciliation-20261103.json";
const REVIEW_LEDGERS=[
  "registry/security/third-party-three-failed-static-dispositions-20261105.json",
  "registry/security/remaining-q8-four-failed-static-dispositions-20261105.json",
  "registry/security/q8-three-incomplete-high-risk-static-dispositions-20261105.json",
  "registry/security/q8-three-incomplete-privacy-and-code-static-dispositions-20261105.json",
  "registry/security/q8-three-incomplete-execution-and-rights-static-dispositions-20261105.json",
  "registry/security/q8-two-incomplete-dss-and-student-privacy-static-dispositions-20261105.json",
  "registry/security/q8-three-incomplete-provider-robot-reliability-static-dispositions-20261105.json",
  "registry/security/q8-three-incomplete-jobsearch-blender-ink-static-dispositions-20261105.json",
  "registry/security/q8-three-incomplete-transcript-continuity-media-static-dispositions-20261105.json",
  "registry/security/q8-three-incomplete-music-boundaries-static-dispositions-20261123.json",
  "registry/security/q8-two-incomplete-arrangement-edm-static-dispositions-20261126.json",
  "registry/security/q8-one-incomplete-symbolic-score-static-disposition-20261126.json",
  "registry/security/q8-two-incomplete-radiology-static-dispositions-20261126.json",
  "registry/security/q8-one-incomplete-video-scoring-static-disposition-20261126.json",
  "registry/security/q8-one-incomplete-caail-static-disposition-20261127.json",
  "registry/security/q8-one-incomplete-gtm-deal-pulse-static-disposition-20261128.json"
];
const BOUNDED_LEDGERS=["registry/security/q8-boltz-bounded-security-inspection-20261128.json","registry/security/q8-brains-candidate-isolation-bounded-inspection-20261128.json"];
const REFRESH_LEDGERS=["registry/review-freshness/q8-rerun-urdf-upstream-static-refresh-20261105.json","registry/review-freshness/q8-caail-upstream-static-refresh-20261127.json"];
const TEMPLATE="<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"1200\" height=\"650\" viewBox=\"0 0 1200 650\" role=\"img\" aria-labelledby=\"title desc\">\n<title id=\"title\">Skillz Q8 risk-review progress, November 28 2026</title>\n<desc id=\"desc\">Direct exact-version static content review progress: @@FAILED_DONE@@ of @@FAILED_TOTAL@@ historically failed packages and @@INCOMPLETE_DONE@@ of @@INCOMPLETE_TOTAL@@ historically incomplete packages reviewed. @@LEFT@@ incomplete packages remain. Historical scanner states unchanged. No observed behavioral acceptance or unchanged-use approvals.</desc>\n<rect width=\"1200\" height=\"650\" fill=\"#0b162a\"/>\n<rect x=\"22\" y=\"20\" width=\"1156\" height=\"610\" rx=\"23\" fill=\"#14263d\" stroke=\"#2a4462\"/>\n<text x=\"54\" y=\"65\" font-family=\"Arial,sans-serif\" font-size=\"26\" font-weight=\"700\" fill=\"#f2f6ff\">SKILLZ / DIRECT STATIC RISK REVIEWS</text>\n<text x=\"1148\" y=\"65\" font-family=\"Arial,sans-serif\" text-anchor=\"end\" font-size=\"14\" font-weight=\"700\" fill=\"#a6bdd5\">NOV 28, 2026</text>\n<text x=\"54\" y=\"96\" font-family=\"Arial,sans-serif\" font-size=\"17\" fill=\"#c9d7e8\">Pinned Q8 source packages, read as data. Scanner outcomes and permissions stay separate.</text>\n<rect x=\"53\" y=\"135\" width=\"526\" height=\"245\" rx=\"16\" fill=\"#213651\"/>\n<rect x=\"602\" y=\"135\" width=\"546\" height=\"245\" rx=\"16\" fill=\"#213651\"/>\n<text x=\"79\" y=\"180\" font-family=\"Arial,sans-serif\" font-size=\"18\" font-weight=\"700\" fill=\"#dde8f5\">HISTORICAL SCANNER: FAILED</text>\n<text x=\"628\" y=\"180\" font-family=\"Arial,sans-serif\" font-size=\"18\" font-weight=\"700\" fill=\"#dde8f5\">HISTORICAL SCANNER: INCOMPLETE</text>\n<text x=\"79\" y=\"259\" font-family=\"Arial,sans-serif\" font-size=\"49\" font-weight=\"800\" fill=\"#f2f6ff\">@@FAILED_DONE@@ / @@FAILED_TOTAL@@</text>\n<text x=\"628\" y=\"259\" font-family=\"Arial,sans-serif\" font-size=\"49\" font-weight=\"800\" fill=\"#f2f6ff\">@@INCOMPLETE_DONE@@ / @@INCOMPLETE_TOTAL@@</text>\n<rect x=\"79\" y=\"293\" width=\"470\" height=\"20\" rx=\"10\" fill=\"#334962\"/>\n<rect x=\"79\" y=\"293\" width=\"@@FAIL_FILL@@\" height=\"20\" rx=\"10\" fill=\"#46cbb6\"/>\n<rect x=\"628\" y=\"293\" width=\"470\" height=\"20\" rx=\"10\" fill=\"#334962\"/>\n<rect x=\"628\" y=\"293\" width=\"@@INCOMPLETE_FILL@@\" height=\"20\" rx=\"10\" fill=\"#46cbb6\"/>\n<text x=\"79\" y=\"345\" font-family=\"Arial,sans-serif\" font-size=\"17\" fill=\"#c0d4e4\">All failed-source cases have bounded review records</text>\n<text x=\"628\" y=\"345\" font-family=\"Arial,sans-serif\" font-size=\"17\" fill=\"#c0d4e4\">@@LEFT@@ still need targeted direct content review</text>\n<rect x=\"53\" y=\"406\" width=\"1095\" height=\"168\" rx=\"16\" fill=\"#1c3149\"/>\n<text x=\"79\" y=\"443\" font-family=\"Arial,sans-serif\" font-size=\"17\" font-weight=\"700\" fill=\"#d8e8f8\">TARGETED HISTORICALLY FLAGGED FRONTIER</text>\n<text x=\"79\" y=\"503\" font-family=\"Arial,sans-serif\" font-size=\"36\" font-weight=\"750\" fill=\"#f1f6ff\">@@ADJUDICATED@@ / @@FLAGGED_TOTAL@@</text>\n<text x=\"320\" y=\"499\" font-family=\"Arial,sans-serif\" font-size=\"16\" fill=\"#c0d4e4\">direct static security dispositions</text>\n<text x=\"79\" y=\"547\" font-family=\"Arial,sans-serif\" font-size=\"15\" fill=\"#b7cde2\">10 other Q8 scanner PASS · @@REFRESHED@@ newer-source re-reviewed · @@UPDATES_AVAILABLE@@ awaiting re-review.</text>\n<line x1=\"775\" y1=\"429\" x2=\"775\" y2=\"549\" stroke=\"#466079\" stroke-width=\"1\"/>\n<text x=\"802\" y=\"458\" font-family=\"Arial,sans-serif\" font-size=\"16\" fill=\"#c0d4e4\">Current unchanged-use approvals</text>\n<text x=\"802\" y=\"507\" font-family=\"Arial,sans-serif\" font-size=\"34\" font-weight=\"800\" fill=\"#f1f6ff\">0</text>\n<text x=\"853\" y=\"507\" font-family=\"Arial,sans-serif\" font-size=\"15\" fill=\"#c0d4e4\">behavioral passes: 0</text>\n<text x=\"54\" y=\"609\" font-family=\"Arial,sans-serif\" font-size=\"15\" fill=\"#a9c0d8\">Exact-source reviews are not scanner reruns, host tests, rights clearance, or permission to execute.</text>\n</svg>\n";
function verifyAndCount(history, ledgers, refreshes=[]) {
  if(!Array.isArray(history?.records)||history.records.length!==50)throw Error("Historical Q8 population missing or changed");
  const counts={passed:0,failed:0,incomplete:0},sourceById=new Map();
  for(const item of history.records) {
    if(sourceById.has(item.id)||!(item.gate_state in counts))throw Error("Duplicate or unknown original scanner record");
    counts[item.gate_state]++;sourceById.set(item.id,item);
  }
  if(counts.passed!==10||counts.failed!==7||counts.incomplete!==33)throw Error("Historical scanner denominators changed");
  const reviewed=new Set(),stale=new Map();let reviewedFailed=0,reviewedIncomplete=0;
  for(const ledger of ledgers) {
    if(!Array.isArray(ledger?.records))throw Error("Review ledger missing records");
    for(const record of ledger.records) {
      if(record.review_scope==="bounded-security-inspection"||record.completion_credit===false)throw Error("Partial review cannot count: "+record.id);
      if(reviewed.has(record.id))throw Error("Duplicate reviewed package: "+record.id);
      reviewed.add(record.id);
      const original=sourceById.get(record.id),base=record.source||{};
      const blob=base.skill_md_git_blob_sha||base.skill_md_blob_sha||record.source_blob_sha||record.skill_blob_sha;
      const tree=base.complete_package_git_tree_sha||base.package_tree_sha||record.complete_package_tree_sha||record.package_tree_sha;
      const state=record.historical_scanner_state||record.historical_scanner?.state||"failed";
      const digest=record.historical_scan?.report_sha256||record.historical_scanner?.report_sha256;
      const rubric=record.static_rubric||record.rubric,score=record.static_score??record.score_total;
      if(!original||!["failed","incomplete"].includes(state)||original.gate_state!==state)throw Error("Review has wrong historical state: "+record.id);
      if(!blob||!tree||blob!==original.source.skill_md_blob_sha||tree!==original.source.package_tree_sha)throw Error("Exact Git identity mismatch: "+record.id);
      if(digest!==original.evidence?.report_sha256)throw Error("Original scanner receipt mismatch: "+record.id);
      if(!rubric||Object.keys(rubric).length!==10||!Object.values(rubric).every(x=>Number.isInteger(x)&&x>=0&&x<=2)||Object.values(rubric).reduce((x,y)=>x+y,0)!==score)throw Error("Ten-axis review rubric mismatch: "+record.id);
      if(record.unchanged_use_approved!==false)throw Error("Missing unchanged-use hold: "+record.id);
      if(base.recovery!==undefined) {
        const recovery=base.recovery;
        if(recovery.method!=="exact-package-tree-on-current-head"||recovery.historical_commit_retrieved!==false||base.pin!==original.source.revision||!(/^[a-f0-9]{40}$/.test(recovery.observed_revision||""))||recovery.observed_revision===base.pin||recovery.observed_revision!==base.upstream_head_checked||recovery.observed_package_tree_sha!==tree||recovery.observed_skill_md_blob_sha!==blob||record.owned_files?.["SKILL.md"]!==blob||base.current_head_package_tree_matches_pin!==true)throw Error("Invalid recovered exact-tree provenance: "+record.id);
      }
      if(record.source?.current_head_package_tree_matches_pin===false)stale.set(record.id,{tree:original.source.package_tree_sha,blob:original.source.skill_md_blob_sha});
      if(state==="failed")reviewedFailed++;else reviewedIncomplete++;
    }
  }
  if(reviewedFailed>counts.failed||reviewedIncomplete>counts.incomplete)throw Error("Reviewed count exceeds population");
  const covered=new Set();
  for(const receipt of refreshes) {
    const previous=stale.get(receipt.source_id),old=sourceById.get(receipt.source_id),now=receipt.refreshed_source,origin=receipt.historical_source;
    if(!previous||!old||covered.has(receipt.source_id)||!now||!origin)throw Error("Unmatched or duplicate freshness receipt");
    if(origin.pin!==old.source.revision||origin.package_tree_sha!==previous.tree||origin.skill_md_git_blob_sha!==previous.blob||origin.scanner_report_sha256!==old.evidence.report_sha256)throw Error("Refresh does not match the reviewed historical source");
    if(!/^[a-f0-9]{40}$/.test(now.complete_package_tree_sha||"")||!/^[a-f0-9]{40}$/.test(now.skill_md_git_blob_sha||"")||now.complete_package_tree_sha===previous.tree||now.skill_md_git_blob_sha===previous.blob)throw Error("Missing changed tree/blob identity");
    if(now.files?.["SKILL.md"]!==now.skill_md_git_blob_sha||receipt.current_static_review?.unchanged_use_approved!==false||receipt.current_static_review?.scanner_for_current_tree!=="not-run"||receipt.current_static_review?.host_behavior_observed!==false)throw Error("Unauthorized or incomplete refresh record");
    covered.add(receipt.source_id);
  }
  const updatesAvailable=stale.size-covered.size;
  return {FAILED_DONE:reviewedFailed,FAILED_TOTAL:counts.failed,INCOMPLETE_DONE:reviewedIncomplete,INCOMPLETE_TOTAL:counts.incomplete,LEFT:counts.incomplete-reviewedIncomplete,ADJUDICATED:reviewed.size,UPDATES_AVAILABLE:updatesAvailable,REFRESHED:covered.size,FLAGGED_TOTAL:counts.failed+counts.incomplete,FAIL_FILL:Math.round(reviewedFailed/counts.failed*470),INCOMPLETE_FILL:Math.round(reviewedIncomplete/counts.incomplete*470)};
}
function verifyBounded(history,ledgers,bounded) {
  const originals=new Map(history.records.map(r=>[r.id,r]));
  const complete=new Set(ledgers.flatMap(l=>l.records.map(r=>r.id))),seen=new Set();
  for(const r of bounded) {
    const o=originals.get(r.id),s=r.source||{},scan=r.historical_scan||{},files=r.owned_file_inventory;
    if(!o||o.gate_state!=="incomplete"||seen.has(r.id)||complete.has(r.id)||r.kind!=="q8-bounded-security-inspection"||r.review_scope!=="bounded-security-inspection"||r.completion_credit!==false||r.unchanged_use_approved!==false||r.new_scanner_executed!==false||r.host_behavior_observed!==false||r.scientific_functionality_qualified!==false)throw Error("Invalid bounded review status: "+r.id);
    if(s.repository!==o.source.repository||s.pin!==o.source.revision||s.package_tree_sha!==o.source.package_tree_sha||s.skill_md_blob_sha!==o.source.skill_md_blob_sha||scan.state!==o.gate_state||scan.report_sha256!==o.evidence.report_sha256||JSON.stringify(scan.findings)!==JSON.stringify(o.findings)||JSON.stringify(scan.incomplete_reasons)!==JSON.stringify(o.incomplete_reasons))throw Error("Bounded review identity mismatch: "+r.id);
    if(!files||!Number.isInteger(r.owned_file_count)||r.owned_file_count<1||Object.keys(files).length!==r.owned_file_count||files["SKILL.md"]!==s.skill_md_blob_sha||!Object.values(files).every(v=>/^[a-f0-9]{40}$/.test(v)))throw Error("Bounded review inventory mismatch: "+r.id);
    if(r.incremental_review) {
      const p=r.incremental_review;
      if(p.baseline_path!=="registry/security/brains-resume-373-file-fingerprint-inventory-and-risk-triage-20261105.json")throw Error("Unapproved incremental baseline: "+r.id);
      const base=FILE("registry/security/brains-resume-373-file-fingerprint-inventory-and-risk-triage-20261105.json"),inventory=new Map(base.files.map(f=>[f.path,f])),prior=base.files.filter(f=>f.inspection==="risk-content-read").length,reads=Object.entries(p.new_content_reads||{});
      if(base.q8_id!==r.id||base.source.pin!==s.pin||base.source.complete_root_package_tree_sha!==s.package_tree_sha||inventory.size!==r.owned_file_count||base.files.length!==inventory.size||!base.files.every(f=>files[f.path]===f.blob_sha)||prior!==p.baseline_content_read||reads.length!==p.new_content_read_count||!reads.every(([path,sha])=>inventory.get(path)?.inspection==="git-object-index-only"&&inventory.get(path)?.blob_sha===sha)||p.cumulative_content_read!==prior+reads.length||p.indexed_only_remaining!==r.owned_file_count-p.cumulative_content_read)throw Error("Incremental inspection coverage mismatch: "+r.id);
      if(!Array.isArray(p.batches)||p.batches.length===0)throw Error("Missing incremental review batches: "+r.id);
      const batchIds=new Set(),batchPaths=new Set();
      for(const batch of p.batches) {
        if(typeof batch.id!=="string"||!batch.id||batchIds.has(batch.id)||!Array.isArray(batch.paths)||!Number.isInteger(batch.count)||batch.count<1||batch.count!==batch.paths.length)throw Error("Invalid incremental batch: "+r.id);
        batchIds.add(batch.id);
        for(const path of batch.paths) {
          if(batchPaths.has(path)||!Object.hasOwn(p.new_content_reads,path))throw Error("Duplicate or unknown incremental batch path: "+r.id);
          batchPaths.add(path);
        }
      }
      if(batchPaths.size!==reads.length)throw Error("Incomplete incremental batch coverage: "+r.id);
    }
    seen.add(r.id);
  }
  return seen.size;
}
function render(model) {
  let svg=TEMPLATE;
  for(const [key,value] of Object.entries(model))svg=svg.replaceAll("@@"+key+"@@",String(value));
  if(svg.includes("@@"))throw Error("Unexpanded chart placeholder");
  return svg;
}
const original=FILE(HISTORICAL),reviewed=REVIEW_LEDGERS.map(FILE),refreshed=REFRESH_LEDGERS.map(FILE);
function verifyClaimCautions(index,bounded) {
  if(index.kind!=="claim-integrity-caution-index"||index.coverage!=="incremental-not-exhaustive"||!Array.isArray(index.records))throw Error("Invalid claim caution index");
  const seen=new Set();
  for(const r of index.records) {
    const key=r.id+"@"+r.source?.package_tree_sha,receipt=bounded.find(b=>b.id===r.id&&b.source?.pin===r.source?.pin&&b.source?.package_tree_sha===r.source?.package_tree_sha);
    if(seen.has(key)||!receipt||r.source.repository!==receipt.source.repository||r.source.skill_md_blob_sha!==receipt.source.skill_md_blob_sha||r.evidence_receipt!==BOUNDED_LEDGERS[bounded.indexOf(receipt)])throw Error("Unbound claim caution: "+key);
    if(r.claim_integrity!=="material-contradiction"||r.capability_value!=="retained-for-discovery"||r.intent!=="not-established"||r.review_priority!=="elevated"||r.functional_quality!=="unverified"||r.unchanged_use!=="held-existing-material-risk-and-incomplete-review"||receipt.unchanged_use_approved!==false||r.evidence_limits?.host_behavior_observed!==false||r.evidence_limits?.new_scanner_executed!==false||r.evidence_limits?.actual_breach_established!==false||r.evidence_limits?.full_review_complete!==false)throw Error("Unsupported claim caution disposition: "+key);
    if(!Array.isArray(r.claims)||!r.claims.length||!r.escalation?.next_review?.length||!r.escalation?.closure||!r.caution)throw Error("Missing claim caution evidence: "+key);
    const ids=new Set();
    for(const c of r.claims) {
      if(!c.id||ids.has(c.id)||c.status!=="contradicted"||!c.advertised||!c.actual||!c.consumer_impact||!c.claim_locations?.length||!c.evidence_locations?.length||![...c.claim_locations,...c.evidence_locations].every(l=>Object.hasOwn(receipt.owned_file_inventory,l.path)&&typeof l.lines==="string"&&l.lines.length))throw Error("Invalid claim evidence: "+key);
      ids.add(c.id);
    }
    seen.add(key);
  }
  for(const receipt of bounded) {
    if(receipt.claim_caution_required===true&&!seen.has(receipt.id+"@"+receipt.source.package_tree_sha))throw Error("Required claim caution missing: "+receipt.id);
  }
  return seen.size;
}
const bounded=BOUNDED_LEDGERS.map(FILE);
const claimCautions=FILE("registry/security/claim-integrity-cautions.json");
verifyClaimCautions(claimCautions,bounded);
verifyBounded(original,reviewed,bounded);
const model=verifyAndCount(original,reviewed,refreshed);
const output=render(model),destination=resolve(ROOT,"docs/assets/q8-direct-static-risk-review-progress.svg");
if(process.argv.includes("--self-test")) {
  function rejects(badHistorical,badLedgers,label,badRefreshes=refreshed) {try{verifyAndCount(badHistorical,badLedgers,badRefreshes)}catch{return;}throw Error("Adversarial invariant accepted: "+label);}
  const mutatedHistorical=structuredClone(original);mutatedHistorical.records[0].gate_state="passed";rejects(mutatedHistorical,reviewed,"inflated scanner status");
  const duplicate=structuredClone(reviewed);duplicate[duplicate.length-1].records[0].id=reviewed[0].records[0].id;rejects(original,duplicate,"duplicated review ID");
  const forged=structuredClone(reviewed);forged.at(-1).records[0].historical_scan.report_sha256="0".repeat(64);rejects(original,forged,"forged scanner digest");
  const wrongScore=structuredClone(reviewed);wrongScore.at(-1).records[0].static_score++;rejects(original,wrongScore,"rubric score mismatch");
  const unauthorized=structuredClone(reviewed);unauthorized.at(-1).records[0].unchanged_use_approved=true;rejects(original,unauthorized,"unauthorized unchanged-use approval");
  const wrongRefresh=structuredClone(refreshed);wrongRefresh[0].source_id="unknown";rejects(original,reviewed,"unmatched source refresh",wrongRefresh);
  const forgedRefresh=structuredClone(refreshed);forgedRefresh[0].current_static_review.unchanged_use_approved=true;rejects(original,reviewed,"forged refreshed approval",forgedRefresh);
  const recovered=structuredClone(reviewed);const recoveryRecord=recovered.flatMap(x=>x.records).find(x=>x.source?.recovery);if(recoveryRecord){recoveryRecord.source.recovery.historical_commit_retrieved=true;rejects(original,recovered,"false historical commit recovery");}
  const wrongRecovered=structuredClone(reviewed);const wrongRecoveryRecord=wrongRecovered.flatMap(x=>x.records).find(x=>x.source?.recovery);if(wrongRecoveryRecord){wrongRecoveryRecord.source.recovery.observed_package_tree_sha="0".repeat(40);rejects(original,wrongRecovered,"wrong recovered package tree");}
  function rejectsBounded(bad,completed,label) {try{verifyBounded(original,completed,bad)}catch{return;}throw Error("Bounded invariant accepted: "+label);}
  if(bounded.length) {
    for(const [label,mutate] of [["completion credit",r=>r.completion_credit=true],["approval",r=>r.unchanged_use_approved=true],["scanner digest",r=>r.historical_scan.report_sha256="0".repeat(64)],["inventory count",r=>r.owned_file_count++],["scientific qualification",r=>r.scientific_functionality_qualified=true]]) {
      const bad=structuredClone(bounded);mutate(bad[0]);rejectsBounded(bad,reviewed,label);
    }
    rejectsBounded(bounded,[...reviewed,{records:[{id:bounded[0].id}]}],"partial/full overlap");
    rejects(original,[...reviewed,{records:[bounded[0]]}],"partial in completed ledger");
  }
  const inc=bounded.findIndex(r=>r.incremental_review);
  if(inc>=0) {
    for(const [label,mutate] of [["unapproved baseline path",r=>r.incremental_review.baseline_path="../unapproved.json"],["inflated cumulative reads",r=>r.incremental_review.cumulative_content_read++],["duplicate baseline read",r=>r.incremental_review.new_content_reads["SKILL.md"]=r.owned_file_inventory["SKILL.md"]],["wrong new read blob",r=>r.incremental_review.new_content_reads[Object.keys(r.incremental_review.new_content_reads)[0]]="0".repeat(40)]]) {
      const bad=structuredClone(bounded);mutate(bad[inc]);rejectsBounded(bad,reviewed,label);
    }
  }
  if(inc>=0) {
    for(const [label,mutate] of [["missing batch",r=>r.incremental_review.batches.pop()],["duplicate batch path",r=>r.incremental_review.batches[1].paths[0]=r.incremental_review.batches[0].paths[0]],["inflated batch count",r=>r.incremental_review.batches[0].count++]]) {
      const bad=structuredClone(bounded);mutate(bad[inc]);rejectsBounded(bad,reviewed,label);
    }
  }
  if(claimCautions.records.length) {
    for(const [label,mutate] of [["unbound source",r=>r.source.package_tree_sha="0".repeat(40)],["automatic capability rejection",r=>r.capability_value="rejected"],["unsupported intent",r=>r.intent="deliberate"],["missing escalation",r=>r.review_priority="normal"],["warning as approval",r=>r.unchanged_use="approved"],["missing evidence",r=>r.claims[0].evidence_locations=[]]]) {
      const bad=structuredClone(claimCautions);mutate(bad.records[0]);let rejected=false;try{verifyClaimCautions(bad,bounded)}catch{rejected=true;}if(!rejected)throw Error("Claim caution invariant accepted: "+label);
    }
  }
  const missingCaution=structuredClone(claimCautions);missingCaution.records=[];
  if(bounded.some(r=>r.claim_caution_required===true)) {
    let rejected=false;try{verifyClaimCautions(missingCaution,bounded)}catch{rejected=true;}
    if(!rejected)throw Error("Required caution silently removed");
  }
  console.log("SELF-TEST PASS",JSON.stringify(model));
}else if(process.argv.includes("--check")) {
  if(readFileSync(destination,"utf8")!==output)throw Error("README risk-review SVG is stale");
  console.log("CHECK PASS",JSON.stringify(model));
}else {writeFileSync(destination,output);console.log("GRAPHIC WRITTEN",JSON.stringify(model));}

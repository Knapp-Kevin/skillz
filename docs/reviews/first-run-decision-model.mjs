// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Kevin Knapp
// Internal author development only. Run with node; not part of the portable skill.
// Reconstructed and rerun from the v0.4.2 abstract decision challenge.
// Finite abstract state assignments (including inconsistent inputs), not actual
// product tests, native agent behavior, source parsing, or evidence authentication.
// An initial nonfailure followed by an extra retry is deliberately out of model.
// Scope/time, identity, authorization, and recoverability are stipulated inputs.
// No network, disk reads, subprocesses, installers, or third-party dependencies.
function evaluate(){
  const values=["PASS_BOUNDED","FAIL_OBSERVED","HOLD_INCOMPLETE","NOT_RUN"];
  const booleans=[false,true], cases=[];
  for(const first of values)for(const retry of values)
    for(const allowed of booleans)for(const recoverable of booleans)
    for(const withinLimit of booleans)for(const transition of booleans)
    for(const sequenceKnown of booleans)for(const safe of booleans)for(const authority of booleans)
      cases.push({first,retry,allowed,recoverable,withinLimit,transition,sequenceKnown,safe,authority});
  function journey(c,m=""){
    const recovery=c.first==="FAIL_OBSERVED"&&c.retry==="PASS_BOUNDED"&&(c.allowed||m==="ignore-policy")&&(c.recoverable||m==="ignore-recoverable")&&(c.withinLimit||m==="ignore-limit")&&(c.transition||m==="ignore-transition")&&(c.sequenceKnown||m==="ignore-sequence")&&(c.safe||m==="ignore-safety")&&(c.authority||m==="ignore-authority");
    if(c.first==="FAIL_OBSERVED")return recovery?"PASS_BOUNDED":"FAIL_OBSERVED";
    if(m==="cherry-pick"&&c.retry==="PASS_BOUNDED")return "PASS_BOUNDED";
    if(!c.safe||!c.authority||!c.sequenceKnown)return c.first==="NOT_RUN"&&c.retry==="NOT_RUN"?"NOT_RUN":"HOLD_INCOMPLETE";
    if(c.first==="PASS_BOUNDED"&&c.retry==="NOT_RUN")return "PASS_BOUNDED";
    if(c.first==="NOT_RUN"&&c.retry==="NOT_RUN")return "NOT_RUN";
    return "HOLD_INCOMPLETE";
  }
  function oracle(c){
    const permittedRecovery=["FAIL_OBSERVED","PASS_BOUNDED",true,true,true,true,true,true,true];
    const signature=[c.first,c.retry,c.allowed,c.recoverable,c.withinLimit,c.transition,c.sequenceKnown,c.safe,c.authority];
    if(permittedRecovery.every((v,i)=>v===signature[i]))return "PASS_BOUNDED";
    if(c.first==="FAIL_OBSERVED")return "FAIL_OBSERVED";
    if(c.first==="NOT_RUN"&&c.retry==="NOT_RUN")return "NOT_RUN";
    if(c.first==="PASS_BOUNDED"&&c.retry==="NOT_RUN"&&[c.sequenceKnown,c.safe,c.authority].every(Boolean))return "PASS_BOUNDED";
    return "HOLD_INCOMPLETE";
  }
  const mutations=["ignore-policy","ignore-recoverable","ignore-limit","ignore-transition","ignore-sequence","ignore-safety","ignore-authority","cherry-pick"];
  const jm=cases.filter(c=>journey(c)!==oracle(c));
  const jmu=mutations.map(label=>({label,detections:cases.filter(c=>journey(c,label)!==oracle(c)).length}));
  const agg=[];
  for(const left of values)for(const right of values)for(const known of booleans)for(const nonempty of booleans)for(const unsafe of booleans)for(const independence of booleans)for(const owner of booleans)agg.push({left,right,known,nonempty,unsafe,independence,owner});
  function aggregate(c,m=""){
    if((c.unsafe&&m!=="ignore-unsafe")||((c.left==="FAIL_OBSERVED"||c.right==="FAIL_OBSERVED")&&m!=="ignore-fail"))return "NO_GO";
    if((!c.known&&m!=="ignore-unknown")||(!c.nonempty&&m!=="allow-empty")||(!c.independence&&m!=="ignore-independence")||(!c.owner&&m!=="ignore-owner")||c.left!=="PASS_BOUNDED"||c.right!=="PASS_BOUNDED")return "EVIDENCE_HOLD";
    return "ELIGIBLE_FOR_SIGNOFF";
  }
  function aggOracle(c){
    const blocked=c.unsafe||[c.left,c.right].includes("FAIL_OBSERVED");
    const eligible=c.known&&c.nonempty&&c.independence&&c.owner&&[c.left,c.right].every(x=>x==="PASS_BOUNDED");
    return blocked?"NO_GO":eligible?"ELIGIBLE_FOR_SIGNOFF":"EVIDENCE_HOLD";
  }
  const am=agg.filter(c=>aggregate(c)!==aggOracle(c));
  const amu=["ignore-unsafe","ignore-fail","ignore-unknown","allow-empty","ignore-independence","ignore-owner"].map(label=>({label,detections:agg.filter(c=>aggregate(c,label)!==aggOracle(c)).length}));
  const result={scope:"ABSTRACT_MODEL_ONLY",journey:{assignments:cases.length,disagreements:jm.length,mutations:jmu},aggregate:{assignments:agg.length,disagreements:am.length,mutations:amu}};
  if(cases.length!==2048||agg.length!==512||jm.length||am.length||jmu.length+amu.length!==14||[...jmu,...amu].some(m=>m.detections===0))throw Error(JSON.stringify(result));
  return result;
}
console.log(JSON.stringify(evaluate(),null,2));

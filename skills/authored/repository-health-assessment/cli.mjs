import {readFileSync,writeFileSync} from "node:fs";
import {rubric,render} from "./core.mjs";
const [input,report,manifest,previous]=process.argv.slice(2); if(!input||!report||!manifest||new Set([input,report,manifest,previous].filter(Boolean)).size!==[input,report,manifest,previous].filter(Boolean).length)throw Error("Provide distinct input, report, manifest and optional previous paths");
const read=p=>JSON.parse(readFileSync(p,"utf8")); const out=render(read(input),rubric,previous?read(previous):null);writeFileSync(report,out.report,{flag:"wx"});writeFileSync(manifest,JSON.stringify(out.manifest,null,2)+"\n",{flag:"wx"});

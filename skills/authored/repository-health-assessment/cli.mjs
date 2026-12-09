import {readFileSync,mkdirSync,writeFileSync,lstatSync} from "node:fs";
import {join} from "node:path";
import {createHash} from "node:crypto";
import {rubric,render} from "./core.mjs";
import {htmlReport} from "./report.mjs";
import {publishBundle,verifyBundle} from "./bundle.mjs";
const io={mkdir:p=>mkdirSync(p,{mode:0o700}),write:(p,n,data)=>writeFileSync(join(p,n),data,{flag:"wx",mode:0o600}),read:(p,n)=>{const path=join(p,n);if(!lstatSync(path).isFile())throw Error("Expected regular file");return readFileSync(path)},digest:data=>createHash("sha256").update(data).digest("hex")};
const args=process.argv.slice(2);
if(args[0]==="--verify"){if(args.length!==2)throw Error("Usage: node cli.mjs --verify output-dir");verifyBundle(io,args[1]);console.log("Bundle digests verified");}
else{
 if(args.length<2||args.length>3)throw Error("Usage: node cli.mjs snapshot.json NEW-output-dir [history.json]");
 const [input,dir,history]=args,read=p=>JSON.parse(readFileSync(p,"utf8"));
 const out=render(read(input),rubric,history?read(history):null);
 publishBundle(io,dir,{"report.txt":out.report,"report.html":htmlReport(out.manifest,rubric),"manifest.json":JSON.stringify(out.manifest,null,2)+"\n"});
}

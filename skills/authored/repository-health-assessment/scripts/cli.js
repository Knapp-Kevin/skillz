import {rubric,render} from "./core.js";
import {htmlReport} from "./report.js";
import {publishBundle,verifyBundle} from "./bundle.js";
import {readLedger,bundleIO} from "./io.js";
const args=process.argv.slice(2);
if(args[0]==="--verify"){
 if(args.length!==2)throw Error("Usage: node scripts/cli.js --verify output-dir");
 verifyBundle(bundleIO,args[1]);console.log("Bundle digests verified");
}else{
 if(args.length<2||args.length>3)throw Error("Usage: node scripts/cli.js snapshot.json NEW-output-dir [history.json]");
 const [input,dir,history]=args;
 const out=render(readLedger(input),rubric,history?readLedger(history):null);
 publishBundle(bundleIO,dir,{"report.txt":out.report,"report.html":htmlReport(out.manifest,rubric),"manifest.json":JSON.stringify(out.manifest,null,2)+"\n"});
}

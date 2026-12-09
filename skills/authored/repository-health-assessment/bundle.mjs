export function publishBundle(io,dir,outputs){
 if(!dir||typeof dir!=="string")throw Error("New authorized output directory required");
 const names=["report.txt","report.html","manifest.json"];
 if(names.some(n=>typeof outputs[n]!=="string"))throw Error("Missing output");
 // Exclusive directory creation prevents overwriting pre-existing destinations.
 io.mkdir(dir);
 try{
  for(const n of names)io.write(dir,n,outputs[n]);
  io.write(dir,"COMPLETE","All three report members written successfully.\n");
 }catch(error){
  // Never delete a possibly shared path. Missing COMPLETE means unusable bundle.
  throw Error("Incomplete output directory; do not consume without COMPLETE: "+String(error?.code??"WRITE_FAILED"));
 }
 return names;
}

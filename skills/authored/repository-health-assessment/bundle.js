const names=["report.txt","report.html","manifest.json"];
function marker(io,values){
 return JSON.stringify({schema:1,files:Object.fromEntries(names.map(n=>[n,io.digest(values[n])]))})+"\n";
}
export function verifyBundle(io,dir){
 const expectedNames=[...names,"COMPLETE"].sort();
 const actual=io.list(dir).slice().sort();
 if(actual.length!==expectedNames.length||actual.some((n,i)=>n!==expectedNames[i]))throw Error("Unexpected or missing bundle member");
 const values=Object.fromEntries(names.map(n=>[n,io.read(dir,n)]));
 if(io.digest(io.read(dir,"COMPLETE"))!==io.digest(marker(io,values)))throw Error("Bundle marker or member digest mismatch");
 return names.slice();
}
export function publishBundle(io,dir,outputs){
 if(!dir||typeof dir!=="string")throw Error("New authorized output directory required");
 if(names.some(n=>typeof outputs[n]!=="string"))throw Error("Missing output");
 const expected=marker(io,outputs);
 io.mkdir(dir);
 try{
  for(const n of names)io.write(dir,n,outputs[n]);
  for(const n of names)if(io.digest(io.read(dir,n))!==io.digest(outputs[n]))throw Error("Output readback mismatch");
  io.write(dir,"COMPLETE",expected);
  verifyBundle(io,dir);
 }catch(error){
  throw Error("Incomplete or unverifiable output directory; do not consume: "+String(error?.code??"WRITE_FAILED"));
 }
 return names.slice();
}

import {lstatSync,openSync,closeSync,fstatSync,readSync,constants,mkdirSync,writeFileSync,readdirSync} from "node:fs";
import {resolve,dirname,join} from "node:path";
import {createHash} from "node:crypto";

export function checkedPath(path){
 const p=resolve(path);
 for(let cur=p;;cur=dirname(cur)){
  if(lstatSync(cur).isSymbolicLink())throw Error("Symlinked path or ancestor");
  if(dirname(cur)===cur)break;
 }
 return p;
}
export function readBounded(path,maxBytes){
 if(!Number.isSafeInteger(maxBytes)||maxBytes<1)throw Error("Invalid read limit");
 const p=checkedPath(path);
 if(!lstatSync(p).isFile())throw Error("Expected regular file");
 const fd=openSync(p,constants.O_RDONLY|(constants.O_NOFOLLOW??0));
 try{
  const st=fstatSync(fd);
  if(!st.isFile()||st.size>maxBytes)throw Error("Input is not a bounded regular file");
  const chunks=[];let total=0;
  while(true){
   const chunk=Buffer.alloc(Math.min(65536,maxBytes-total+1));
   const n=readSync(fd,chunk,0,chunk.length,null);
   if(!n)break;
   total+=n;if(total>maxBytes)throw Error("Input exceeds byte limit");
   chunks.push(chunk.subarray(0,n));
  }
  return Buffer.concat(chunks,total);
 }finally{closeSync(fd)}
}
export function readLedger(path){
 return JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(readBounded(path,16*1024*1024)));
}
export const bundleIO={
 mkdir:path=>{const p=resolve(path);checkedPath(dirname(p));mkdirSync(p,{mode:0o700})},
 write:(p,n,data)=>writeFileSync(join(checkedPath(p),n),data,{flag:"wx",mode:0o600}),
 list:p=>readdirSync(checkedPath(p)),
 read:(p,n)=>readBounded(join(checkedPath(p),n),n==="COMPLETE"?4096:128*1024*1024),
 digest:data=>createHash("sha256").update(data).digest("hex")
};

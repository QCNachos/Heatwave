import {readFile,writeFile,rename} from 'node:fs/promises';
import {annualReport,maxSize} from '../lib/profile.ts';
const source='https://manofmany.com/culture/dating/pornhub-year-in-review';
async function download(){
  const r=await fetch(source,{redirect:'error',signal:AbortSignal.timeout(20000)});
  if(!r.ok||!r.headers.get('content-type')?.includes('text/html'))throw Error('Report unavailable');
  let size=0;
  const chunks=[];
  for await(const b of r.body){
    if((size+=b.length)>maxSize)throw Error('Oversized response');
    chunks.push(b);
  }
  return Buffer.concat(chunks).toString('utf8');
}
const rows=annualReport(process.argv[2]?await readFile(process.argv[2],'utf8'):await download());
const path=new URL('../lib/annual.json',import.meta.url);
const tmp=new URL('../lib/annual.tmp',import.meta.url);
await writeFile(tmp,JSON.stringify({source,date:'2026-12-16',rows},null,2)+'\n');
await rename(tmp,path);

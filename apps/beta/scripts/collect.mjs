// Private operator command. Only ingest pages you have permission to process.
// The web app never invokes this command or accepts URLs.
import {open} from "node:fs/promises";
import {parsePage,maxSize} from "../lib/profile.ts";

export function target(platform,handle,video){
  if(!/^[a-z0-9_][a-z0-9_.]{0,63}$/.test(handle)||handle.includes("..")) throw Error("Invalid handle");
  if(video!=null&&(!/^\d{15,22}$/.test(video)||platform!=="TikTok"))throw Error("Invalid video");
  switch(platform){
    case "Facebook":return "https://www.facebook.com/"+handle+"/";
    case "Instagram":return "https://www.instagram.com/"+handle+"/embed/";
    case "TikTok":return video?"https://www.tiktok.com/@"+handle+"/video/"+video:"https://www.tiktok.com/embed/@"+handle;
    default:throw Error("Unsupported platform");
  }
}
export async function collect(args,get=fetch){
  const [mode,platform,handle,account,video]=args;
  let html;
  if(mode==="--file"&&args.length===2){
    const f=await open(platform,"r");
    try{
      const stat=await f.stat();
      if(!stat.isFile()||stat.size>maxSize)throw Error("Invalid file");
      html=await f.readFile("utf8");
    }finally{await f.close()}
  }else if(mode==="--authorized-fetch"&&args.length>=4&&args.length<=5&&/^[1-9]\d{3,23}$/.test(account)){
    const r=await get(target(platform,handle,video),{headers:{"User-Agent":"Heatwave/1.0 (https://github.com/QCNachos/Heatwave)"},
      redirect:"error",credentials:"omit",signal:AbortSignal.timeout(20000)});
    if(r.status!==200||!r.headers.get("content-type")?.includes("text/html"))throw Error("Source unavailable");
    const sent=Date.parse(r.headers.get("Date"));
    if(!Number.isFinite(sent)||Math.abs(Date.now()-sent)>3600000||!(Number(r.headers.get("Age"))<=3600))throw Error("Stale response");
    let size=0;
    const chunks=[];
    for await(const b of r.body){
      if((size+=b.length)>maxSize)throw Error("Oversized response");
      chunks.push(b);
    }
    html=Buffer.concat(chunks).toString("utf8");
  }else throw Error("Expected --file PATH or --authorized-fetch PLATFORM HANDLE ACCOUNT_ID [VIDEO_ID]");
  const sample=parsePage(html);
  if(mode==="--authorized-fetch"&&(platform!==sample.platform||handle!==sample.handle||account!==sample.account||
    (video&&(sample.clips.length!==1||sample.clips[0].id!==video))))throw Error("Identity mismatch");
  return {method:mode.slice(2),processedAt:new Date().toISOString(),sample};
}
if(import.meta.main){
  try{console.log(JSON.stringify(await collect(process.argv.slice(2))))}
  catch{console.error("No observation. Check input, permissions, source availability and account identity.");process.exitCode=1}
}

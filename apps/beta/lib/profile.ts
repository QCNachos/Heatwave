// Untrusted HTML is treated as text only. No DOM, scripts, media or page URLs.
export const maxSize=5_000_000;
export type Sample={platform:"TikTok"|"Instagram"|"Facebook";account:string;handle:string;
  metrics:Record<string,number>; clips:{id:string;plays:number}[]};
function check(ok:unknown):asserts ok {if(!ok)throw Error("Unsupported, incomplete or conflicting profile data.")}
function count(n:unknown){
  check(typeof n==="number"&&Number.isSafeInteger(n)&&n>=0&&n<1e15);
  return n;
}
function handle(h:string){check(typeof h==="string"&&/^[\w.]{1,65}$/.test(h));return h.toLowerCase()}
function id(n:string){check(typeof n==="string"&&/^[1-9]\d{3,23}$/.test(n));return n}
function script(s:string,key:string){
  const start='<script id="'+key+'" type="application/json">';
  const at=s.indexOf(start),end=s.indexOf("</script>",at);
  check(at>=0&&end>at&&at===s.lastIndexOf(start));
  return JSON.parse(s.slice(at+start.length,end));
}
export function parsePage(s:string):Sample{
  check(s.length>0&&s.length<=maxSize&&!s.includes("\0"));
  if(s.includes("__FRONTITY_CONNECT_STATE__")){
    const data=script(s,"__FRONTITY_CONNECT_STATE__").source.data;
    const keys=Object.keys(data).filter(k=>k.startsWith("/embed/@"));
    check(keys.length===1);
    const {userInfo:u,videoList:list}=data[keys[0]];
    const h=handle(u.uniqueId);
    check(keys[0].toLowerCase()==="/embed/@"+h&&u.privateAccount===false&&Array.isArray(list)&&list.length>0&&list.length<=30);
    const clips=list.map(v=>{
      check(handle(v.authorUniqueId)===h&&v.privateItem===false);
      return {id:id(v.id),plays:count(v.playCount)};
    });
    check(new Set(clips.map(v=>v.id)).size===clips.length);
    return {platform:"TikTok",handle:h,account:id(u.id),metrics:{Followers:count(u.followerCount),Likes:count(u.heartCount)},clips};
  }
  if(s.includes("__UNIVERSAL_DATA_FOR_REHYDRATION__")){
    const scope=script(s,"__UNIVERSAL_DATA_FOR_REHYDRATION__").__DEFAULT_SCOPE__;
    const v=scope["webapp.video-detail"]?.itemInfo?.itemStruct;
    const info=scope["webapp.user-detail"]?.userInfo;
    const u=v?.author??info?.user, stats=v?.authorStats??info?.stats;
    check(u?.privateAccount===false&&!v?.privateItem);
    return {platform:"TikTok",handle:handle(u.uniqueId),account:id(u.id),
      metrics:{Followers:count(stats.followerCount),Likes:count(stats.heartCount),Videos:count(stats.videoCount)},
      clips:v?[{id:id(v.id),plays:count(v.stats.playCount)}]:[]};
  }
  if(s.includes('"isProfileEmbed":true')){
    const key='"contextJSON":"',at=s.indexOf(key);
    check(at>=0&&at===s.lastIndexOf(key));
    let i=at+key.length;
    for(;i<s.length&&s[i]!=='"';i++)if(s[i]==="\\")i++;
    check(i<s.length);
    const u=JSON.parse(JSON.parse(s.slice(at+key.length-1,i+1))).context;
    const h=handle(u.username);
    check(u.profile_link.startsWith("https://www.instagram.com/"+h+"/")&&Number.isSafeInteger(u.owner_id));
    return {platform:"Instagram",account:id(String(u.owner_id)),handle:h,
      metrics:{Followers:count(u.followers_count),Posts:count(u.posts_count)},clips:[]};
  }
  const head=s.split("</head>",1)[0];
  const field=(key:string)=>{
    const m=head.split('<meta property="'+key+'" content="');
    check(m.length===2);
    return m[1].split('"',1)[0];
  };
  const page=field("og:url").match(/^https:\/\/www\.facebook\.com\/([\w.]+)\/?$/);
  const account=field("al:android:url").match(/^fb:\/\/profile\/(\d+)$/);
  const m=field("og:description").match(/\. (\d{1,3}(?:,\d{3})*) followers (?:&#xb7;|·|&middot;) (\d{1,3}(?:,\d{3})*) talking about this\./i);
  check(page&&account&&m);
  return {platform:"Facebook",account:id(account[1]),handle:handle(page[1]),clips:[],
    metrics:{Followers:count(Number(m[1].replaceAll(",",""))),"Talking about this":count(Number(m[2].replaceAll(",","")))}};
}
export function compare(a:Sample,b:Sample){
  check(a.platform===b.platform&&a.account===b.account&&a.handle===b.handle);
  const previous=new Map(a.clips.map(c=>[c.id,c.plays]));
  return b.clips.filter(c=>previous.has(c.id)).map(c=>({id:c.id,change:c.plays-previous.get(c.id)!}));
}

// The edition is pinned. Do not silently re-label a different annual report.
export function annualReport(html:string){
  check(html.length<=maxSize&&html.includes('"datePublished":"2026-12-16T'));
  const marker="according to Pornhub’s mainstream performer rankings:";
  const parts=html.split(marker+"</p> <ol class=\"wp-block-list\">");
  check(parts.length===2&&parts[1].includes("</ol>"));
  const list=parts[1].split("</ol>",1)[0].trim().split("</li>").slice(0,6);
  const rows=list.map((line,i)=>{
    const m=line.trim().match(/^<li><strong>([A-Za-z ]{3,48})<\/strong> \((\d{1,3}(?:,\d{3})+) views\)$/);
    check(m);
    return {rank:i+1,name:m[1],views:count(Number(m[2].replaceAll(",","")))};
  });
  check(rows.length===6&&new Set(rows.map(r=>r.name)).size===6);
  return rows;
}

export function clipMoves(a:Sample,b:Sample,hours:string){
  const duration=/^\d{1,4}(\.\d{1,3})?$/.test(hours)?Number(hours):0;
  const perHour=duration>=0.25&&duration<=8760;
  const rows=compare(a,b).sort((x,y)=>y.change-x.change).map(v=>({
    ...v,rate:perHour&&v.change>=0?Math.round(v.change/duration):null
  }));
  return {rows,perHour,added:b.clips.length-rows.length,missing:a.clips.length-rows.length};
}

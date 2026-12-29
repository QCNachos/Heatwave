import {test} from 'node:test';
import assert from 'node:assert/strict';
import {annualReport,parsePage,compare,maxSize} from '../lib/profile.ts';
const wrap=(obj,key='__FRONTITY_CONNECT_STATE__')=>'<script id="'+key+'" type="application/json">'+JSON.stringify(obj)+'</script>';
const video=(id,plays)=>({authorUniqueId:'abc',privateItem:false,id,playCount:plays});
const embed=(...videoList)=>wrap({source:{data:{'/embed/@abc':{userInfo:{uniqueId:'abc',id:'123456',privateAccount:false,followerCount:200,heartCount:100},videoList}}}});
test('only overlapping clips compare, including zeros',()=>{
 const a=parsePage(embed(video('12345',0),video('23145',90)));
 const b=parsePage(embed(video('34567',800),video('12345',12)));
 assert.deepEqual(compare(a,b),[{id:'12345',change:12}]);
 assert.throws(()=>compare(a,{...b,account:'11111'}));
 assert.throws(()=>compare(a,{...b,platform:'Instagram'}));
});
test('bad authors, duplicates, missing and unsafe counters fail',()=>{
 const v=video('12345',10);
 for(const fields of [{authorUniqueId:'x'},{privateItem:true},{playCount:null},{playCount:-2},{playCount:'2K'},{playCount:1e20}]){
   assert.throws(()=>parsePage(embed({...v,...fields})));
 }
 assert.throws(()=>parsePage(embed(v,v)));
 assert.throws(()=>parsePage('A'.repeat(maxSize+1)));
 assert.throws(()=>parsePage('<title>Sign in</title>'));
});
test('Instagram embedded profile is bound to its permalink',()=>{
 const context={username:'abc',owner_id:12345,profile_link:'https://www.instagram.com/abc/',posts_count:3,followers_count:22};
 const markup=JSON.stringify({isProfileEmbed:true,contextJSON:JSON.stringify({context})});
 assert.equal(parsePage(markup).metrics.Followers,22);
 assert.throws(()=>parsePage(markup.replace('/abc/','/other/')));
});
test('Facebook people talking remain separate from followers',()=>{
 const s='<meta property="og:url" content="https://www.facebook.com/abc"><meta property="al:android:url" content="fb://profile/12345"><meta property="og:description" content="Name. 2,123 followers &#xb7; 1 talking about this.">';
 assert.deepEqual(parsePage(s).metrics,{Followers:2123,'Talking about this':1});
 assert.throws(()=>parsePage(s.replace('followers','views')));
 assert.throws(()=>parsePage(s+s));
});
test('annual editions cannot be silently replaced',()=>{
 assert.throws(()=>annualReport("2027"));
 assert.throws(()=>annualReport('"datePublished":"2026-12-16T'));
});
import {collect,target} from '../scripts/collect.mjs';
test('fixed destinations and pinned account checks',async()=>{
 const arg=['--authorized-fetch','TikTok','abc','123456'];
 const send=async(url,opts)=>{
   assert.equal(url,'https://www.tiktok.com/embed/@abc');
   assert.equal(opts.redirect,'error');assert.equal(opts.credentials,'omit');
   return new Response(embed(video('12345',1)),{headers:{Date:new Date().toUTCString(),'Content-Type':'text/html'}});
 };
 assert.equal((await collect(arg,send)).sample.clips[0].plays,1);
 await assert.rejects(collect([...arg.slice(0,3),'33333'],send));
 await assert.rejects(collect(arg,async()=>new Response('',{status:429})));
 assert.throws(()=>target('Instagram','../../path'));
 assert.throws(()=>target('TikTok','abc','4?x=1'));
 assert.throws(()=>target('Other','abc'));
});

import {clipMoves} from "../lib/profile.ts";
test('clip growth excludes unmatched counters and avoids negative play rates',()=>{
 const a=parsePage(embed(video('12345',20),video('23145',10),video('44556',99)));
 const b=parsePage(embed(video('34567',800),video('12345',12),video('23145',70)));
 const {rows,added,missing}=clipMoves(a,b,"1.5");
 assert.deepEqual(rows,[{id:'23145',change:60,rate:40},{id:'12345',change:-8,rate:null}]);
 assert.equal(added,1);assert.equal(missing,1);
 for(const t of ["","0","0.01","-1","1e2","9999"])assert.equal(clipMoves(a,b,t).rows[0].rate,null);
});

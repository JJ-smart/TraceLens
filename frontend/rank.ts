import type {Snapshot} from './callDiff'
type Input={id:string,source?:Snapshot,pass:boolean}
type Hit={file:string,fn:string,line:number,text:string,failed:string[],passed:string[],score:number}
export function rank(items:Input[]){
 const rows=new Map<string,Hit>(), sources=new Map<string,string>()
 let failures=0, conflict=false
 for(const item of items){
  if(!item.source)return {message:'部分用例没有候选源码，无法比较全组覆盖。',rows:[]}
  if(!item.pass)failures++
  const seen=new Set<string>()
  function visit(s:Snapshot){
   const id=JSON.stringify([s.file,s.function,s.start])
   const code=JSON.stringify(s.lines)
   if(sources.has(id)&&sources.get(id)!==code)conflict=true
   sources.set(id,code)
   for(const line of s.executed){
    const k=id+':'+line
    if(seen.has(k))continue
    seen.add(k)
    const hit:Hit=rows.get(k)??{file:s.file,fn:s.function,line,text:s.lines[line-s.start].trim(),failed:[],passed:[],score:0}
    hit[item.pass?'passed':'failed'].push(item.id)
    rows.set(k,hit)
   }
   s.children?.forEach(visit)
  }
  visit(item.source)
 }
 const reason=conflict?'同一函数位置出现不同源码，请按版本拆分。':!failures?'全部通过，没有失败样本。':failures===items.length?'全部失败，缺少通过组对照。':''
 if(reason)return {message:reason,rows:[]}
 const ranked=[...rows.values()].filter(r=>r.failed.length>0)
 for(const r of ranked)r.score=r.failed.length/Math.sqrt(failures*(r.failed.length+r.passed.length))
 ranked.sort((a,b)=>b.score-a.score||a.file.localeCompare(b.file)||a.line-b.line)
 return {message:ranked.length?'':'没有失败用例的执行行记录。',rows:ranked}
}

// 仅对已进入失败覆盖候选集的行加权；不覆盖原始 Ochiai 分。
export function adjust(rows:Hit[],edited:Set<string>,enabled:boolean,weight=0.35){
 return rows.map(r=>{
  const boosted=enabled&&edited.has(JSON.stringify([r.file,r.fn,r.line]))
  return {...r,base:r.score,score:r.score*(boosted?1+weight:1)}
 }).sort((a,b)=>b.score-a.score||a.file.localeCompare(b.file)||a.line-b.line)
}

export function regressionWeight(regressions:number,failures:number){
 if(regressions<0||failures<regressions)throw Error('无效的用例统计')
 return failures===0?0:0.35*regressions/failures
}

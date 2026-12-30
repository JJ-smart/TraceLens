import React,{useState} from 'react'
type Signal={file:string,line:number,code:string,coverage:number[],semantic:number,graph:number,
 scores:{Adaptive:number,Fusion:number},tokens:string[],calls:string[],changed:boolean}
type Analysis={rows:Signal[],info:{edges:[string,string,number][],query:string[],fail:number,fresh:number},
 missing_sites:number,unmatched:number}

export function LocalFusion({pairs,choose}:{pairs:unknown[],choose:(v:string)=>void}){
 const [data,show]=useState<Analysis>(),[err,error]=useState(''),[busy,wait]=useState(false),[all,more]=useState(false)
 async function inspect(){
   wait(true);error('')
   try{
     const r=await fetch('/api/semantic',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({cases:pairs})})
     const v=await r.json()
     if(!r.ok)throw Error(typeof v.detail==='string'?v.detail:'配对格式不符合要求，请用新版 SDK 导出。')
     show(v)
   }catch(e){error(e instanceof Error?e.message:'分析失败')}finally{wait(false)}
 }
 return <div className="local-fusion">
 <p>同一套 3.0 算法在本机计算。输入词来自用例编号、工具名、错误字段和可选上下文；使用函数快照近似变更，没有异常栈。与真实仓库评测输入不同。</p>
 {!data&&<button className="primary" onClick={inspect} disabled={busy}>{busy?'计算中…':'分析本批用例'}</button>}
 {err&&<p role="alert">{err}</p>}
 {data&&<>
 <div className="note">失败 {data.info.fail} 条 · 新增 {data.info.fresh} 条 · 调用边 {data.info.edges.length} 条<br/>输入词：{data.info.query.join(' · ')||'无'}</div>
 {data.missing_sites>0&&<p>有 {data.missing_sites} 次子调用缺少行号，未据此构造调用边。</p>}
 {data.unmatched>0&&<p>{data.unmatched} 个函数没有唯一的基准快照，不对它们加变更分。</p>}
 {(all?data.rows:data.rows.slice(0,4)).map((r,i)=><details key={r.file+':'+r.line} open={i===0}>
 <summary><b>{r.scores.Fusion.toFixed(3)}</b>　{r.file} · L{r.line}<code>{r.code.trim()}</code></summary>
 <p>2.0 分数 {r.scores.Adaptive.toFixed(3)} × (1 + 0.30 × {r.semantic.toFixed(3)} + 0.25 × {r.graph.toFixed(3)})</p>
 <p>匹配词：{r.tokens.join('、')||'无直接匹配'}　{r.changed?'本行有改动':'本行无可确认改动'}</p>
 <p>失败覆盖 {r.coverage[0]} · 通过覆盖 {r.coverage[1]}</p>
 <div className="filters">{(pairs as {id:string,candidate:{source?:Snapshot}}[]).filter(p=>p.candidate.source&&hit(p.candidate.source,r)).map(p=><button key={p.id} onClick={()=>choose(p.id)}>{p.id}</button>)}</div>
 </details>)}
 {data.rows.length>4&&<button onClick={()=>more(!all)}>{all?'收起':'显示全部 '+data.rows.length+' 行'}</button>}
 <details><summary>查看失败调用边</summary>{data.info.edges.map(([a,b,n],i)=><p key={i}>{a} → {b}　×{n}</p>)}{!data.info.edges.length&&<p>未记录跨函数调用。</p>}</details>
 <a href="#semantic">查看独立验证 ↗</a>
 </>}
 </div>
}
type Snapshot={file:string,executed:number[],children?:Snapshot[]}
function hit(s:Snapshot,r:Signal):boolean{return (s.file===r.file&&s.executed.includes(r.line))||!!s.children?.some(v=>hit(v,r))}

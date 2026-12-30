import {LocalFusion} from './localFusion'
import {flatten,align} from './align'
import React,{useMemo,useState} from 'react'
import {rank,adjust,regressionWeight} from './rank'
import type {Snapshot} from './callDiff'
type Props={pairs:{id:string,baseline:{source?:Snapshot},candidate:{source?:Snapshot}}[],results:{id:string,old_ok:boolean,new_ok:boolean}[],choose:(id:string)=>void}
export function Ranking({pairs,results,choose}:Props){
 const [all,expand]=useState(false)
 const [mode,switchMode]=useState('base')
 const hybrid=mode!=='base'
 const failed=results.filter(r=>!r.new_ok)
 const fresh=failed.filter(r=>r.old_ok).length
 const weight=mode==='adaptive'?regressionWeight(fresh,failed.length):0.35
 const {rows:baseRows,message}=useMemo(()=>rank(pairs.map((p,i)=>({id:p.id,source:p.candidate.source,pass:results[i].new_ok}))),[pairs,results])
 const edited=useMemo(()=>{
  const seen=new Set<string>(),changes=new Set<string>()
  for(const p of pairs){
   if(!p.baseline.source||!p.candidate.source)continue
   for(const {a,b} of flatten(p.baseline.source,p.candidate.source)){
    if(!b)continue
    const key=JSON.stringify([a?.lines,b.file,b.function,b.start,b.lines])
    if(seen.has(key))continue
    seen.add(key)
    for(const row of align(a?.lines||[],b.lines)){
     if(row.changed&&row.b!==undefined)changes.add(JSON.stringify([b.file,b.function,b.start+row.b]))
    }
   }
  }
  return changes
 },[pairs])
 const rows=useMemo(()=>adjust(baseRows,edited,hybrid,weight),[baseRows,edited,hybrid,weight])
 const f=results.filter(r=>!r.new_ok).length
 if(!pairs.some(p=>p.candidate.source))return null
 return <section className="ranking"><div className="line"><h2>可疑行排序 · 候选版</h2><small>全部用例　失败 {f}　通过 {pairs.length-f}</small></div>
 {message?<p>{message}</p>:<>
 <div className="filters"><button aria-pressed={!hybrid} onClick={()=>switchMode('base')}>Ochiai</button><button aria-pressed={mode==='fixed'} onClick={()=>switchMode('fixed')}>混合 ×1.35</button><button aria-pressed={mode==='adaptive'} onClick={()=>switchMode('adaptive')}>自适应</button><button aria-pressed={mode==='fusion'} onClick={()=>switchMode('fusion')}>3.0 融合</button><a href="#adaptive">对照实验 ↗</a></div>
 <div hidden={mode!=='fusion'}><LocalFusion pairs={pairs} choose={choose}/></div>
 <div hidden={mode==='fusion'}>
 {mode==='adaptive'&&f>0&&<div className="note">新增失败 {fresh} / {f}　·　加权 {Number((weight*100).toFixed(2))}%</div>}
 <p>{hybrid?'此处用上传的源码行对齐近似 Git Diff，权重只作用于候选差异行。':'排序依据是失败与通过两组的行覆盖。'}高分表示关联较强，不能直接判定根因。{f<3?'失败样本很少，请优先检查边界条件。':''}</p>
 {(all?rows:rows.slice(0,3)).map((r,i)=><details key={i}>
 <summary><b>{r.score.toFixed(3)}</b>　{r.fn} · 第 {r.line} 行　<code>{r.text}</code> {edited.has(JSON.stringify([r.file,r.fn,r.line]))&&<strong> · 候选差异行</strong>}</summary>
 <p>{hybrid&&<>原分 {r.base.toFixed(3)} × {r.base===r.score?"1.00":Number((1+weight).toFixed(4))}　</>}{r.file}　失败组执行 {r.failed.length}/{f}，通过组执行 {r.passed.length}/{pairs.length-f}。</p>
 <div className="filters">{[...r.failed,...r.passed].map(id=><button key={id} onClick={()=>choose(id)}>{r.failed.includes(id)?'失败':'通过'} · {id}</button>)}</div>
 </details>)}
 <div className="line"><small>Ochiai 分数 = 执行本行的失败数 ÷ √（全部失败数 × 执行本行的用例数）</small>
 {rows.length>3&&<button onClick={()=>expand(!all)}>{all?'收起':'查看全部 '+rows.length+' 行'}</button>}</div></div></>}
 </section>
}

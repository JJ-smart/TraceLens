import React,{useState} from 'react'
import data from '../benchmark/adaptive.json'
import {regressionWeight} from './rank'
const groups=['all','mixed','new','mostly_new','unmasked','mostly_old','legacy'] as const
type Group=typeof groups[number]
const label={all:'全部对照',mixed:'混合组汇总',new:'全部新增',mostly_new:'新增占 75%',unmasked:'移除保护 · 50%',mostly_old:'新增占 25%',legacy:'全部历史'}
const methods=['Ochiai','Hybrid','Adaptive'] as const
const names=['覆盖率','固定 35%','自适应']
const position=(v:{lo:number,hi:number})=>v.lo===v.hi?v.lo:v.lo+'–'+v.hi
const percent=(v:number)=>Number((v*100).toFixed(2))+'%'
export function Adaptive(){
 const [segment,set]=useState<Group>('all'),[mode,choose]=useState<Group>('mostly_old'),[key,pick]=useState('W1')
 const options=groups.slice(2).filter(k=>segment==='all'||(segment==='mixed'?!['new','legacy'].includes(k):segment===k))
 const group=data.cases.filter(r=>r.group===mode)
 const c=group.find(r=>r.id===key)!
 const w=regressionWeight(c.regress,c.fail)
 const values=data.summary[segment]
 const scores:Record<string,number[]|undefined>=c.scores
 return <main className="bench hybrid">
 <div className="toolbar"><h1>自适应权重实验</h1><small>TL-Diff 2.0</small><a href="#hybrid">← 固定加权实验</a></div>
 <section className="benchBox">
 <div className="line"><h2>策略对比 · {options.length*16} 组</h2><select aria-label="统计范围" value={segment} onChange={e=>{
 const next=e.target.value as Group;set(next);choose(next==='all'||next==='mixed'?'mostly_old':next)
 }}>{groups.map(g=><option key={g} value={g}>{label[g]}</option>)}</select></div>
 <p>16 个单行故障，每个候选版本分别与 5 个基准比较。混合组包含 25%、50%、75% 三种新增失败比例。每组等权，并列按各名次等概率计算。</p>
 <div className="metrics"><div>算法</div><div>Top-1</div><div>Top-3</div><div>MRR</div></div>
 {methods.map((m,i)=><div key={m} className={'metrics metricLine '+(i===2?'featured':'')}><b>{names[i]}</b>{values[m].map((v,k)=><span key={k}><span className="track"><i style={{width:v*100+'%',background:i===2?'#148b74':'#7788c0'}}/></span>{k===2?v.toFixed(4):(v*100).toFixed(1)+'%'}</span>)}</div>)}
 <p>自适应相对固定加权的 MRR 变化：<b>{(values.Adaptive[2]-values.Hybrid[2]).toFixed(4)}</b>。这里使用人工构造的阈值故障，不能代表生产环境。</p>
 </section>
 <div className="benchGrid"><section className="benchBox"><div className="line"><h2>真实行名次</h2><small>固定 → 自适应</small></div>
 <div className="faults">{group.map(x=><button key={x.id} aria-pressed={key===x.id} onClick={()=>pick(x.id)}><span>{x.id}　{x.domain}</span><b>{position(x.ranks.Hybrid)} → {position(x.ranks.Adaptive)}</b></button>)}</div></section>
 <section className="benchBox"><div className="line"><h2>{key} · {c.domain}</h2>
 <select aria-label="示例基准" value={mode} disabled={options.length===1} onChange={e=>choose(e.target.value as Group)}>{options.map(k=><option value={k} key={k}>{label[k]}</option>)}</select></div>
 <div className="placements"><div>当前失败<b>{c.fail} / {c.total}</b></div><div>新增失败<b>{c.regress} / {c.fail}</b></div><div>新增比例<b>{percent(c.regress/c.fail)}</b></div><div>改动加权<b>+{percent(w)}</b></div></div>
 <div className="note">候选版失败 {c.fail} 条，其中 {c.regress} 条原来通过。改动行乘以 1 + 0.35 × {c.regress}/{c.fail} = <b>{Number((1+w).toFixed(4))}</b>。其他行保持原分。</div>
 <div className="codeSpectrum"><div><span>行</span><span>＋ 本次改动</span><span>原分</span><span>固定</span><span>自适应</span></div>
 {c.code.map((s,i)=><div key={i} className={i+1===c.fault?'targetLine':''}><span>{i+1}</span><code>{c.changed.includes(i+1)?'＋':'　'}{s}</code>{methods.map((m,j)=><span key={m}>{scores[i+1]?.[j].toFixed(3)??'–'}</span>)}</div>)}</div>
 <p>蓝色为真实故障行 L{c.fault}。{mode==='unmasked'?'旧版的保护条件掩盖了部分错误。删除保护后，故障行本身没有变化。':key==='W1'&&mode==='mostly_old'?'新增失败少，但错误阈值确实改过。降权后真实行从第 2 名退到第 4 名。':'新增比例是整组信号，无法直接判断某一行是否有错。'}</p>
 <details><summary>查看 Git Diff</summary><pre>{c.patch}</pre></details>
 </section></div></main>
}

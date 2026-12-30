import React,{useState} from 'react'
import experiment from '../benchmark/hybrid.json'
type Metric={lo:number,hi:number}
type Case={id:string,group:string,title:string,fault:number,mode:string,code:string[],patch:string,total:number,fail:number,changed:number[],scores:Record<string,number[]|undefined>,ranks:Record<string,Metric>}
const cases:Case[]=experiment.cases
const methods=['Ochiai','Diff','TieBreak','Hybrid']
const names=['覆盖率','仅看改动','同分优先改动','混合加权']
const modes=['new','legacy','all'] as const
const labels=['新增故障','历史故障','两组等权']
const fmt=(x:number,k:number)=>k===2?x.toFixed(3):(x*100).toFixed(1)+'%'
const pos=({lo,hi}:Metric)=>lo===0?'未命中':lo===hi?String(lo):lo+'–'+hi
export function Hybrid(){
 const [mode,change]=useState<typeof modes[number]>('new'),[id,pick]=useState('E2')
 const [context,toggle]=useState('new')
 const slice=mode==='all'?context:mode
 const group=cases.filter(x=>x.mode===slice)
 const c=group.find(x=>x.id===id)!
 const totals:Record<string,number[]>=experiment.summary[mode]
 const compare=c.scores[c.fault]!
 return <main className="bench hybrid">
 <div className="toolbar"><h1>改动与覆盖率</h1><small>TL-Diff 1.0　/　18 个单行故障 · 两种对照</small><a href="#adaptive">自适应实验 →</a></div>
 <section className="benchBox">
 <div className="line"><h2>定位表现</h2><div className="filters">{modes.map((m,i)=><button key={m} aria-pressed={m===mode} onClick={()=>{change(m);if(m!=='all')toggle(m)}}>{labels[i]}</button>)}</div></div>
 <p>{mode==='new'?'旧版本通过全部用例。新版本同时引入一个故障和三处等价改写。':mode==='legacy'?'旧版本已经包含故障，本次仅有三处等价改写。加权可能将无关改动提前。':'每个故障分别换两个基准版本，合并均值不代表实际项目里的新旧故障比例。'}</p>
 <div className="metrics"><div>算法</div><div>Top-1</div><div>Top-3</div><div>MRR</div></div>
 {methods.map((m,i)=><div key={m} className={'metrics metricLine '+(m==='Hybrid'?'featured':'')}><b>{names[i]}</b>{totals[m].map((v,k)=><span key={k}><span className="track"><i style={{width:v*100+'%',background:i===3?'#158d76':'#7788c0'}}/></span>{fmt(v,k)}</span>)}</div>)}
 <details><summary>为什么选择这四组？</summary>
 <p>先限定到有失败用例执行过的候选行。覆盖率使用 Ochiai。仅看改动按 Git Diff 将改动行列在前面。同分优先改动仅在 Ochiai 相等时优先改动行。混合加权把改动行的 Ochiai 乘以 1.35，其他行不变。分数是排序依据，不是概率。</p>
 <p>每组 18 个故障等权。并列时各名次等可能。Top-k 为进入前 k 名的期望比例，MRR 为真实行的期望倒数排名均值。两组复用相同候选代码与覆盖记录，仅替换基准。未使用故障标签计算可疑度。</p></details></section>
 <div className="benchGrid"><section className="benchBox"><div className="line"><h2>故障样例</h2><small>覆盖率 → 混合</small></div>
 <div className="faults">{group.map(x=><button key={x.id} aria-pressed={c.id===x.id} onClick={()=>pick(x.id)}><span>{x.id}　{x.title}</span><b>{pos(x.ranks.Ochiai)} → {pos(x.ranks.Hybrid)}</b></button>)}</div></section>
 <section className="benchBox"><div className="line"><h2>{c.id} · {c.group} / {c.title}</h2>
 {mode==='all'?<select aria-label="明细对照" value={context} onChange={e=>toggle(e.target.value)}><option value="new">新增故障</option><option value="legacy">历史故障</option></select>:<small>{labels[mode==='new'?0:1]} · 失败 {c.fail} / {c.total}</small>}</div>
 <div className="placements">{methods.map((m,i)=><div key={m}>{names[i]}<b>第 {pos(c.ranks[m])} 名</b></div>)}</div>
 <div className="note">真实故障行 L{c.fault}　{compare[0].toFixed(3)} × {c.changed.includes(c.fault)?'1.35':'1.00'} = <b>{compare[1].toFixed(3)}</b>　{c.changed.includes(c.fault)?'本次有修改':'原有代码未改动'}</div>
 <div className="codeSpectrum"><div><span>行</span><span>源码 · ＋ 表示改动</span><span>原分</span><span>混合</span><span>名次</span></div>
 {c.code.map((s,i)=>{
 const v=c.scores[i+1],scores=Object.values(c.scores).map(t=>t![1])
 const place=v?pos({lo:1+scores.filter(t=>t>v[1]).length,hi:scores.filter(t=>t>=v[1]).length}):'–'
 return <div key={i} className={i+1===c.fault?'targetLine':''}><span>{i+1}</span><code>{c.changed.includes(i+1)?'＋':'　'}{s}</code><span>{v?.[0].toFixed(3)??'–'}</span><span>{v?.[1].toFixed(3)??'–'}</span><span>{place}</span></div>
 })}</div>
 <p>蓝色是已知故障行。未被失败用例执行的行不参与排序。名次按未取整的分数计算。</p>
 <details><summary>查看本次 Git Diff</summary><pre>{c.patch}</pre></details>
 </section></div>
 <footer>本机合成实验 · 6 个新函数 · 798 次候选执行 · 原始数据与 CSV 见 benchmark 目录</footer>
 </main>
}

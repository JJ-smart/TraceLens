import React,{useState} from 'react'
import raw from '../benchmark/results.json'

type Rank={lo:number,hi:number,order:(string|number)[][]}
type Fault={id:string,group:string,title:string,total:number,fail:number,code:string[],fault:number,original:string,lines:Record<string,number[]|undefined>,ranks:Record<string,Rank>}
type Policy='mean'|'worst'|'best'
const cases:Fault[]=raw.cases
const methods=Object.keys(cases[0].ranks)
const domains=['全部场景',...new Set(cases.map(c=>c.group))]
const colors=['#5274ec','#198a78','#a066d4','#8994a7']
function measures({lo,hi}:Rank,policy:Policy){
 if(!lo)return [0,0,0]
 if(policy==='worst')lo=hi
 if(policy==='best')hi=lo
 let rr=0
 for(let r=lo;r<=hi;r++)rr+=1/r
 const n=hi-lo+1
 return [Math.max(0,Math.min(1,hi)-lo+1)/n,Math.max(0,Math.min(3,hi)-lo+1)/n,rr/n]
}
function label(r:Rank){return r.lo===0?'未命中':r.lo===r.hi?String(r.lo):r.lo+'–'+r.hi}
const fmt=(n:number,k:number)=>k===2?n.toFixed(3):(n*100).toFixed(1)+'%'
export function Benchmark(){
 const [domain,filter]=useState(domains[0]),[method,select]=useState('Ochiai'),[policy,setPolicy]=useState<Policy>('mean'),[key,pick]=useState('T1')
 const group=cases.filter(c=>c.group===domain||domain===domains[0])
 const c=group.find(x=>x.id===key)||group[0],rank=c.ranks[method]
 const totals=methods.map(m=>[0,1,2].map(k=>group.reduce((sum,f)=>sum+measures(f.ranks[m],policy)[k],0)/group.length))
 const total=group.reduce((sum,f)=>sum+f.total,0),fail=group.reduce((sum,f)=>sum+f.fail,0)
 function csv(){
  const rows=[['case','method','tie_policy','rank_from','rank_to','top1','top3','rr']]
  for(const entry of group)for(const name of methods){
    const r=entry.ranks[name]
    rows.push([entry.id,name,policy,String(r.lo),String(r.hi),...measures(r,policy).map(String)])
  }
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob(['\ufeff'+rows.map(r=>r.join(',')).join('\r\n')],{type:'text/csv'}))
  link.download='TraceLens-'+policy+'.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
 }
 return <main className="bench">
 <div className="toolbar"><h1>故障定位评测</h1><small>{raw.version}</small><a href="#hybrid">Git Diff 混合实验 →</a><button onClick={csv}>导出明细 CSV ↓</button></div>
 <section className="benchBox">
 <div className="line"><h2>算法对比</h2><div className="controls">
 <select aria-label="场景" value={domain} onChange={e=>{filter(e.target.value);pick('')}}>{domains.map(d=><option key={d}>{d}</option>)}</select>
 <select aria-label="并列处理" value={policy} onChange={e=>setPolicy(e.target.value as Policy)}>
 <option value="mean">并列 · 期望值</option><option value="worst">并列 · 最悲观</option><option value="best">并列 · 最乐观</option></select></div></div>
 <p aria-live="polite">{group.length} 个注入故障　/　{total} 次测试执行　/　{fail} 次输出与参考不符</p>
 <div className="metrics"><div>选取算法</div><div>Top-1</div><div>Top-3</div><div>MRR</div></div>
 {methods.map((m,i)=><button className="metrics" key={m} aria-pressed={method===m} onClick={()=>select(m)}>
 <b><i style={{background:colors[i]}}/>{m}</b>{totals[i].map((v,k)=><span key={k}><span className="track"><i style={{width:v*100+'%',background:colors[i]}}/></span>{fmt(v,k)}</span>)}</button>)}
 <details><summary>指标与并列排名怎么算？</summary><p>Top-1 和 Top-3 衡量真实改动行进入前 1 或前 3 的比例。MRR 是真实改动行排名倒数的平均值。每个故障等权，数值越大越好。FailCount 仅按执行该行的失败用例数排序。</p>
 <p>若真实行并列第 1–3 名，默认认为三个位置等可能。Top-1 贡献 1/3，Top-3 贡献 1，倒数排名贡献 (1 + 1/2 + 1/3) / 3。乐观取第 1 名，悲观取第 3 名。分数相同不会用行号裁决。</p></details>
 </section>
 <div className="benchGrid"><section className="benchBox"><div className="line"><h2>故障样例</h2><small>{method} · 真实行名次</small></div>
 <div className="faults">{group.map(f=><button key={f.id} aria-pressed={f.id===c.id} onClick={()=>pick(f.id)}><span>{f.id}　{f.title}</span><b>{label(f.ranks[method])}</b></button>)}</div></section>
 <section className="benchBox"><div className="line"><h2>{c.id} · {c.group} / {c.title}</h2><small>失败 {c.fail} / {c.total}</small></div>
 <div className="change"><code>− {c.original.trim()}</code><code>＋ {c.code[c.fault-1].trim()}</code></div>
 <div className="placements">{methods.map(m=><button key={m} aria-pressed={m===method} onClick={()=>select(m)}>{m}<b>第 {label(c.ranks[m])} 名</b></button>)}</div>
 <p>{method} · 已知故障位于第 {c.fault} 行，{rank.lo===rank.hi?'排名 '+rank.lo:'并列排名 '+label(rank)}。当前口径下，本例 Top-1 贡献 {fmt(measures(rank,policy)[0],0)}。</p>
 <div className="codeSpectrum"><div><span>行</span><span>候选源码</span><span>失败</span><span>通过</span><span>得分</span></div>
 {c.code.map((s,i)=>{
 const value=rank.order.find(([line])=>line===i+1)?.[1]
 const counts=c.lines[i+1]
 return <div className={c.fault===i+1?'targetLine':''} key={i}><span>{i+1}</span><code>{s}</code><span>{counts?.[0]??'–'}</span><span>{counts?.[1]??'–'}</span><span>{typeof value==='number'?Number(value.toFixed(3)):value??'–'}</span></div>
 })}</div>
 <p>高亮行是预先标注的故障位置。失败与通过两列统计执行该行的用例数。没有失败用例覆盖的行不参与排名。</p>
 </section></div>
 <footer>本地合成单故障实验 · 结果只代表这批样例，不能推断真实生产故障的定位准确率。</footer></main>
}


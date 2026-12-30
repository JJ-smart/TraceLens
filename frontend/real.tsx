import React,{useState} from 'react'
import dataset from '../benchmark/real/results.json'
import sensitivity from '../benchmark/real/windows.json'

const methods=['Ochiai','Diff','Hybrid','Adaptive'] as const
const names=['Ochiai','仅看改动','固定 35%','自适应']
type Method=typeof methods[number]
type Result={lo:number,hi:number,metrics:number[]}
type Loc={file:string,line:number,failed:number,passed:number,gold:boolean,changed:boolean,scores:Record<Method,number>}
type Row={locations?:Loc[],id:string,title:string,project:string,package:string,fix:string,bug:string,base:string,test:string,selector:string,
 total:number,fails:number,fixedFailures:number,failed_tests:string[],reason:string,reproduced:boolean,
 labels:(number|string)[][],fresh?:number,executed?:number,edits?:number,results?:Record<Method,Result>}
const rows:Row[]=dataset.rows
const included=rows.filter(r=>r.results)
const pct=(n:number)=>(n*100).toFixed(2)+'%'
const rank=(r:Result)=>!r.lo?'未覆盖':r.lo===r.hi?String(r.lo):r.lo+'–'+r.hi
function exportCSV(){
 const out=[['id','repo','status','tests','fail','new_fail','method','rank_min','rank_max','top1','top3','rr','url']]
 for(const r of rows)for(const m of (r.results?methods:['Ochiai'] as const)){
  const b=r.results?.[m]
  out.push([r.id,r.project,r.reason||'计分',String(r.total),String(r.fails),String(r.fresh??''),b?m:'',String(b?.lo??''),String(b?.hi??''),...(b?.metrics??['','','']).map(String),'https://github.com/'+r.project+'/commit/'+r.fix])
 }
 const link=document.createElement('a')
 link.href=URL.createObjectURL(new Blob(['\ufeff'+out.map(r=>r.join(',')).join('\r\n')],{type:'text/csv'}))
 link.download='TraceLens-GitHub.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),2000)
}

export function Real(){
 const [sort,order]=useState<Method>('Hybrid')
 const [project,select]=useState('全部项目'),[id,focus]=useState('H04'),[subset,set]=useState('全部')
 const current=rows.filter(r=>project==='全部项目'||r.project===project)
 const list=current.filter(r=>subset==='全部'||(subset==='未计分'?!r.results:r.results&&(subset==='已计分'||r.labels.length===1)))
 const group=list.filter(r=>r.results)
 const count=group.length
 const r=list.find(r=>r.id===id)||list[0]
 const url=r?'https://github.com/'+r.project:''
 return <main className="bench hybrid real">
 <div className="toolbar"><h1>GitHub 历史故障</h1><small>4 个项目 · {rows.length} 条修复 · {rows.filter(x=>x.reproduced).length} 条复现 · {included.length} 条计分</small><button onClick={exportCSV}>导出全部 CSV ↓</button></div>
 <section className="benchBox">
 <div className="line"><h2>定位结果</h2><div className="controls">
 <select aria-label="项目范围" value={project} onChange={e=>{select(e.target.value);focus('')}}>
 {['全部项目',...new Set(rows.map(x=>x.project))].map(x=><option key={x}>{x}</option>)}</select>
 <select aria-label="计分筛选" value={subset} onChange={e=>{set(e.target.value);focus('')}}>
 {['全部','已计分','单行标签','未计分'].map(x=><option key={x}>{x}</option>)}</select></div></div>
 {count>0?<><p aria-live="polite">当前 {count} 条计分 · 故障版测试 {group.reduce((n,c)=>n+c.total,0)} 条次 · {group.filter(c=>c.fresh).length} 个案例出现新增失败。基准为故障版沿第一父链回退 30 次提交。</p>
 <div className="metrics"><div>算法</div><div>Top-1</div><div>Top-3</div><div>MRR</div></div>
 {methods.map((m,i)=><div key={m} className="metrics metricLine"><b>{names[i]}</b>{[0,1,2].map(k=>{
 const v=group.reduce((n,x)=>n+x.results![m].metrics[k],0)/count
 return <span key={k}><span className="track"><i style={{width:v*100+'%',background:['#5274ec','#8994a7','#198a78','#a066d4'][i]}}/></span>{k===2?v.toFixed(4):pct(v)}</span>
 })}</div>)}</>:<p>当前筛选没有可计分案例。可从下方查看排除原因。</p>}
 <details><summary>如何避免提前看到正确答案？</summary><p>三个版本都运行修复提交的同一组测试。打分只使用故障版覆盖、历史与故障版的测试结果、历史到故障版的 Git 差异。修复提交在旧侧改过的可执行行只负责验收。多个标注行取首个命中，同分时按随机顺序取期望。每个修复提交等权，测试数不是独立故障数。</p></details>
 <details><summary>历史窗口会改变结论吗？ · 全局共同样本 {sensitivity.common.length} 例</summary>
 <p>只比较 10、30、60 个提交窗口都能运行的案例，以下为 MRR，不随上方筛选变化。</p>
 <table><thead><tr><th>回退</th><th>Ochiai</th><th>固定</th><th>自适应</th></tr></thead><tbody>
 {Object.entries(sensitivity.summary).map(([k,v])=><tr key={k}><td>{k}</td><td>{v.Ochiai[2].toFixed(4)}</td><td>{v.Hybrid[2].toFixed(4)}</td><td>{v.Adaptive[2].toFixed(4)}</td></tr>)}</tbody></table></details>
 </section>
 {r&&<div className="benchGrid"><section className="benchBox"><div className="line"><h2>修复记录</h2><small>{list.length} 条</small></div>
 <div className="faults">{list.map(x=><button key={x.id} aria-pressed={r.id===x.id} onClick={()=>focus(x.id)}><span>{x.id}　{x.title}</span><small>{x.results?'计分':'排除'}</small></button>)}</div></section>
 <section className="benchBox"><div className="line"><h2>{r.id} · {r.title}</h2><a href={url} target="_blank" rel="noreferrer">{r.project} ↗</a></div>
 <p>故障版失败 {r.fails} / {r.total}　→　修复版失败 {r.fixedFailures} / {r.total}　{r.reproduced?'已复现':'未复现'}</p>
 <div className="filters">{([['历史',r.base],['故障',r.bug],['修复',r.fix]]).map(([title,rev])=><a key={rev} href={url+'/commit/'+rev} target="_blank" rel="noreferrer">{title} {rev.slice(0,7)} ↗</a>)}</div>
 {r.results?<><div className="placements">{methods.map((m,i)=><div key={m}>{names[i]}<b>第 {rank(r.results![m])} 名</b><small>RR {r.results![m].metrics[2].toFixed(4)}</small></div>)}</div>
 <div className="note">失败组覆盖 {r.executed} 行，其中 {r.edits} 行在历史窗口中变过。新增失败 {r.fresh}/{r.fails}，自适应加权 {Number((35*r.fresh!/r.fails).toFixed(2))}%。</div></>:<div className="note">未计分 · {r.reason}</div>}
 <p>修复位置 · 故障版可执行行</p>
 <div className="filters">{r.labels.map(([file,n])=><a key={String(file)+n} target="_blank" rel="noreferrer" href={url+'/blob/'+r.bug+'/'+(r.package.startsWith('src/')?'src/':'')+file+'#L'+n}>{file}:{n} ↗</a>)}{!r.labels.length&&'没有可映射的旧行'}</div>
 {r.locations&&<details><summary>检查候选行得分与覆盖记录</summary>
 <label>排序依据　<select value={sort} onChange={e=>order(e.target.value as Method)}>{methods.map((m,i)=><option key={m} value={m}>{names[i]}</option>)}</select></label>
 <p>各算法前 5 行与被失败用例执行的标注行的并集。★ 为修复位置，＋ 为历史中有改动。点击行号查故障版源文件。</p>
 <table><thead><tr><th>行号</th><th>失败</th><th>通过</th><th>得分</th></tr></thead>
 <tbody>{[...r.locations].sort((a,b)=>b.scores[sort]-a.scores[sort]).map(loc=><tr key={loc.file+loc.line}>
 <td><a href={url+'/blob/'+r.bug+'/'+(r.package.startsWith('src/')?'src/':'')+loc.file+'#L'+loc.line} target="_blank" rel="noreferrer" title={loc.file}>{loc.gold?'★':''}{loc.changed?'＋':''}{loc.line}</a></td>
 <td>{loc.failed}</td><td>{loc.passed}</td><td>{loc.scores[sort].toFixed(4)}</td></tr>)}</tbody></table></details>}
 <p><a href={url+'/blob/'+r.fix+'/'+r.test} target="_blank" rel="noreferrer">上游测试文件 ↗</a>　<code>{r.selector}</code></p>
 <details><summary>故障版失败的测试 · {r.fails} 条</summary>{r.failed_tests.map(t=><pre key={t}>{t.replace('test_case.py',r.test)}</pre>)}</details>
 </section></div>}
 <footer>行标签来自实际补丁，不能证明每一行都是真正根因。这批样例偏向小型 Python 库，不代表线上 Agent 系统。</footer></main>
}

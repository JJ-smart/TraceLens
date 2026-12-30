import React,{useEffect,useRef,useState} from 'react'
import {compareRuns,outcome,type RecordInfo} from './history'
import {request} from './runner'

type Project={id:string,name:string,tests:string,commits:{sha:string}[]}
const status:Record<string,string>={done:'完成',running:'运行中',error:'失败',cancelled:'已取消'}
const result=(s:string|null)=>s==='passed'?'通过':s==='failed'?'失败':'未知'
const time=(r:RecordInfo)=>new Date(r.started).toLocaleString('zh-CN',{hour12:false})
const seconds=(n?:number)=>n==null?'未记录':n.toFixed(2)+' 秒'

function Summary({job,prior}:{job:RecordInfo,prior?:RecordInfo}){
 const r=job.report!
 const rows=prior?compareRuns(prior,job):[]
 const failed=r.cases.filter(t=>outcome(t)==='failed')
 const tested=r.cases.filter(t=>outcome(t)!=null)
 const top=r.ranking[0]
 return <div className="paper">
 <h2>{job.name} · 故障分析</h2><p>{time(job)}　·　耗时 {seconds(job.elapsed)}　·　{r.verified?'全量结果可用':'仅选测'}</p>
 <code>{job.base} → {job.head}</code>
 <div className="placements"><div>选中<b>{r.cases.filter(t=>t.selected).length}</b></div><div>已知结果<b>{tested.length}</b></div><div>失败<b>{failed.length}</b></div><div>漏检<b>{r.verified?failed.filter(t=>!t.selected).length:'未知'}</b></div></div>
 {top&&<div className="note">优先检查 {top.file} 第 {top.line} 行 · 融合分 {top.scores.Fusion.toFixed(3)}。分数表示排查顺序。</div>}
 {failed.map(t=><p key={t.id}><b>{t.id}</b>　{t.error}　{t.selected?'选测命中':'全量复核发现'}</p>)}
 {prior&&<><h3>历史对比</h3><p>{time(prior)} → {time(job)}</p><code>{prior.head} → {job.head}</code>
 <p>任务耗时　{seconds(prior.elapsed)} → {seconds(job.elapsed)}　{prior.head===job.head?'目标提交相同。':prior.base===job.head&&prior.head===job.base?'两次提交方向相反，属于回退对照。':''}</p>
 <div className="filters">{['新增失败','恢复通过','持续失败','持续通过','未对齐'].map(label=><b key={label}>{label} {rows.filter(t=>t.label===label).length}　</b>)}</div>
 <p>按 pytest 用例编号对齐，优先采用全量结果。任一侧未执行或缺少记录均归为未对齐。</p>
 <table><thead><tr><th>用例</th><th>历史</th><th>当前</th><th>变化</th></tr></thead>
 <tbody>{rows.map(t=><tr key={t.id}><td>{t.id}</td><td>{result(t.left)}</td><td>{result(t.right)}</td><td>{t.label}</td></tr>)}</tbody></table></>}
 <h3>当前执行记录</h3>
 <table><thead><tr><th>用例</th><th>基准</th><th>选测</th><th>复核</th></tr></thead><tbody>{r.cases.map(t=><tr key={t.id}><td>{t.id}</td><td>{result(t.baseline)}</td><td>{result(t.result)}</td><td>{result(t.audit)}</td></tr>)}</tbody></table>
 {r.stages&&<><h3>阶段耗时</h3>{r.stages.map(s=><div key={s.name}>{s.name}　{Number(s.seconds).toFixed(3)} 秒</div>)}</>}
 {!!r.ranking.length&&<><h3>候选位置</h3>{r.ranking.map(t=><code key={t.file+':'+t.line}>{t.file} · L{t.line}　{t.scores.Fusion.toFixed(4)}　{t.changed?'有修改':''}</code>)}</>}
 </div>
}

function ReportPanel({jobs}:{jobs:RecordInfo[]}){
 const [chosen,choose]=useState(jobs[0].id)
 const [prev,change]=useState(jobs[1]?.id||'')
 const [data,show]=useState<RecordInfo[]>([])
 const [error,fail]=useState('')
 const panel=useRef<HTMLDivElement>(null)
 useEffect(()=>{
   let gone=false
   show([]);fail('')
   Promise.all([chosen,prev].filter(Boolean).map(id=>request('jobs/'+id))).then(values=>{
     if(gone)return
     if(values.some(v=>!v.report||v.project!==jobs[0].project))throw Error('记录不可用')
     show(values)
   }).catch(e=>{if(!gone)fail(String(e))})
   return ()=>{gone=true}
 },[chosen,prev])
 const ready=data[0]?.id===chosen&&(data[1]?.id||'')===prev
 function download(){
   if(!panel.current||!ready)return
   const html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TraceLens 故障报告</title><style>body{font:15px/1.7 system-ui;max-width:960px;margin:32px auto;padding:16px;color:#162a43;overflow-wrap:anywhere}code{display:block}table{width:100%;border-collapse:collapse;table-layout:fixed}td,th{padding:7px;text-align:left;border-bottom:1px solid #cbd5e1}th:first-child{width:45%}.placements{display:flex;flex-wrap:wrap;gap:24px;margin:20px 0}.placements b{display:block;font-size:24px}.note{background:#eaf6f5;padding:14px}tr{break-inside:avoid}</style><body><b>TraceLens</b>'+panel.current.innerHTML+'</body></html>'
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'}))
   a.download='TraceLens-'+chosen.slice(0,8)+'.html';a.click()
   setTimeout(()=>URL.revokeObjectURL(a.href),3000)
 }
 const option=(j:RecordInfo)=><option key={j.id} value={j.id}>{time(j)} · {j.head.slice(0,8)} · {j.id.slice(0,5)}</option>
 return <section className="benchBox">
 <div className="line"><h2>运行对比</h2><button className="primary" disabled={!ready} onClick={download}>导出 HTML 报告</button></div>
 <div className="runFields"><label>当前任务<select value={chosen} onChange={e=>{choose(e.target.value);if(prev===e.target.value)change('')}}>{jobs.map(option)}</select></label>
 <label>历史任务<select value={prev} onChange={e=>change(e.target.value)}><option value="">仅当前任务</option>{jobs.filter(j=>j.id!==chosen).map(option)}</select></label>
 <a href={'?job='+chosen+'#workflow'}>查看任务与日志 ↗</a></div>
 {error?<p role="alert">{error}</p>:ready?<div ref={panel}><Summary job={data[0]} prior={data[1]}/></div>:<p>正在加载…</p>}
 </section>
}

export function Projects(){
 const [projects,setProjects]=useState<Project[]>([]),[jobs,setJobs]=useState<RecordInfo[]>([])
 const [key,select]=useState(''),[error,fail]=useState(''),[refresh,reload]=useState(0)
 useEffect(()=>{
   let gone=false
   Promise.all([request('projects'),request('jobs')]).then(([list,runs])=>{
     if(gone)return
     setProjects(list);setJobs(runs);fail('')
   }).catch(e=>{if(!gone)fail(String(e))})
   return ()=>{gone=true}
 },[refresh])
 useEffect(()=>{
  if(!jobs.some(job=>job.status==='running'))return
  const timer=window.setTimeout(()=>reload(n=>n+1),1200)
  return ()=>window.clearTimeout(timer)
 },[jobs])
 const current=projects.find(p=>p.id===key)||projects[0]
 const list=jobs.filter(j=>j.project===current?.id)
 const done=list.filter(j=>j.status==='done')
 return <main className="bench hybrid real projects">
 <div className="toolbar"><h1>项目中心</h1><a href="?project=#workflow">登记说明与运行器 ↗</a><button onClick={()=>reload(refresh+1)}>刷新</button></div>
 {error&&<p role="alert">{error}</p>}
 <div className="benchGrid"><section className="benchBox"><h2>本机项目 · {projects.length}</h2>
 <div className="faults">{projects.map(p=><button key={p.id} aria-pressed={p.id===current.id} onClick={()=>select(p.id)}>{p.name} · {p.tests}<small>{p.commits.length} 个提交</small></button>)}</div>
 {list.some(j=>j.status==='running')&&<p role="status">任务执行中，正在更新历史。下方报告仅显示已完成任务。</p>}
 {current&&<><a href={'?project='+current.id+'#workflow'}>为此项目运行测试 →</a>
 <h3>最近 30 条全局任务中</h3>{list.map(j=><p key={j.id}>{time(j)} · {status[j.status]}<br/>{j.head.slice(0,8)} · {seconds(j.elapsed)}</p>)}</>}
 </section>{done.length?<ReportPanel key={current.id+done[0].id} jobs={done}/>:<section className="benchBox">请先完成一次本机回归测试，再查看报告。</section>}</div></main>
}

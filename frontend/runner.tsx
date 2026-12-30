import React,{useEffect,useState} from 'react'

type Project={id:string,name:string,tests:string,commits:{sha:string,title:string}[]}
type Job={project:string,id:string,name:string,started:string,elapsed?:number,log?:string,cancelling?:boolean,status:'running'|'done'|'error'|'cancelled',base:string,head:string,steps?:string[],error?:string,report?:unknown}
const labels={running:'执行中',done:'已完成',error:'执行失败',cancelled:'已取消'}

export async function request(path:string,body?:object){
 const response=await fetch('/api/local/'+path,{
  method:body?'POST':'GET',cache:'no-store',
  headers:{'X-TraceLens':'runner','Content-Type':'application/json'},
  body:body?JSON.stringify(body):undefined
 })
 const data=await response.json()
 if(!response.ok)throw Error(response.status===404?'请在本机启动 Python 版工作台':String(data.detail))
 return data
}

export function Runner({display,clear}:{display:(data:unknown)=>void,clear:()=>void}){
 const [projects,setProjects]=useState<Project[]>([])
 const [jobs,setJobs]=useState<Job[]>([])
 const [project,select]=useState(''),[base,setBase]=useState(''),[head,setHead]=useState('')
 const [verify,setVerify]=useState(true),[sending,submit]=useState(false)
 const [jobId,open]=useState(''),[job,update]=useState<Job>()
 const [error,fail]=useState(''),[refresh,reload]=useState(0)
 const log=React.useRef<HTMLPreElement>(null)
 const [follow,scroll]=useState(true)
 useEffect(()=>{
  if(follow&&log.current)log.current.scrollTop=log.current.scrollHeight
 },[job?.log,follow])
 async function stop(){
  if(!job)return
  try{await request('jobs/'+job.id+'/cancel',{});update(old=>old?.id===job.id&&old.status==='running'?{...old,cancelling:true}:old)}
  catch(e){fail(String(e));reload(v=>v+1)}
 }
 const current=projects.find(p=>p.id===project)
 const busy=sending||jobs.some(j=>j.status==='running')
 function choose(p:Project){
  select(p.id);setBase(p.commits[1]?.sha||'');setHead(p.commits[0]?.sha||'')
 }
 useEffect(()=>{
  let disposed=false
  Promise.all([request('projects'),request('jobs')]).then(([list,recent])=>{
   if(disposed)return
   setProjects(list);setJobs(recent);fail('')
   const query=new URLSearchParams(location.search)
   const target=recent.find((j:Job)=>j.status==='running')||recent.find((j:Job)=>j.id===query.get('job'))
   const wanted=target?.project||project||query.get('project')
   const selected=list.find((p:Project)=>p.id===wanted)||list[0]
   if(selected)choose(selected)
   open(target?.id||recent.find((j:Job)=>j.project===selected?.id)?.id||'')
  }).catch(e=>{if(!disposed)fail(e.message)})
  return ()=>{disposed=true}
 },[refresh])
 useEffect(()=>{
  if(!jobId)return
  clear()
  let disposed=false,timer:number
  async function poll(){
   try{
    const state:Job=await request('jobs/'+jobId)
    if(disposed)return
    update(state)
    if(state.status==='running')timer=window.setTimeout(poll,550)
    else{
      setJobs(existing=>existing.map(v=>v.id===jobId?state:v))
      if(state.report)display(state.report)
    }
   }catch(e){if(!disposed)fail(String(e))}
  }
  poll()
  return ()=>{disposed=true;window.clearTimeout(timer)}
 },[jobId,refresh])
 async function start(){
  submit(true);fail('')
  try{
   const state=await request('jobs',{project,base,head,verify})
   setJobs(list=>[state,...list].slice(0,30));update(state);open(state.id)
  }catch(e){fail(String(e))}finally{submit(false)}
 }
 function download(){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(job?.report,null,2)],{type:'application/json'}))
  a.download='tracelens-'+jobId.slice(0,8)+'.json'
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 }
 return <section className="benchBox runner">
 <div className="line"><h2>运行本机项目</h2><button disabled={sending} onClick={()=>reload(refresh+1)}>刷新项目与任务</button></div>
 <details open={!projects.length}><summary>如何登记可信项目？</summary>
 <p>在 TraceLens 目录用装有 pytest 和项目依赖的 Python 执行一次，再刷新项目。运行会以当前用户身份执行两版代码。</p>
 <pre>python runner.py "你的本地 Git 仓库" --tests tests</pre>
 <p>用 python runner.py :demo 可创建并登记运费示例。</p></details>
 {error&&<p role="alert">{error}</p>}
 {current&&<>
 <div className="runFields"><label>已登记项目<select value={project} onChange={e=>choose(projects.find(p=>p.id===e.target.value)!)}>
 {projects.map(p=><option key={p.id} value={p.id}>{p.name} · {p.tests}</option>)}</select></label>
 {['基准提交','目标提交'].map((name,i)=><label key={name}>{name}<select value={i?head:base} onChange={e=>(i?setHead:setBase)(e.target.value)}>
 {current.commits.map(v=><option key={v.sha} value={v.sha}>{v.sha.slice(0,8)}　{v.title}</option>)}</select></label>)}</div>
 <div className="line"><label><input type="checkbox" checked={verify} onChange={e=>setVerify(e.target.checked)}/> 选测后全量复核</label>
 <button className="primary" disabled={busy||!base||!head||base===head} onClick={start}>{busy?'执行中…':'运行回归测试'}</button></div>
 {(!head||!base||base===head)&&<p>请选择两个不同的有效提交。</p>}</>}
 {jobs.length>0&&<label>任务历史<select disabled={busy} value={jobId} onChange={e=>{update(undefined);open(e.target.value)}}>
 {jobs.map(j=><option key={j.id} value={j.id}>{new Date(j.started).toLocaleString()} · {j.name} · {j.head.slice(0,8)} · {labels[j.status]}</option>)}</select></label>}
 {job&&<div className="note" aria-live="polite"><b>{job.name}　{job.base.slice(0,8)} → {job.head.slice(0,8)}　{job.cancelling?'正在取消':labels[job.status]}</b>
 <div className="line"><span>任务耗时　{job.elapsed==null?'未记录':job.elapsed.toFixed(1)+' 秒'}</span>
 {job.status==='running'&&<button className="stopRun" disabled={job.cancelling} onClick={stop}>取消任务</button>}</div>
 <p>{job.steps?.join(' → ')}</p>{job.error&&<p role="alert">{job.error}</p>}
 {job.log&&<div aria-live="off"><div className="line"><b>pytest 日志 · 最近 16 KB</b><button onClick={()=>scroll(!follow)}>{follow?'暂停跟随':'跟随最新'}</button></div><pre className="runLog" ref={log}>{job.log}</pre></div>}
 {job.status==='done'&&<button onClick={download}>下载本次报告</button>}</div>}
 </section>
}

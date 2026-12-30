import {TestPlan} from './testPlan'
import type {TestCase} from './impact'
import recorded from './j01.json'
import {ImpactPanel} from './impactPanel'
import React,{useState} from 'react'
import data from '../benchmark/semantic/results.json'
type Node={id:string,name:string,file?:string,line?:number}
type Edge=[string,string]
type Repo={cases?:TestCase[],repo:string,sha:string,files:number,nodes:Node[],edges:Edge[]}
const sample=data.rows.find(r=>r.id==='J01')!
const observed:Edge[]=(sample.edges||[]).map(([a,b]):Edge=>[String(a),String(b)])
const functions=[...new Set(observed.flat())].map(id=>({id,name:id.split(':').slice(2).join(':')}))

export function CallGraph({nodes,edges,repo}:{nodes:Node[],edges:Edge[],repo?:Repo}){
 const [selected,pick]=useState(()=>nodes.find(n=>n.name==='TreeInterpreter.visit_comparator')?.id??nodes[0]?.id??''),[zoom,scale]=useState(1),[query,search]=useState('')
 const center=nodes.find(n=>n.id===selected)
 if(!center)return <p>该快照没有可展示的函数。</p>
 const byId=new Map(nodes.map(n=>[n.id,n]))
 const cross=edges.filter(([a,b])=>byId.get(a)?.file!==byId.get(b)?.file)
 const incoming=edges.filter(e=>e[1]===selected),outgoing=edges.filter(e=>e[0]===selected)
 const related=[...new Set([...incoming.map(e=>e[0]),...outgoing.map(e=>e[1])])].filter(x=>x!==selected)
 const visible=related.slice(0,12)
 const neighbors=visible.map((id,i)=>{
  const angle=2*Math.PI*i/visible.length
  return {id,x:360+255*Math.cos(angle),y:195+137*Math.sin(angle)}
 })
 const choices=nodes.filter(n=>n.id.toLowerCase().includes(query.toLowerCase())||n.name.toLowerCase().includes(query.toLowerCase()))
 return <div className="callGraph">
 <div className="line"><label>查找函数 <input value={query} onChange={e=>search(e.target.value)} placeholder="函数名或路径"/></label>
 <div><button onClick={()=>scale(Math.max(.5,zoom-.25))} aria-label="缩小">−</button> <button onClick={()=>scale(1)}>{Math.round(100*zoom)}%</button> <button onClick={()=>scale(Math.min(2.5,zoom+.25))} aria-label="放大">＋</button></div></div>
 <select aria-label="选择图谱函数" value={choices.some(n=>n.id===selected)?selected:''} onChange={e=>pick(e.target.value)}>
 <option value="" disabled>{choices.length?'选择函数':'没有匹配函数'}</option>{choices.map(n=><option key={n.id} value={n.id}>{n.name} · {n.file??n.id.split(':')[0]}</option>)}</select>
 {repo&&<details><summary>跨文件调用 · {cross.length} 条</summary><div className="crossLinks">{cross.map(([a,b])=><div key={a+'|'+b}>
 <button onClick={()=>{search('');pick(a)}}>{byId.get(a)?.name} · {byId.get(a)?.file}</button> → <button onClick={()=>{search('');pick(b)}}>{byId.get(b)?.name} · {byId.get(b)?.file}</button>
 </div>)}</div></details>}
 <div className="graphLayout"><div className="graphLeft"><div className="graphCanvas"><div style={{width:720*zoom,height:390*zoom,position:'relative'}}>
 <svg width="100%" height="100%" viewBox="0 0 720 390" aria-hidden="true"><defs><marker id="callArrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="currentColor"/></marker></defs>
 {neighbors.map(({id,x,y})=><g key={id}>
 {incoming.some(e=>e[0]===id)&&<line x1={x} y1={y} x2={360+(x-360)*.27} y2={195+(y-195)*.27} markerEnd="url(#callArrow)"/>}
 {outgoing.some(e=>e[1]===id)&&<line x1={360} y1={195} x2={x+(360-x)*.27} y2={y+(195-y)*.27} markerEnd="url(#callArrow)"/>}
 </g>)}</svg>
 {[{id:selected,x:360,y:195},...neighbors].map(n=><button key={n.id} className="graphNode" aria-pressed={n.id===selected} onClick={()=>{search('');pick(n.id)}} title={n.id} style={{left:n.x/720*100+'%',top:n.y/390*100+'%'}}>{nodes.find(v=>v.id===n.id)?.name}</button>)}
 </div></div>
 <p>当前函数 <b>{center.name}</b> · {incoming.length} 个入边 · {outgoing.length} 个出边{related.length>12?' · 图中展示前 12 个邻居':''}</p>
 {repo&&<a href={'https://github.com/'+repo.repo+'/blob/'+repo.sha+'/'+center.file?.split('/').map(encodeURIComponent).join('/')+'#L'+center.line} target="_blank" rel="noreferrer">打开固定版本源码 ↗</a>}
 </div>
 <ImpactPanel key={selected} target={selected} edges={edges} symbols={byId}
  select={id=>{search('');pick(id)}} dynamic={!repo}
  origin={'https://github.com/'+(repo?.repo??sample.project)+'/blob/'+(repo?.sha??sample.bug)+'/'}/>
 </div>
 <TestPlan key={'test-'+selected} target={selected} edges={edges} cases={repo?repo.cases:recorded}
  dynamic={!repo} labels={byId} sha={repo?.sha??sample.fix}/>
 </div>
}

type Saved={id:number,repo:string,sha:string}
export function GraphPage(){
 const [history,saveHistory]=useState<Saved[]>([])
 const revision=React.useRef(0)
 async function refreshHistory(){
  const ticket=++revision.current
  const response=await fetch('/api/repos/history')
  if(!response.ok)throw Error('本机历史读取失败')
  const list=await response.json()
  if(ticket===revision.current)saveHistory(list)
 }
 React.useEffect(()=>{refreshHistory().catch(()=>fail('本机历史读取失败'))},[])
 async function reopen(id:number){
  loading(true);fail('')
  try{
   const response=await fetch('/api/repos/history/'+id)
   if(!response.ok)throw Error('快照读取失败')
   setRepo(await response.json())
  }catch{fail('快照读取失败')}finally{loading(false)}
 }

 const [repo,setRepo]=useState<Repo>(),[busy,loading]=useState(false),[error,fail]=useState('')
 return <main className="bench graphPage">
 <div className="toolbar"><h1>代码调用图</h1><a href="#workflow">本地项目回归 ↗</a><a href="#selection">查看测试推荐评测 ↗</a></div>
 <section className="benchBox"><h2>导入公开 GitHub 仓库</h2>
 <form className="graphForm" onSubmit={async e=>{
 e.preventDefault()
 const f=new FormData(e.currentTarget)
 loading(true);fail('')
 try{
  const res=await fetch('/api/repos/graph',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({repo:f.get('repo'),ref:f.get('ref')})})
  const result=await res.json()
  if(!res.ok)throw Error(typeof result.detail==='string'?result.detail:'无法导入仓库')
  setRepo(result)
  await refreshHistory()
 }catch(e){fail(e instanceof Error?e.message:'无法导入仓库')}finally{loading(false)}
 }}>
 <label>仓库<input name="repo" defaultValue="pallets/markupsafe" required maxLength={220}/></label><label>分支、标签或 SHA<input name="ref" defaultValue="3.0.2" required maxLength={100}/></label>
 <button className="primary" disabled={busy}>{busy?'正在读取仓库…':'导入并分析'}</button>
 </form>
 {history.length>0&&<label>本机快照　<select disabled={busy} aria-label="本机快照" value={history.find(h=>h.sha===repo?.sha&&h.repo===repo.repo)?.id??0} onChange={e=>{const key=Number(e.target.value);if(key)reopen(key);else setRepo(undefined)}}>
 <option value={0}>J01 · 动态示例</option>
 {history.map(h=><option key={h.id} value={h.id}>{h.repo} · {h.sha.slice(0,10)}</option>)}</select></label>}
 {error&&<p role="alert">{error}</p>}
 </section>
 <section className="benchBox"><h2>{repo?repo.repo:'J01 · 字符串比较失败'}</h2>
 <p>{repo?'静态分析 · 支持模块导入、别名和 self / cls 直接方法调用。扫描上限 120 个文件、250 个函数。':'动态调用 · 一次真实修复案例中的失败测试记录。'}</p>
 {repo&&<p><a href={'https://github.com/'+repo.repo+'/commit/'+repo.sha} target="_blank" rel="noreferrer">{repo.sha.slice(0,12)} ↗</a> · 扫描 {repo.files} 个文件 · {repo.nodes.length} 个函数 · {repo.edges.length} 条边 <button onClick={()=>setRepo(undefined)}>回到运行示例</button></p>}
 <CallGraph key={repo?repo.repo+repo.sha:'sample'} nodes={repo?.nodes||functions} edges={repo?.edges||observed} repo={repo}/>
 </section></main>
}

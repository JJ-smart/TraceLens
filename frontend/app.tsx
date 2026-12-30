import {Projects} from './projects'
import {Workflow} from './workflow'
import {Selection} from './selection'
import {GraphPage} from './graph'
import {Overview} from './overview'
import {Semantic} from './semantic'
import {Real} from './real'
import {Adaptive} from './adaptive'
import {Hybrid} from './hybrid'
import {Benchmark} from './benchmark'
import source from './source.json'
import {Ranking} from './ranking'
import {Evidence} from './evidence'
import React,{useState,useEffect,useRef} from 'react'
import {createRoot} from 'react-dom/client'
type Args=Record<string,string|number>
type Target={tool:string,args:Args,missing:string[]}
import {CallDiff, type Snapshot} from './callDiff'
type Run=Target & {source?:Snapshot,trace:{rule:Args|null,merge:Args|null}}
type Pair={id:string,expected:Target,baseline:Run,candidate:Run}
type EventRow={id:string,status:string,old_ok:boolean,new_ok:boolean,first_difference:null|{stage:string,before:unknown,after:unknown}}
type Report={input:{name:string,cases:Pair[]},result:{counts:Record<string,number>,cases:EventRow[]}}
type Entry={id:number,name:string,total:number,regressions:number,created:string}
const groups=['退步','改善','仍有错误','保持正确']
const colors=['var(--red)','var(--green)','var(--amber)','var(--muted)']
const titles:Record<string,{question:string}>=source.cases
async function api(path:string,payload?:unknown){
 const res=await fetch('/api/'+path,payload?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}:{cache:'no-store'})
 const data=await res.json()
 if(!res.ok)throw Error(Array.isArray(data.detail)?data.detail.slice(0,3).map((e:any)=>e.loc.slice(1).join('.')+' '+e.msg).join(' / '):data.detail||'请求失败')
 return data
}
function download(data:unknown){
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 a.download='TraceLens-cases.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function External({p}:{p:Pair}){
 const a=p.baseline.source,b=p.candidate.source
 if(!a||!b)return <section className="proof"><h2>执行记录</h2><p>此记录未附带两版函数源码。</p><pre>{JSON.stringify({基准:p.baseline.trace,候选:p.candidate.trace},null,2)}</pre></section>
 return <CallDiff key={p.id+JSON.stringify(a)+JSON.stringify(b)} a={a} b={b}/>
}
function Detail({item:r,pair:p,builtin,onJump}:{onJump:()=>void,item:EventRow,pair:Pair,builtin:boolean}){
 const cols=[p.expected,p.baseline,p.candidate]
 const names=Array.from(new Set(cols.flatMap(c=>Object.keys(c.args)))).sort()
 const diff=r.first_difference
 const rows:[string,unknown[]][]=[['工具',cols.map(c=>c.tool)],...names.map((k):[string,unknown[]]=>['args.'+k,cols.map(c=>Object.hasOwn(c.args,k)?c.args[k]:undefined)]),['缺失字段',cols.map(c=>c.missing)]]
 const first=rows.find(([,v])=>JSON.stringify(v[1])!==JSON.stringify(v[2]))
 const fmt=(v:unknown)=>v===undefined?'未提供':typeof v==='string'?(v||'空字符串'):JSON.stringify(v)
 return <article><div className="casehead"><div className="line"><h2>{r.id}　{builtin?titles[r.id]?.question:p.candidate.tool}</h2><strong style={{color:colors[groups.indexOf(r.status)]}}>{r.old_ok?'通过':'失败'} → {r.new_ok?'通过':'失败'}</strong></div>
 {first&&<div className="delta"><code>{first[0]}</code>　{fmt(first[1][1])} → <b>{fmt(first[1][2])}</b>　<span>预期 {fmt(first[1][0])}</span></div>}</div>
 <section className="fields"><h2>参数对照</h2><div className="note">{diff?<><b>首次差异 · {diff.stage}</b><code>{diff.before===null?'未执行':JSON.stringify(diff.before)} → {diff.after===null?'未执行':JSON.stringify(diff.after)}</code></>:'记录中的各步骤一致。'}</div>
 <table><thead><tr>{['字段','预期','基准','候选'].map(t=><th key={t}>{t}</th>)}</tr></thead>
 <tbody>{rows.map(([name,values])=><tr key={name}><td>{name}</td>{values.every(v=>JSON.stringify(v)===JSON.stringify(values[0]))?<td colSpan={3}>{fmt(values[0])} · 一致</td>:values.map((v,i)=><td key={i} className={JSON.stringify(v)!==JSON.stringify(values[0])?'wrong':''}>{fmt(v)}</td>)}</tr>)}</tbody></table>
 <p>带 ! 的值偏离预期。首次差异仅供排查。</p>
 <details><summary>查看两版规则解析和合并记录</summary><pre>{JSON.stringify({基准:p.baseline.trace,候选:p.candidate.trace},null,2)}</pre></details></section>{builtin?<Evidence onJump={onJump} key={p.id} pair={p}/>:<External p={p}/>}</article>
}
function App(){
 const [hash,setHash]=useState(location.hash)
 const bench=['#projects','#workflow','#selection','#graph','#overview','#practice','#semantic'].includes(hash)||hash==='#real'||hash==='#benchmark'||hash==='#hybrid'||hash==='#adaptive'
 useEffect(()=>{
  const sync=()=>setHash(location.hash)
  window.addEventListener('hashchange',sync);return ()=>window.removeEventListener('hashchange',sync)
 },[])
 const [history,setHistory]=useState<Entry[]>([]),[report,setReport]=useState<Report>(),[id,setId]=useState(0)
 const [filter,setFilter]=useState('全部'),[sel,setSel]=useState(''),[error,setError]=useState(''),[saving,setSaving]=useState(false)
 const [query,search]=useState(''),[pane,view]=useState('code')
 const [dark,theme]=useState(()=>localStorage.getItem('tl-theme')==='dark'||(!localStorage.getItem('tl-theme')&&matchMedia('(prefers-color-scheme: dark)').matches))
 useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light'},[dark])
 const ticket=useRef(0),modal=useRef<HTMLDialogElement>(null)
 function action(fn:()=>Promise<void>){setError('');fn().catch(e=>setError(e.message))}
 async function load(n:number){
  const serial=++ticket.current
  let obj:Report
  if(n>0)obj=await api('runs/'+n)
  else{const input=await api(n===-1?'shipping':'sample');obj={input:{...input,name:n===-1?'运费计算 · 满 99 元免邮':'教务助手 · 规则优先版'},result:await api('compare',input)}}
  if(serial!==ticket.current||['#projects','#workflow','#selection','#graph','#overview','#benchmark','#hybrid','#adaptive','#real','#semantic','#practice'].includes(location.hash))return
  window.history.replaceState(null,'',n===-1?'#shipping':n===0?'#academic':'#run-'+n)
  search('');view('code');setReport(obj);setId(n);setSel((obj.result.cases.find(c=>c.status==='退步')||obj.result.cases[0]).id);setFilter('全部')
 }
 useEffect(()=>action(async()=>{const list=await api('runs');setHistory(list);if(!ticket.current)await load(location.hash==='#shipping'?-1:location.hash==='#academic'?0:list.find((h:Entry)=>location.hash==='#run-'+h.id)?.id||list[0]?.id||0)}),[])
 useEffect(()=>{
  const move=()=>!['#projects','#workflow','#selection','#graph','#overview','#benchmark','#hybrid','#adaptive','#real','#semantic','#practice'].includes(location.hash)&&action(()=>load(location.hash==='#shipping'?-1:history.find(h=>location.hash==='#run-'+h.id)?.id||0))
  window.addEventListener('hashchange',move);return ()=>window.removeEventListener('hashchange',move)
 },[history])
 async function save(form:HTMLFormElement){
   setSaving(true)
   try{
    const fd=new FormData(form),file=fd.get('file') as File
    if(file.size>2000000)throw Error('请将文件拆分到 2 MB 以内')
    let obj
    try{obj=JSON.parse(await file.text())}catch{throw Error('JSON 格式错误，请检查引号和逗号')}
    if(!Array.isArray(obj?.cases))throw Error('需要 cases 数组，请参照示例文件')
    const saved=await api('runs',{name:String(fd.get('name')).trim(),cases:obj.cases})
    form.reset();modal.current?.close();setHistory(await api('runs'));await load(saved.id)
   }finally{setSaving(false)}
 }
 const rows=report?.result.cases.filter(c=>(filter==='全部'||c.status===filter)&&(c.id+' '+(id===0?titles[c.id]?.question:'')).toLowerCase().includes(query.trim().toLowerCase()))||[]
 const focus=rows.find(c=>c.id===sel)||rows[0]
 const old=report?.result.cases.filter(c=>c.old_ok).length,now=report?.result.cases.filter(c=>c.new_ok).length
 function choose(v:string){search('');setFilter('全部');setSel(v);view('code')}
 const selected=report&&focus?report.input.cases[report.result.cases.indexOf(focus)]:null
 const ranked=report?.input.cases.some(c=>c.candidate.source)
 return <><header><a href="#overview" className="brand" aria-label="TraceLens 总览"><svg width="30" height="30" viewBox="0 0 32 32" fill="none" aria-hidden="true"><rect width="32" height="32" rx="9" fill="#425CE4"/><path d="M6 17h5l3-9 4 16 3-11 2 4h4" stroke="white" strokeWidth="2.2" strokeLinejoin="round"/></svg>TraceLens</a>
 <div className="areas"><a href="#overview" aria-current={hash==='#overview'?'page':undefined}>总览</a><a href="#projects" aria-current={hash==='#projects'?'page':undefined}>项目中心</a><a aria-current={!bench?'page':undefined} href={id===-1?'#shipping':id===0?'#academic':'#run-'+id}>回归分析</a><a aria-current={hash==='#benchmark'?'page':undefined} href="#benchmark">算法评测</a><a aria-current={['#hybrid','#adaptive'].includes(hash)?'page':undefined} href="#adaptive">混合定位</a><a aria-current={hash==='#real'?'page':undefined} href="#real">真实故障</a><a aria-current={['#practice','#semantic'].includes(hash)?'page':undefined} href="#semantic">语义与图</a><a href="#graph" aria-current={['#graph','#selection','#workflow'].includes(hash)?'page':undefined}>代码图谱</a></div><nav><button onClick={()=>{localStorage.setItem('tl-theme',dark?'light':'dark');theme(!dark)}}>{dark?'☀ 浅色':'☾ 深色'}</button>{!bench&&<button className="primary" onClick={()=>{setError('');modal.current?.showModal()}}>＋ 导入对比</button>}</nav></header>
 {bench?(hash==='#projects'?<Projects/>:hash==='#workflow'?<Workflow/>:hash==='#selection'?<Selection/>:hash==='#graph'?<GraphPage/>:hash==='#overview'?<Overview/>:['#practice','#semantic'].includes(hash)?<Semantic/>:hash==='#real'?<Real/>:hash==='#adaptive'?<Adaptive/>:hash==='#hybrid'?<Hybrid/>:<Benchmark/>):<main data-pane={pane}><div className="toolbar"><h1>回归分析</h1><a href="#workflow">本地项目 ↗</a><label>运行记录　<select aria-label="运行记录" value={id} onChange={e=>action(()=>load(+e.target.value))}><option value="0">教务助手 · 内置示例</option><option value="-1">运费计算 · 外部 SDK 示例</option>{history.map(h=><option key={h.id} value={h.id}>#{h.id} {h.name} · {new Date(h.created).toLocaleDateString()}</option>)}</select></label>
 {report&&<button onClick={()=>download(report.input)}>导出当前用例 ↓</button>}</div>
 {error&&<p role="alert">{error}</p>}
 {report&&<section className="stats"><div className="pass">通过数　<b>{old} → {now}</b> / {report.input.cases.length}</div>
 <div className="bar">{groups.map((g,i)=><i key={g} style={{flex:report.result.counts[g],background:colors[i]}}/>)}</div>
 <div className="filters">{['全部',...groups].map((g,i)=><button key={g} aria-pressed={filter===g} onClick={()=>{setFilter(g);search('');view('code')}}><b style={{color:colors[i-1]}}>{g}</b>　{report.result.counts[g]??report.input.cases.length}</button>)}</div></section>}
 <div className="mobile">{[['list','用例'],['code','源码'],['info','参数'],...(id===0?[['ai','诊断']]:ranked?[['rank','排序']]:[])].map(([k,v])=><button key={k} aria-pressed={pane===k} onClick={()=>view(k)}>{v}</button>)}</div>
 <div className="grid"><aside><div className="line"><h2>测试用例</h2><small>{rows.length} 条</small></div>
 <input type="search" placeholder="查找用例…" aria-label="查找用例" value={query} onChange={e=>search(e.target.value)}/>
 <div className="caseList">{rows.map(c=><button key={c.id} aria-pressed={focus===c} onClick={()=>{setSel(c.id);view('code')}}><span>{c.id}</span><b style={{color:colors[groups.indexOf(c.status)]}}>{c.status}</b>{id===0&&<small>{titles[c.id]?.question}</small>}</button>)}</div></aside>
 {report&&focus&&selected?<Detail onJump={()=>view('code')} builtin={id===0} item={focus} pair={selected}/>:<section className="empty">{report?'没有符合条件的用例':'正在读取记录…'}{report&&<button onClick={()=>{search('');setFilter('全部');view('code')}}>清空筛选</button>}</section>}
 {report&&ranked&&<Ranking key={id} pairs={report.input.cases} results={report.result.cases} choose={choose}/>}</div>
 <footer><a href="/docs">API 文档</a><a href="/experiment">教务实验</a>{id>0?'已保存至本机 SQLite':'示例预览 · 未写入历史'}　<button onClick={()=>action(async()=>download(await api('sample')))}>下载示例 JSON</button></footer></main>}
  <dialog aria-label="新建对比" ref={modal}><form onSubmit={e=>{e.preventDefault();const form=e.currentTarget;action(()=>save(form))}}><h2>新建对比</h2><p>导入前请检查源码是否包含个人信息或密钥。每组 1–500 条，最多 2 MB。仅保留接口支持的字段。</p>
 <button type="button" onClick={()=>action(async()=>download(await api('sample')))}>下载示例 JSON</button><label>记录名称<input name="name" required maxLength={80}/></label><label>配对数据<input name="file" type="file" required accept=".json"/></label>
 {error&&<p role="alert">{error}</p>}<div className="line"><button type="button" disabled={saving} onClick={()=>{modal.current?.close();setError('')}}>取消</button><button className="primary" disabled={saving}>对比并保存</button></div></form></dialog></>
}
createRoot(document.getElementById('app')!).render(<App/>)


import React, {useState} from 'react'
import {upstream, type Edge} from './impact'

type SymbolInfo = {id:string, name:string, file?:string, line?:number}
type Props = {
  target:string
  edges:Edge[]
  symbols:Map<string, SymbolInfo>
  select:(id:string)=>void
  origin:string
  dynamic:boolean
}
export function ImpactPanel({target, edges, symbols, select, origin, dynamic}:Props){
  const [scope, setScope] = useState('all')
  const [file, setFile] = useState('')
  const paths = React.useMemo(()=>upstream(target,edges),[target,edges])
  const fileOf = (id:string)=>symbols.get(id)?.file ?? id.split(':')[0]
  const lineOf = (id:string)=>symbols.get(id)?.line ?? Number(id.split(':')[1])
  const files = Array.from(new Set(paths.map(row=>fileOf(row.id)))).sort()
  const direct = paths.filter(row=>row.path.length===2).length
  const options = [['all','全部',paths.length],['direct','直接',direct],['indirect','间接',paths.length-direct]] as const
  const visible = paths.filter(row=>{
    if(file && fileOf(row.id)!==file) return false
    if(scope==='all')return true
    return scope==='direct'?row.path.length===2:row.path.length>2
  })
  return <div className="impact">
    <div className="line"><h2>上游影响范围</h2><small>{dynamic?'失败测试中的调用':'静态推断'}</small></div>
    <div className="note" aria-live="polite"><b>{symbols.get(target)?.name}</b> · {paths.length} 个上游函数，分布在 {files.length} 个文件</div>
    {paths.length===0?<p>这份图里没有观测到调用者。可选择其他节点或检查仓库扫描范围。</p>:<>
      <div className="filters">{options.map(([k,label,count])=><button key={k} aria-pressed={scope===k} onClick={()=>setScope(k)}>{label} {count}</button>)}</div>
      <select value={file} onChange={e=>setFile(e.target.value)} aria-label="上游文件">
        <option value="">全部上游文件</option>
        {files.map(f=><option key={f} value={f}>{f} · {paths.filter(x=>fileOf(x.id)===f).length}</option>)}
      </select>
      <p>展开查看一条最短路径。箭头指向被调用者。点击函数可继续向上追踪。</p>
      <div className="pathList">{visible.map(row=><details key={row.id}>
        <summary><b>{row.path.length-1} 跳</b>　{symbols.get(row.id)?.name}<small>{fileOf(row.id)} · L{lineOf(row.id)}</small></summary>
        {row.path.map((id,i)=><div className="pathNode" key={id}>
          <button disabled={id===target} onClick={()=>select(id)}>{i?'↳ ':''}{symbols.get(id)?.name}</button>
          <a target="_blank" rel="noreferrer" href={origin+fileOf(id).split('/').map(encodeURIComponent).join('/')+'#L'+lineOf(id)}>源码 L{lineOf(id)} ↗</a>
        </div>)}
      </details>)}</div>
      {!visible.length&&<p>当前文件与层级下没有匹配项。</p>}
    </>}
    <small>调用关系说明可能受影响的范围，实际变化需结合回归测试确认。</small>
  </div>
}

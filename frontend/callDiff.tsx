import React,{useState} from 'react'
export type Snapshot={file:string,function:string,start:number,lines:string[],executed:number[],children?:Snapshot[]}
import {flatten,align} from './align'
function hit(s?:Snapshot,i?:number){return !!s&&i!==undefined&&s.executed.includes(s.start+i)}
function line(s:Snapshot|undefined,i:number|undefined,changed:boolean,side:string){
 if(!s||i===undefined)return <div className="blank">—</div>
 return <div className={changed?side:''}><span>{s.start+i} {hit(s,i)?'●':'·'}</span><code>{s.lines[i]}</code></div>
}
export function CallDiff({a,b}:{a:Snapshot,b:Snapshot}){
 const [pick,select]=useState(-1)
 const [only,setOnly]=useState(false)
 const nodes=React.useMemo(()=>flatten(a,b).map(n=>{
  const rows=align(n.a?.lines||[],n.b?.lines||[])
  const changed=rows.filter(r=>r.changed)
  const active=changed.filter(r=>hit(n.a,r.a)||hit(n.b,r.b))
  const branch=rows.filter(r=>!r.changed&&hit(n.a,r.a)!==hit(n.b,r.b))
  return {...n,rows,active,changed,branch}
 }),[a,b])
 const index=pick>=0&&pick<nodes.length?pick:Math.max(0,nodes.findIndex(n=>n.active.length))
 const n=nodes[index]
 const visible=only?n.changed:n.rows
 return <section className="proof"><h2>调用链与源码差异</h2>
 <p>共 {nodes.length} 个对齐节点 · {nodes.filter(x=>x.active.length).length} 个节点执行过改动行。点击函数切换。</p>
 <div className="tree">{nodes.map((x,i)=><button key={i} aria-pressed={index===i} onClick={()=>{select(i);setOnly(false)}} style={{paddingLeft:10+Math.min(5,x.depth)*14}}>
 <span>{x.depth?'↳ ':''}{x.a?.function||x.b?.function}</span>
 <small>{!x.a?'仅候选调用':!x.b?'仅基准调用':x.active.length?'改动行已执行':x.changed.length?'改动未执行':'源码相同'}</small></button>)}</div>
 <p>{n.a?.file||n.b?.file} · {n.changed.length} 处行差异 · {n.branch.length} 行相同代码的执行情况不同</p>
 <div className="line"><small>● 已执行　· 未记录　红色为旧行，绿色为新行</small><button disabled={!n.changed.length} onClick={()=>setOnly(!only)}>{only?'全部源码':'只看改动'}</button></div>
 <div className="unified listing"><div className="key">− 基准　＋ 候选　● 已执行</div>
 {visible.map((r,i)=>{
 const sides:[Snapshot|undefined,number|undefined,string][]=[[n.a,r.a,'−'],[n.b,r.b,'＋']]
 if(!r.changed&&hit(n.a,r.a)===hit(n.b,r.b))return <React.Fragment key={i}>{line(n.b,r.b,false,'')}</React.Fragment>
 return <React.Fragment key={i}>{sides.map(([s,j,label],k)=>s&&j!==undefined?<div key={k} className={r.changed?(k?'added':'removed'):hit(s,j)?'seen':''}><span>{label} {s.start+j} {hit(s,j)?'●':'·'}</span><code>{s.lines[j]}</code></div>:null)}</React.Fragment>
 })}</div>
 <div className="split"><div><b>基准 · {n.a?.function||'无'}</b><b>候选 · {n.b?.function||'无'}</b></div>
 {visible.map((r,i)=><div key={i}>{line(n.a,r.a,r.changed,'removed')}{line(n.b,r.b,r.changed,'added')}</div>)}</div>
 <p>按文件名、函数名及同级调用顺序对齐。执行标记来自上传快照，不能单独证明错误原因。</p></section>
}

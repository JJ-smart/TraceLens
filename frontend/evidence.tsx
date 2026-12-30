import reports from './reports.json'
type Diagnosis={status:string,changed:string[],checks:boolean[],overrides:boolean,model?:string,ai?:{reason:string,check:string,citations:string[]}}
const reviews:Record<string,Diagnosis>=reports
import React,{useState} from 'react'
import source from './source.json'
type NodeInfo={file:string,start:number,code:string[],changed:number[],callers:string[]}
const nodes:Record<string,NodeInfo>=source.nodes
const traces:Record<string,{lines:Record<string,number[]>,question:string,matched:string|null,expected:unknown,baseline:unknown,candidate:unknown}>=source.cases
export function Evidence({pair,onJump}:{onJump:()=>void,pair:{id:string,expected:unknown,baseline:{args:unknown},candidate:{args:unknown}}}){
 const [focus,setFocus]=useState('_merge_slots'),[all,setAll]=useState(false)
 const [target,setTarget]=useState<number|null>(null)
 const review=reviews[pair.id]
 function jump(ref:string){
    const [file,num]=ref.split(':'),line=Number(num)
    const entry=Object.entries(nodes).find(([key,n])=>n.file===file&&line>=n.start&&line<n.start+n.code.length&&t.lines[key]?.includes(line))
    if(!entry)return
    onJump();setFocus(entry[0]);setAll(false);setTarget(line)
    requestAnimationFrame(()=>document.getElementById('src-'+line)?.scrollIntoView({block:'center'}))
 }
 const t=traces[pair.id]
 if(!t||JSON.stringify([pair.expected,pair.baseline.args,pair.candidate.args])!==JSON.stringify([t.expected,t.baseline,t.candidate]))return <p>数据与源码快照不一致，已停用行级展示。</p>
 const node=nodes[focus],lines=t.lines[focus]||[],seen=Object.keys(t.lines)
 const touched=node.changed.filter(n=>lines.includes(n))

 const preferred=target??(focus==='_merge_slots'?204:focus==='route_llm'?315:focus==='route'?242:focus==='range_to_hhmm'?163:240)
 const visible=node.code.map((text,i)=>({text,n:node.start+i})).filter(({n})=>all||Math.abs(n-preferred)<=5)
 return <><section className="diagnosis">
 <div className="line"><h2>诊断报告 · {review.status}</h2><small>{review.ai?'DeepSeek · 已保存':'离线判分'}</small></div>
 <p>相对原版，{review.changed.length?'变更参数为 '+review.changed.join('、'):'最终参数未变化'}。{review.overrides?'第 204 行执行了规则覆盖。':'未观测到第 204 行执行。'}</p>
 <div className="checks">{review.checks.map((ok,i)=><div key={i} className={ok?'ok':'fail'}>{['原版','规则优先','修正一','修正二'][i]}<br/><b>{ok?'✓ 通过':'× 失败'}</b></div>)}</div>
 {review.ai?<><h3>模型分析</h3><div>{review.ai.reason}</div><p>建议核实　{review.ai.check}</p>
 <div className="refs">{review.ai.citations.map(ref=><button key={ref} onClick={()=>jump(ref)}>↳ {ref}</button>)}</div>
 <small>{review.model} · 已核对判分与执行行。解释仍需人工核实。</small></>:<p>本例仅展示程序结果。可选择 Q03、Q07 或 Q02 查看模型报告。</p>}
 </section><section className="proof">
 <div className="line"><h2>源码证据</h2><code>3948458 · 实际回放</code></div>
 <p>{t.question}　{t.matched&&<>规则匹配到「{t.matched}」</>}</p>
 <div className="tree">{['route_llm','_build','route','range_to_hhmm','_merge_slots'].map(k=>
 <button key={k} aria-pressed={focus===k} onClick={()=>{setFocus(k);setAll(false);setTarget(null)}} style={{paddingLeft:k==='route_llm'?10:k==='range_to_hhmm'?44:25}}>
 <span>{k!=='route_llm'?'↳ ':''}{k}</span><small>{seen.includes(k)?'已执行':'未观测到'}</small></button>)}</div>
 <p>GitNexus 静态调用者　{node.callers.join('、')}<br/>本次执行 {lines.length} 个不同源码行，其中 {touched.length} 行为新增或替换。</p>
 <code>{node.file}</code>
 <div className="legend">● 执行过　＋ 版本改动　· 未观测到</div>
 <div className="listing">{visible.map(({text,n},i)=><React.Fragment key={n}>
 {i>0&&visible[i-1].n!==n-1&&<div>　…</div>}
 <div id={"src-"+n} style={target===n?{background:"#89500c",color:"white"}:{}} className={lines.includes(n)?node.changed.includes(n)?'both':'seen':''}><span>{n} {lines.includes(n)?'●':'·'}{node.changed.includes(n)?'＋':'　'}</span><code>{text||' '}</code></div></React.Fragment>)}</div>
 <button onClick={()=>setAll(!all)}>{all?'收起源码':'查看完整函数'}</button>
 {focus==='_merge_slots'&&<p>第 204 行{lines.includes(204)?'执行了规则覆盖':'未执行规则覆盖'}。对照 Q03 和 Q07，同一行既可能引入错误，也可能纠正错误。行号只能证明代码经过这里。</p>}
 </section></>
}

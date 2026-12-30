import {Runner} from './runner'
import React,{useState} from 'react'
import demo from './local-demo.json'

type Case={id:string,baseline:string|null,selected:boolean,result:string|null,audit:string|null,hits:[string,number][],error:string|null}
type Report={stages?:{name:string,seconds:number}[],schema:string,project:string,base:string,head:string,verified:boolean,fallback:string[],cases:Case[],ranking:typeof demo.ranking}
const example=demo as unknown as Report
function parse(text:string):Report{
 const report=JSON.parse(text)
 if(report?.schema!=='tracelens-local-1'||!Array.isArray(report.cases)||!report.cases.length||
   typeof report.project!=='string'||typeof report.verified!=='boolean'||typeof report.base!=='string'||typeof report.head!=='string'||
   !Array.isArray(report.fallback)||!report.fallback.every((s:unknown)=>typeof s==='string')||
   !Array.isArray(report.ranking)||!report.ranking.every((r:Report['ranking'][number])=>typeof r.file==='string'&&Number.isInteger(r.line)&&Number.isFinite(r.scores.Fusion))||
   !report.cases.every((c:Case)=>typeof c.id==='string'&&typeof c.selected==='boolean'&&[c.baseline,c.result,c.audit].every(v=>[null,'passed','failed'].includes(v))&&Array.isArray(c.hits)&&c.hits.every(([f,n])=>typeof f==='string'&&Number.isInteger(n))))throw Error()
 if(report.stages&&(!Array.isArray(report.stages)||!report.stages.every((s:any)=>typeof s.name==='string'&&Number.isFinite(s.seconds))))throw Error()
 return report
}
export function Workflow(){
 const [report,load]=useState<Report>(example),[error,fail]=useState(''),[only,filter]=useState(false)
 const [visible,show]=useState(true)
 const selected=report.cases.filter(c=>c.selected)
 const failed=selected.filter(c=>c.result==='failed')
 const missed=report.cases.filter(c=>!c.selected&&c.audit==='failed')
 const status=(s:string|null)=>s==='passed'?'通过':s==='failed'?'失败':'—'
 const regressions=report.cases.filter(c=>c.baseline==='passed'&&(c.audit??c.result)==='failed')
 const improved=report.cases.filter(c=>c.baseline==='failed'&&(c.audit??c.result)==='passed')
 const top=report.ranking[0]
 const shown=report.cases.filter(c=>!only||c.audit==='failed'||c.result==='failed')
 return <main className="bench hybrid real">
 <div className="toolbar"><h1>本地项目回归</h1><a href="#selection">推荐策略评测 ↗</a></div>
 <Runner clear={()=>show(false)} display={value=>{load(parse(JSON.stringify(value)));show(true);filter(false);fail('')}}/>
 <section className="benchBox">
 <div className="line"><h2>{!visible?'等待有效报告':(report===example?'示例预览 · ':'测试报告 · ')+report.project}{visible&&<> · {report.base.slice(0,8)} → {report.head.slice(0,8)}</>}</h2>
 <button onClick={()=>{show(true);load(example);fail('');filter(false)}}>恢复示例</button></div>
 <p>在已装好项目依赖与 pytest 的 Python 环境中运行。请只在可信仓库执行，脚本将运行两版提交中的测试。</p>
 <pre>python local_run.py "你的仓库目录" --base HEAD~1 --head HEAD --verify-all</pre>
 <label>打开 tracelens-run.json　<input type="file" accept=".json" onChange={async e=>{
 const file=e.target.files?.[0];if(!file)return
 try{if(file.size>8000000)throw Error();load(parse(await file.text()));show(true);fail('');filter(false)}
 catch{fail('请使用 local_run.py 生成的 JSON，文件上限 8 MB。')}
 e.target.value=''
 }}/></label>
 {error&&<p role="alert">{error}</p>}
 {visible&&<><div className="placements"><div>基准用例<b>{report.cases.filter(c=>c.baseline).length}</b></div><div>实际选测<b>{selected.length}</b></div><div>选测失败<b>{failed.length}</b></div><div>漏检失败<b>{report.verified?missed.length:'未复核'}</b></div></div>
 <div className="note"><b>新增失败 {regressions.length} 条 · 恢复 {improved.length} 条</b>
 {top&&<p>建议先检查 {top.file} 第 {top.line} 行 · 融合得分 {top.scores.Fusion.toFixed(3)}</p>}
 {regressions.slice(0,3).map(c=><code key={c.id}>{c.id} · {String(c.error||'失败')}</code>)}</div>
 <p>{report.fallback.length?'全量回退 · '+report.fallback.join('、'):'按基准版行覆盖选取，保留原先失败的用例。'} {report.verified?'已获得候选版全量结果。':'未选中的用例没有本轮结论。'}</p>
 {report.stages&&<div className="durations">{report.stages.map(s=><div key={s.name}><span>{s.name}</span><meter value={s.seconds} min={0} max={Math.max(.001,...report.stages!.map(v=>v.seconds))}/><b>{s.seconds.toFixed(3)} s</b></div>)}</div>}
 </>}</section>
 {visible&&<div className="benchGrid"><section className="benchBox"><h2>3.0 可疑行</h2>
 <p>{report.verified?'全量配对结果':'选测配对结果'} · 点击查看信号</p>
 {report.ranking.map(r=><details key={r.file+r.line}><summary>{r.file} · L{r.line}　{r.scores.Fusion.toFixed(3)}</summary>
 <p>{r.changed?'本次改动':'未改动'} · 文本 {Number(r.semantic).toFixed(3)} · 图 {Number(r.graph).toFixed(3)}</p></details>)}
 {!report.ranking.length&&<p>需要有执行行且同时有通过和失败的配对用例才能排序。</p>}</section>
 <section className="benchBox"><div className="line"><h2>测试明细</h2><button aria-pressed={only} onClick={()=>filter(!only)}>{only?'查看全部':'只看失败'}</button></div>
 {shown.map(c=><details key={c.id}><summary>{c.selected?'选中':'跳过'}　{c.id}　<strong style={{color:c.result==='failed'||c.audit==='failed'?'var(--red)':'var(--muted)'}}>{!c.selected&&c.audit==='failed'?'漏检':status(c.result)}</strong></summary>
 <p>基准 {status(c.baseline)} · 选测 {status(c.result)} · 全量 {status(c.audit)}　{String(c.error||'')}</p>
 <p>{c.hits.length?'覆盖基准变更行 '+c.hits.map(([p,n])=>p+':'+n).join('、'):!c.selected?'未进入选测':report.fallback.length?'全量回退':'基准失败'}</p></details>)}
 {!shown.length&&<p>未发现失败。</p>}</section></div>}</main>
}

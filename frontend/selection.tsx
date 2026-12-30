import React,{useState} from 'react'
import raw from '../benchmark/selection.json'
const names={all:'全量对照',static:'静态调用图',lines:'行覆盖',lineSafe:'行覆盖＋回退',functions:'函数覆盖',union:'三者并集',fallback:'并集＋回退'}
type Method=keyof typeof names
function rate(n:number,d:number){return d?(100*n/d).toFixed(1)+'%':'—'}
export function Selection(){
 const [history,set]=useState(false)
 const [method,pick]=useState<Method>('lines')
 const [id,focus]=useState('D02')
 const group=history?raw.base:raw.fix
 const selected=group.rows.find(r=>r.id===id)??group.rows[0]
 const tests=new Set<string>(selected.picks[method])
 const failed=new Set<string>(selected.failed)
 return <main className="bench real">
 <div className="toolbar"><h1>测试推荐评测</h1><a href="#graph">返回调用图 ↗</a></div>
 <section className="benchBox">
 <div className="filters"><button aria-pressed={!history} onClick={()=>{set(false);focus('D02')}}>模拟撤回补丁</button>
 <button aria-pressed={history} onClick={()=>{set(true);focus('J01')}}>历史窗口</button></div>
 <p>{history?'以故障版前 30 次提交为基准，只有 J01 出现新增失败。其余案例仅计入测试预算。':'从修复版出发，模拟撤回补丁。依据修复版覆盖和代码差异选测试，再用故障版的历史结果计分。'}</p>
 <div style={{overflowX:'auto'}}><table style={{minWidth:530}}><thead><tr><th>选择策略</th><th>选中测试</th><th>缩减率</th><th>检出故障</th><th>漏检率</th><th>覆盖失败</th></tr></thead>
 <tbody>{(Object.keys(names) as Method[]).map(m=>{
 const s=group.stats[m]
 return <tr key={m}><td><button aria-pressed={method===m} onClick={()=>pick(m)}>{names[m]}</button></td><td>{s.selected}/{s.total}</td><td>{rate(s.total-s.selected,s.total)}</td><td>{s.detected}/{s.eligible} · {rate(s.detected,s.eligible)}</td><td>{rate(s.eligible-s.detected,s.eligible)}</td><td>{s.caught}/{s.failures}</td></tr>
 })}</tbody></table></div>
 <p>回退指推荐为空时运行该案例全部目标测试。一项修复中选中至少一条新增失败就算检出。缩减率按目标测试条次计算，未测实际耗时。静态分析受可识别调用和索引上限影响。</p>
 </section>
 <div className="benchGrid"><section className="benchBox"><h2>{names[method]} · 26 条修复</h2>
 <div className="faults">{group.rows.map(r=>{
 const hit=r.failed.some(k=>r.picks[method].some(v=>v===k))
 return <button key={r.id} aria-pressed={r.id===id} onClick={()=>focus(r.id)}><span>{r.id}　{r.title}</span><b style={{color:!r.failed.length?'var(--muted)':hit?'var(--green)':'var(--red)'}}>{!r.failed.length?'无新增':hit?'检出':'漏检'}</b></button>
 })}</div></section>
 <section className="benchBox"><h2>{selected.id} · {selected.title}</h2><a href={'https://github.com/'+selected.project+'/commit/'+selected.fix} target="_blank" rel="noreferrer">{selected.project} ↗</a>
 <div className="note">选中 {tests.size} / {selected.tests.length}　·　覆盖新增失败 {selected.failed.filter(v=>tests.has(v)).length} / {failed.size}</div>
 {selected.id==='D02'&&!history&&<p>修复删除了 __ne__。撤回会新增该方法，基准中缺少相应的执行记录。选择“行覆盖＋回退”可以查看补跑成本。</p>}
 <details><summary>变更涉及的基准函数 · {selected.changed.length}</summary><pre>{selected.changed.join('\n')||'未找到对应函数'}</pre></details>
 <div style={{maxHeight:370,overflow:'auto'}}>{[...selected.tests].sort((a,b)=>Number(failed.has(b))-Number(failed.has(a))).map(t=><p key={t}><b>{tests.has(t)?'选中':'跳过'}</b>　{failed.has(t)&&<strong style={{color:'var(--red)'}}>新增失败　</strong>}<code>{t.replace('test_case.py::','')}</code></p>)}</div>
 </section></div></main>
}

import React,{useState} from 'react'
import raw from '../benchmark/semantic/results.json'

const methods=['Ochiai','Adaptive','Text','Graph','Fusion'] as const
type Method=typeof methods[number]
type Metrics=Record<Method,number[]>
type Position={lo:number,hi:number,metrics:number[]}
type Point={file:string,line:number,gold:boolean,semantic:number,graph:number,changed:boolean,stack:number,coverage:number[],tokens:string[],owners:string[],calls:string[],scores:Record<Method,number>}
type Row={id:string,project:string,title:string,fix:string,bug:string,test:string,package:string,results?:Record<Method,Position>,points?:Point[],labels?:[string,number][],edges?:[string,string,number][],reason:string,total:number,fail:number,candidates?:number,query?:string[]}
const data=raw as unknown as {rows:Row[],summary:Record<string,Metrics>,projects:Record<string,Metrics>}
const names=['Ochiai','2.0 基准','加文本','加调用图','3.0 融合']
const pos=(r:Position)=>r.lo===0?'未覆盖':r.lo===r.hi?String(r.lo):r.lo+'–'+r.hi
const scopes:Record<string,string>={all:'全部 · 提交等权',project:'全部 · 项目等权',single:'仅单行标签',edges:'有调用边',excluded:'未计分'}
const score=(v:number,i:number)=>i===2?v.toFixed(4):(100*v).toFixed(2)+'%'
function symbol(q:string){return q.split(':').slice(2).join(':')}
function traceLink(row:Row,p:Point){
 const file=(row.package.startsWith('src/')?'src/':'')+p.file
 return 'https://github.com/'+row.project+'/blob/'+row.bug+'/'+file+'#L'+p.line
}

function EvidencePanel({item:r,sort}:{item:Row,sort:Method}){
 const [selection,pick]=useState(0)
 const points=[...r.points||[]].sort((a,b)=>b.scores[sort]-a.scores[sort]||a.line-b.line)
 const p=points[selection]||points[0]
 const edges=(r.edges||[]).filter(([u,v])=>p.owners.includes(u)||p.owners.includes(v))
 const url='https://github.com/'+r.project
 return <section className="benchBox">
 <div className="line"><h2>{r.id} · {r.title}</h2><a target="_blank" rel="noreferrer" href={url+'/commit/'+r.fix}>{r.project} ↗</a></div>
 <p>故障版 {r.fail} / {r.total} 条测试失败　<a target="_blank" rel="noreferrer" href={url+'/blob/'+r.fix+'/'+r.test}>上游测试 ↗</a></p>
 {r.reason?<div className="note">{r.reason}</div>:r.results&&p&&<>
 <div className="placements">{methods.map((k,i)=><div key={k}>{names[i]}<b>{pos(r.results![k])}</b></div>)}</div>
 <p>数字为首个修复位置的排名区间。蓝色标记所选行，★ 标记真实补丁触及的行。下表是各算法前五名与命中补丁行的并集。</p>
 <div className="choices"><div><span>文件与行号</span><span>文本</span><span>图</span><span>排序分</span></div>
 {points.map((point,i)=><button key={point.file+point.line} aria-pressed={selection===i} onClick={()=>pick(i)}>
 <span>{point.gold?'★ ':''}{point.file.split('/').at(-1)}:{point.line}</span>
 <span>{point.semantic.toFixed(2)}</span><span>{point.graph.toFixed(2)}</span><b>{point.scores[sort].toFixed(3)}</b></button>)}</div>
 <div className="note"><a href={traceLink(r,p)} target="_blank" rel="noreferrer">{p.file}:{p.line} ↗</a>
 <p>执行该行的用例：失败 {p.coverage[0]}，通过 {p.coverage[1]}。{p.changed?'历史窗口中有改动。':'历史窗口中无改动。'}</p>
 <code>3.0 ≈ {p.scores.Adaptive.toFixed(4)} × (1 + 0.30 × {p.semantic.toFixed(3)} + 0.25 × {p.graph.toFixed(3)}) = {p.scores.Fusion.toFixed(4)}</code></div>
 <p>本行直接匹配的词：{p.tokens.join(' · ')||'无'}。文本分还考虑所属函数名。异常栈出现 {p.stack} 次。</p>
 <div className="flow"><small>所属函数</small><b>{p.owners.map(symbol).join(' / ')}</b><span>→</span>
 <div><small>该行直接调用</small><b>{p.calls.map(symbol).join(' / ')||'没有观测到'}</b></div></div>
 <details><summary>检查失败文本与调用边 · {edges.length} 条相邻边</summary><p>输入词集合：{r.query?.join(' · ')||'无'}</p>{edges.map(([a,b,n],i)=><div key={i}><code>{symbol(a)} → {symbol(b)}</code>　{n} 条失败测试</div>)}</details>
 </>}
 </section>
}

export function Semantic(){
 const [practice,start]=useState(location.hash==='#practice')
 React.useEffect(()=>{
  const sync=()=>start(location.hash==='#practice')
  window.addEventListener('hashchange',sync);return ()=>window.removeEventListener('hashchange',sync)
 },[])
 const mode=(active:boolean)=>{location.hash=active?'practice':'semantic';start(active)}
 const [scope,setScope]=useState('all'),[key,pick]=useState('J01'),[sort,select]=useState<Method>('Fusion')
 const rows=data.rows.filter(r=>scope==='excluded'?r.reason:!r.reason&&(scope==='all'||scope==='project'||scope===r.project||scope==='single'&&r.labels?.length===1||scope==='edges'&&r.edges?.length))
 const item=rows.find(r=>r.id===key)||rows[0]
 const values=data.summary[scope]||data.projects[scope]
 const delta=rows.map(r=>r.results?r.results.Fusion.metrics[2]-r.results.Adaptive.metrics[2]:0)
 const better=delta.filter(x=>x>1e-10).length,worse=delta.filter(x=>x< -1e-10).length
 if(practice)return <Practice leave={()=>mode(false)}/>
 return <main className="bench hybrid semantic">
 <div className="toolbar"><h1>文本与调用图</h1><small>3.0 · 跨项目验证</small><button className="primary" onClick={()=>mode(true)}>练习定位 · 4 题</button>{location.protocol!=='file:'&&<a href="#real">开发集来源 ↗</a>}</div>
 <section className="benchBox">
 <div className="line"><h2>独立验证 · {rows.length} 条</h2><select aria-label="独立验证范围" value={scope} onChange={e=>{setScope(e.target.value);pick('')}}>{Object.entries(scopes).map(([k,v])=><option key={k} value={k}>{v}</option>)}{Object.keys(data.projects).map(k=><option key={k}>{k}</option>)}</select></div>
 {values?<><p>融合版相对 2.0　<b>改善 {better}</b>　退步 {worse}　不变 {rows.length-better-worse}　·　MRR 变化 {(values.Fusion[2]-values.Adaptive[2]).toFixed(4)}。点击算法行切换下方排序。</p>
 <div className="metrics"><div>方法</div><div>Top-1</div><div>Top-3</div><div>MRR</div></div>
 {methods.map((m,i)=><button className="metrics" key={m} aria-pressed={sort===m} onClick={()=>select(m)}>
 <b>{names[i]}</b>{values[m].map((v,j)=><span key={j}><span className="track"><i style={{width:v*100+'%',background:m==='Fusion'?'#118b70':'#6681ce'}}/></span>{score(v,j)}</span>)}</button>)}
 <details><summary>信号和评测口径</summary><p>固定 2.0 自适应分作为起点。文本采用失败测试词与源码标识符的 IDF 加权余弦，图采用真实函数边两轮传播、调用点和异常栈。它们是定位线索，不是错误概率。没有使用修复补丁给候选行加权。</p>
 <p>开发集 4 库，留出集另选 5 库。修复前的目标测试失败、修复后通过才能入选。每条提交以第一个命中的补丁行为准，并列名次取期望。项目等权先按库求均值，再平均。</p></details></>:<p>这些修复无法按冻结规则计分，仍保留上游链接。</p>}
 <details><summary>稳健性检查 · 全部 26 条</summary>
 <p>去掉任何一个仓库后，融合版相对 2.0 的 MRR 提升仍在 0.0767 至 0.1278 之间。按五个仓库做双侧符号置换，p = 0.125，证据不足以认定普遍提升。</p>
 <p>保持其他信号不变时，去掉调用边的 MRR 为 0.4965，去掉异常栈为 0.4622，完整模型为 0.5189。只有 11 条单行标签时，文本版的 MRR 高于融合版。</p></details>
 </section>
 <div className="benchGrid"><section className="benchBox"><div className="line"><h2>修复案例</h2><small>2.0 → 3.0</small></div><div className="faults">{rows.map(x=><button key={x.id} aria-pressed={item.id===x.id} onClick={()=>pick(x.id)}>
 <span>{x.id}　{x.title}</span><small>{x.results?pos(x.results.Adaptive)+' → '+pos(x.results.Fusion):'未计分'}</small></button>)}</div></section>
 <EvidencePanel item={item} sort={sort} key={item.id+sort}/></div>
 <footer>本页读取冻结实验快照。测试名和断言来自上游修复测试，结果反映离线回放能力，不能推断生产环境效果。</footer></main>
}
type Lesson={id:string,prompt:string,why:string}
const lessons:Lesson[]=[
 {id:'P04',prompt:'判断某个值是不是 NaN 时出错了。哪些名字能把问题指向更具体的函数？',why:'三个位置的旧分数相同。第 1408 行位于 is_nan，行里出现 number。它同时匹配了失败测试的词和函数名。第 1488 行也匹配 number，只有这一个词还不够。'},
 {id:'J01',prompt:'字符串大小比较失败。下面几个位置原来并列。请比较它们在失败路径中实际调用了谁。',why:'第 145 行调用了 _is_actual_number，这条边比通用的 visit 更能区分失败路径。这个位置的文本分为零，提升来自结构。'},
 {id:'D05',prompt:'午夜 24:00 的处理出错。一个生成器获得较多调用图加分，它一定是开发者修复的位置吗？',why:'第 369 行与 371 行都有 5 次失败和 0 次通过。前者额外调用生成器，获得更高分，补丁却落在第 371 行。高分是调查顺序，不是裁决。'},
 {id:'D06',prompt:'解析含月份、年份和日期的文本时出错。候选集仅含失败测试经过的行。如果程序根本没走进正确分支会怎样？',why:'这次上游修复的旧侧位置都不在失败执行行内。所有方法都未命中。改进方向是纳入控制依赖或未执行的邻近分支，而非继续给已有候选加分。'}
]
function Practice({leave}:{leave:()=>void}){
 const [q,step]=useState(0),[signal,change]=useState<Method>('Adaptive')
 const [answers,record]=useState<Record<string,string>>({})
 const lesson=lessons[q],r=data.rows.find(x=>x.id===lesson.id)!
 const points=[...r.points!].sort((a,b)=>b.scores.Fusion-a.scores.Fusion||a.line-b.line).slice(0,3).sort((a,b)=>a.line-b.line)
 const key=(p:Point)=>p.file+':'+p.line
 const fault=points.find(p=>p.gold),goal=fault?key(fault):'none'
 const answer=answers[r.id],done=Boolean(answer)
 const pick=(value:string)=>{if(!done)record({...answers,[r.id]:value})}
 return <main className="bench hybrid semantic practice">
 <div className="toolbar"><h1>故障定位练习</h1><small>第 {q+1} / {lessons.length} 题</small><button onClick={leave}>返回实验报告</button></div>
 <section className="benchBox"><div className="line"><h2>{r.project} · {r.title}</h2><small>已作答 {Object.keys(answers).length} / 4</small></div>
 <p>{lesson.prompt}</p>
 <div className="note">从融合分最高的三个位置中选一条被修复补丁触及的行。候选按行号排列。可先切换证据，再点下方答案。</div>
 <div className="filters">{(['Adaptive','Text','Graph','Fusion'] as Method[]).map((m,i)=><button key={m} aria-pressed={signal===m} onClick={()=>change(m)}>{['看 2.0 基准','加文本','加调用图','看融合结果'][i]}</button>)}</div>
 <div className="samples">{points.map(p=><div key={key(p)} className="note">
 <b>{p.file.split('/').at(-1)}:{p.line}</b><code>{symbol(p.owners[0])}</code>
 <p>覆盖　失败 {p.coverage[0]} / 通过 {p.coverage[1]}</p>
 {['Text','Fusion'].includes(signal)&&<p>文本 {p.semantic.toFixed(3)} · 行匹配词 {p.tokens.join('、')||'无'}</p>}
 {['Graph','Fusion'].includes(signal)&&<p>图与栈 {p.graph.toFixed(3)} · 调用 {p.calls.map(symbol).join('、')||'无'}</p>}
 <div className="track"><i style={{width:100*p.scores[signal]/Math.max(...points.map(v=>v.scores[signal]))+'%',background:'#5274ec'}}/></div>
 <p>当前得分 {p.scores[signal].toFixed(4)}</p>
 <button aria-pressed={answer===key(p)} disabled={done} onClick={()=>pick(key(p))}>{done&&p.gold?'✓ 补丁位置':'选择 L'+p.line}</button></div>)}</div>
 <button aria-pressed={answer==='none'} onClick={()=>pick('none')} disabled={done}>三行均未触及</button>
 <p>失败文本词集合：{r.query?.join(' · ')}</p>
 {done&&<div className="note" aria-live="polite"><b>{answer===goal?'命中':'未命中'} · {goal==='none'?'三个位置都不在补丁中':goal}</b><p>{lesson.why}</p>
 <a href={'https://github.com/'+r.project+'/commit/'+r.fix} target="_blank" rel="noreferrer">核对上游修复 ↗</a></div>}
 <div className="line"><button onClick={()=>{step(q-1);change('Adaptive')}} disabled={q===0}>上一题</button>
 {q<3?<button className="primary" disabled={!done} onClick={()=>{step(q+1);change('Adaptive')}}>下一题</button>:<button className="primary" onClick={()=>{record({});step(0);change('Adaptive')}}>重新练习</button>}</div>
 </section><footer>本地教学演示 · 选题来自已经完成评测的案例，练习不会改变实验结果。</footer></main>
}

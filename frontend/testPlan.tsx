import React,{useState} from 'react'
import {recommend,type Edge,type TestCase} from './impact'

type Props={
 target:string,edges:Edge[],cases?:TestCase[],dynamic:boolean,
 labels:Map<string,{name:string}>,sha:string
}
export function TestPlan({target,edges,cases,dynamic,labels,sha}:Props){
 const [copied,status]=useState('')
 if(!cases)return <p>此快照早于测试索引功能。重新导入同一提交即可生成推荐。</p>
 const rows=recommend(target,edges,cases,dynamic)
 const safe=rows.every(r=>/^[a-zA-Z0-9_][a-zA-Z0-9_./-]*\.py(?:::[a-zA-Z_][a-zA-Z0-9_]*)+$/.test(r.name))
 const command='python -m pytest -q '+rows.map(r=>r.name).join(' ')
 async function copy(){
  try{await navigator.clipboard.writeText(command);status('已复制')}
  catch{status('请手动复制下方命令')}
 }
 return <section className="benchBox testPlan">
 {!dynamic&&<p>历史补丁撤回实验中，静态策略仅检出 1 / 26 个案例。<a href="#selection">查看覆盖率策略与漏检原因</a></p>}
 <div className="line"><h2>推荐重跑 · {labels.get(target)?.name}</h2><small>{rows.length} / {cases.length} 个测试{dynamic?'':'定义'}</small></div>
 <p>{dynamic?'根据故障版逐条执行记录筛选。请在包含修复测试的提交上重跑。':'按静态路径长度排序。动态调用、夹具和未解析的导入可能遗漏，发布前请运行完整测试套件。'}　版本 {sha.slice(0,10)}</p>
 {!rows.length?<p>当前索引没有匹配测试，建议检查上游入口与完整测试集。</p>:<>
 <div className="testRows">{rows.map(r=><div key={r.name}>
 <b>{dynamic?(r.status==='failed'?'曾失败':'曾通过'):r.path.length===1?'直接引用':'间接引用'}</b>
 <code>{r.name}</code>
 <small>{dynamic?'执行过　':'调用路径　'}{r.path.map(id=>labels.get(id)?.name||id).join(' → ')}</small>
 </div>)}</div>
 {safe&&command.length<7500?<><button onClick={copy}>复制 pytest 命令</button> <small aria-live="polite">{copied}</small><pre>{command}</pre></>:<p>请按上方测试名称分批选择。</p>}
 </>}
 </section>
}

import React from 'react'
import data from '../benchmark/semantic/results.json'

const paths=[
 ['01','运费回归','99 元的订单为什么多收了 8 元？从一行比较符开始，跟到错误的返回值。','#shipping','查看源码差异'],
 ['02','跨项目评测','在 5 个独立仓库里检查 3.0 的排名。打开 J01 看改善，D05 看退步。','#semantic','查看评测证据'],
 ['03','定位练习','先隐藏修复位置，自选文本或调用图证据，再和开发者提交的补丁核对。','#practice','开始 4 道练习']
]
export function Overview(){
 const m=data.summary.all
 return <main className="overview"><section className="intro">
 <div><small>TRACELENS　/　3.0</small><h1>从一次失败<br/>找到值得检查的代码</h1>
 <p>对比两版 Python 函数，沿调用链检查参数和分支，再用测试确认修复。</p>
 <a className="launch" href="#shipping">打开回归工作台　→</a><a href="#academic">查看教务示例</a></div>
 <div className="example"><div>订单金额 <b>¥ 99.00</b><span>运费多收 ¥ 8.00</span></div>
 <code>def fee(amount):</code><code className="minus">−　if amount &gt;= 9900:</code><code className="plus">＋　if amount &gt; 9900:</code><code>　　　 return 0</code><code>　　return 800</code>
 <small>基准 0 分　→　候选 800 分</small></div></section>
 <div className="tour">{paths.map(([n,h,t,url,go])=><a key={n} href={url}><small>{n}</small><h2>{h}</h2><p>{t}</p><b>{go} ↗</b></a>)}</div>
 <section className="overviewStats"><div className="line"><h2>独立验证 · 26 个可计分修复</h2><a href="#semantic">方法与局限 →</a></div>
 <div className="metricGrid">{['Top-1','Top-3','MRR'].map((k,i)=>{
 const fmt=(v:number)=>i===2?v.toFixed(4):(v*100).toFixed(2)+'%'
 return <div key={k}><small>{k}　2.0 → 3.0</small><div>{fmt(m.Adaptive[i])} → <strong>{fmt(m.Fusion[i])}</strong></div></div>
 })}</div><p>按修复提交等权。13 例改善、7 例退步、6 例持平。数据来自历史测试回放。</p></section>
 <footer><a href="/docs">API 文档 ↗</a><a href="/README.md">使用说明 ↗</a></footer></main>
}

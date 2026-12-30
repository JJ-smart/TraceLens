import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {adjust,rank,regressionWeight} from './rank.ts'
const load=name=>JSON.parse(readFileSync(new URL('../benchmark/'+name+'.json',import.meta.url)))
test('自适应权重边界',()=>{
 assert.equal(regressionWeight(0,0),0)
 assert.equal(regressionWeight(1,4),0.0875)
 assert.throws(()=>regressionWeight(5,4))
})
test('80 组自适应分数与 Python 对齐',()=>{
 const traces=load('adaptive_traces')
 for(const c of load('adaptive').cases){
  const inputs=traces[c.id].map((t,i)=>({id:String(i),pass:t.ok,source:{file:'f.py',function:'f',start:1,lines:c.code,executed:t.lines}}))
  const fails=traces[c.id].filter(t=>!t.ok)
  const w=regressionWeight(fails.filter(t=>t.old[c.group]===t.expected).length,fails.length)
  const diff=new Set(c.changed.map(n=>JSON.stringify(['f.py','f',n])))
  const scores=adjust(rank(inputs).rows,diff,true,w)
  assert.equal(scores.length,Object.keys(c.scores).length)
  for(const r of scores)assert.ok(Math.abs(r.score-c.scores[r.line][2])<1e-10)
 }
})

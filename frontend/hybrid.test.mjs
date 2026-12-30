import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {adjust,rank} from './rank.ts'
const load=name=>JSON.parse(readFileSync(new URL('../benchmark/'+name+'.json',import.meta.url)))
test('工作台与 Python 混合得分逐行一致',()=>{
 const traces=load('hybrid_traces')
 for(const c of load('hybrid').cases){
  const baseline=rank(traces[c.id].map((t,i)=>({id:String(i),pass:t.ok,source:{file:'f.py',function:'f',start:1,lines:c.code,executed:t.lines}})))
  const diff=new Set(c.changed.map(n=>JSON.stringify(['f.py','f',n])))
  const scores=adjust(baseline.rows,diff,true)
  assert.equal(scores.length,Object.keys(c.scores).length)
  for(const r of scores)assert.ok(Math.abs(r.score-c.scores[r.line][1])<1e-10)
 }
})

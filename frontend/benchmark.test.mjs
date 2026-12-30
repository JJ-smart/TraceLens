import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {rank} from './rank.ts'
const load=file=>JSON.parse(readFileSync(new URL('../benchmark/'+file+'.json',import.meta.url)))
test('24 个独立故障的工作台 Ochiai 分数与 Python 评测一致',()=>{
 const raw=load('traces')
 for(const c of load('results').cases){
  const inputs=raw[c.id].map((t,i)=>({id:String(i),pass:t.ok,source:{file:'fixture.py',function:c.id,start:1,lines:c.code,executed:t.lines}}))
  const {rows}=rank(inputs)
  const gold=rows.find(r=>r.line===c.fault).score
  const near=rows.filter(r=>Math.abs(r.score-gold)<1e-10)
  const above=rows.filter(r=>r.score>gold+1e-10)
  const r=c.ranks.Ochiai
  assert.deepEqual([r.lo,r.hi],[above.length+1,above.length+near.length])
  assert.equal(r.order.length,rows.length)
  for(const [line,score] of r.order)assert.ok(Math.abs(rows.find(x=>x.line===line).score-score)<1e-6)
 }
})


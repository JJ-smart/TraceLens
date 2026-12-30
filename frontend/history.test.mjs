import test from 'node:test'
import assert from 'node:assert/strict'
import {compareRuns} from './history.ts'
const job=(id,cases)=>({id,project:'shop',report:{cases}})
test('结果按编号对齐，优先全量，跳过和缺失均为未知',()=>{
 const a=job('a',[{id:'f',result:'failed'},{id:'p',result:'passed'},{id:'gone',result:'passed'}])
 const b=job('b',[{id:'p',result:null,audit:'failed'},{id:'f',result:'passed'},{id:'new',result:null}])
 assert.deepEqual(compareRuns(a,b).map(r=>r.label),['恢复通过','新增失败','未对齐','未对齐'])
})
test('阻止比较相同任务、不同项目和未完成任务',()=>{
 const a=job('a',[])
 for(const other of [a,{...job('b',[]),project:'another'},{id:'c',project:'shop'}]){
  assert.throws(()=>compareRuns(a,other))
 }
})

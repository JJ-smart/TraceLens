import {test} from 'node:test'
import assert from 'node:assert/strict'
import {upstream} from './impact.ts'
test('环、递归和重复调用去重',()=>{
 assert.deepEqual(upstream('a',[['a','a'],['b','a'],['b','a'],['a','b']]),[{id:'b',path:['b','a']}])
})
test('多条路径优先最短，忽略下游',()=>{
 const rows=upstream('x',[['x','y'],['a','x'],['b','a'],['z','b'],['z','a']])
 assert.deepEqual(rows.map(r=>r.path),[['a','x'],['b','a','x'],['z','a','x']])
})
test('超过12个邻居仍完整遍历',()=>{
 assert.equal(upstream('x',Array.from({length:21},(_,i)=>[String(i),'x'])).length,21)
 assert.deepEqual(upstream('x',[]),[])
})
import {recommend} from './impact.ts'
test('实际覆盖与静态关联分开，重复路径保留最短路径',()=>{
 const cases=[{name:'one',hits:['a','b']},{name:'two',hits:['x']},{name:'none',hits:[]}]
 const edges=[['a','b'],['b','x'],['x','a']]
 assert.deepEqual(recommend('x',edges,cases,false).map(r=>r.path),[['x'],['b','x']])
 assert.deepEqual(recommend('x',edges,cases,true).map(r=>r.name),['two'])
})

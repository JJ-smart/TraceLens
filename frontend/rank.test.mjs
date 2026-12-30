import {rank} from './rank.ts'
import {strict as assert} from 'node:assert'
import {readFileSync} from 'node:fs'
import test from 'node:test'
const items=JSON.parse(readFileSync(new URL('../shipping-tree.json',import.meta.url))).cases.map(c=>({id:c.id,source:c.candidate.source,pass:c.candidate.args.fee===c.expected.args.fee}))
test('运费判分与顺序',()=>{
 const {rows}=rank(items)
 assert.equal(rows[0].text,'return 800')
 assert.equal(rows[0].score,1/Math.sqrt(2))
 assert.equal(rows.find(r=>r.text.includes('amount >')).score,1/Math.sqrt(3))
})
test('同一用例重复调用不加权',()=>{
 const copy=structuredClone(items)
 copy[1].source.children.push(copy[1].source.children[0])
 assert.deepEqual(rank(copy),rank(items))
})
test('没有对照组时不排名',()=>{
 for(const pass of [true,false])assert.equal(rank(items.map(i=>({...i,pass}))).rows.length,0)
})
test('缺少源码时不排名',()=>assert.equal(rank([...items,{id:'unknown',pass:true}]).rows.length,0))
test('混合版本时不排名',()=>{
 const copy=structuredClone(items)
 copy[1].source.lines[0]='changed'
 assert.match(rank(copy).message,/不同源码/)
})

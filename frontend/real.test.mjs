import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {rank} from './rank.ts'
const data=name=>JSON.parse(readFileSync(new URL('../benchmark/real/'+name+'.json',import.meta.url)))
test('真实故障工作台独立复核所有 Ochiai 名次和期望值',()=>{
 const observed=data('traces')
 for(const c of data('results').rows.filter(c=>!c.reason)){
   const limit=Math.max(...Object.values(observed[c.id].bug).flatMap(test=>test.hits.map(hit=>hit[1])))
   const placeholders=Array(limit).fill('')
   const batch=Object.entries(observed[c.id].bug).map(([id,t])=>{
     const files=new Map()
     for(const [path,line] of t.hits){
       if(!files.has(path))files.set(path,{file:path,function:'module',start:1,lines:placeholders,executed:[]})
       files.get(path).executed.push(line)
     }
     return {id,pass:t.status==='passed',source:{file:'root',function:'root',start:1,executed:[],lines:[],children:[...files.values()]}}
   })
   const rows=rank(batch).rows
   const marked=r=>c.labels.some(([file,line])=>r.file===file&&r.line===line)
   const best=rows.find(marked)
   assert.ok(best)
   const ties=rows.filter(r=>Math.abs(r.score-best.score)<1e-11)
   const start=rows.filter(r=>r.score-best.score>1e-11).length+1
   const m=ties.filter(marked).length
   let remaining=1
   const scores=[0,0,0]
   for(let i=0;i<=ties.length-m;i++){
     const p=remaining*m/(ties.length-i)
     remaining-=p
     if(start+i===1)scores[0]+=p
     if(start+i<=3)scores[1]+=p
     scores[2]+=p/(start+i)
   }
   scores.forEach((v,i)=>assert.ok(Math.abs(v-c.results.Ochiai.metrics[i])<1e-10,c.id))
 }
})


export type TestResult = {
 id:string
 result:string|null
 audit:string|null
 baseline:string|null
 selected:boolean
 error?:string
}
export type RunReport = {
 verified:boolean
 cases:TestResult[]
 stages?:{name:string,seconds:number}[]
 ranking:{file:string,line:number,scores:{Fusion:number},changed:boolean}[]
}
export type RecordInfo = {
 id:string
 project:string
 name:string
 started:string
 status:string
 elapsed?:number
 head:string
 base:string
 report?:RunReport
}
export function outcome(row?:TestResult){
 return row?.audit ?? row?.result ?? null
}
export function compareRuns(a:RecordInfo,b:RecordInfo){
 if(!a.report||!b.report||a.project!==b.project||a.id===b.id)
   throw Error('请选择同一项目的两条不同已完成记录')
 const before=new Map(a.report.cases.map(row=>[row.id,row]))
 const after=new Map(b.report.cases.map(row=>[row.id,row]))
 return [...new Set([...before.keys(),...after.keys()])].map(id=>{
   const left=outcome(before.get(id)),right=outcome(after.get(id))
   let label='未对齐'
   if(left&&right){
     if(left===right)label=right==='passed'?'持续通过':'持续失败'
     else label=right==='failed'?'新增失败':'恢复通过'
   }
   return {id,left,right,label}
 })
}

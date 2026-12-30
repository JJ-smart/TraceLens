import type {Snapshot} from './callDiff'
type NodePair={a?:Snapshot,b?:Snapshot,depth:number}
type Line={a?:number,b?:number,changed:boolean}

// 逐行最长公共子序列，避免插入一行后把后面的所有行都标成改动。
export function align(x:string[],y:string[]):Line[]{
 const dp=Array.from({length:x.length+1},()=>new Uint16Array(y.length+1))
 for(let i=x.length-1;i>=0;i--)for(let j=y.length-1;j>=0;j--)
  dp[i][j]=x[i]===y[j]?1+dp[i+1][j+1]:Math.max(dp[i+1][j],dp[i][j+1])
 let i=0,j=0
 const out:Line[]=[]
 while(i<x.length||j<y.length){
  const u=i,v=j
  while(i<x.length||j<y.length){
   if(i<x.length&&j<y.length&&x[i]===y[j])break
   if(j===y.length||(i<x.length&&dp[i+1][j]>=dp[i][j+1]))i++;else j++
  }
  for(let k=0;k<Math.max(i-u,j-v);k++)out.push({a:u+k<i?u+k:undefined,b:v+k<j?v+k:undefined,changed:true})
  if(i<x.length&&j<y.length)out.push({a:i++,b:j++,changed:false})
 }
 return out
}

export function flatten(a?:Snapshot,b?:Snapshot,depth=0):NodePair[]{
 const out:NodePair[]=[{a,b,depth}]
 const left=a?.children||[],right=b?.children||[]
 const key=(s:Snapshot)=>s.file+'::'+s.function
 for(const row of align(left.map(key),right.map(key))){
  const l=row.a===undefined?undefined:left[row.a],r=row.b===undefined?undefined:right[row.b]
  if(l&&r&&key(l)!==key(r))out.push(...flatten(l,undefined,depth+1),...flatten(undefined,r,depth+1))
  else out.push(...flatten(l,r,depth+1))
 }
 return out
}

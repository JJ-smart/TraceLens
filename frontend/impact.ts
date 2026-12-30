export type Edge = [string, string]
export type Impact = {id: string, path: string[]}

// 反向遍历。首次到达时的路径最短，路径按实际调用顺序展示。
export function upstream(target: string, edges: Edge[]): Impact[] {
  const callers = new Map<string, Set<string>>()
  for (const [caller, callee] of edges) {
    if (!callers.has(callee)) callers.set(callee, new Set())
    callers.get(callee)!.add(caller)
  }
  const visited = new Set([target])
  const queue = [{id: target, path: [target]}]
  for (let i = 0; i < queue.length; i++) {
    const current = queue[i]
    for (const id of Array.from(callers.get(current.id) ?? []).sort()) {
      if (visited.has(id)) continue
      visited.add(id)
      queue.push({id, path: [id, ...current.path]})
    }
  }
  return queue.slice(1)
}

export type TestCase = {name:string,hits:string[],status?:string}
export function recommend(target:string, edges:Edge[], cases:TestCase[], dynamic:boolean){
  const paths = new Map<string,string[]>([[target,[target]]])
  if(!dynamic){
    for(const entry of upstream(target,edges)) paths.set(entry.id,entry.path)
  }
  const picks = new Map<string,{name:string,path:string[],status?:string}>()
  for(const test of cases){
    for(const hit of test.hits){
      const path=paths.get(hit)
      const old=picks.get(test.name)
      if(path && (!old || path.length<old.path.length)){
        picks.set(test.name,{name:test.name,path,status:test.status})
      }
    }
  }
  return Array.from(picks.values()).sort((a,b)=>a.path.length-b.path.length||a.name.localeCompare(b.name))
}

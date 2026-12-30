import {build} from 'esbuild'
import {readFileSync,writeFileSync} from 'node:fs'
const result=await build({entryPoints:['offline.tsx'],bundle:true,minify:true,write:false,jsx:'automatic'})
const page=readFileSync('shell.html','utf8').replace('回归分析','3.0 独立验证').replace('</style>',()=>readFileSync('benchmark.css','utf8')+'</style>').replace('__APP__',()=>result.outputFiles[0].text.replaceAll('</script','<\\/script'))
writeFileSync('../benchmark/semantic/report.html',page)

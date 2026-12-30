import { build } from 'esbuild'
import {readFileSync,writeFileSync} from 'node:fs'
const result=await build({entryPoints:['app.tsx'],bundle:true,minify:true,write:false,jsx:'automatic'})
const html=readFileSync('shell.html','utf8').replace('</style>',()=>readFileSync('benchmark.css','utf8')+'</style>').replace('__APP__',()=>result.outputFiles[0].text.replaceAll('</script','<\\/script'))
writeFileSync('../runs.html',html)


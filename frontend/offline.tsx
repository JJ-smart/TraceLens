import React from 'react'
import {createRoot} from 'react-dom/client'
import {Semantic} from './semantic'
function Offline(){
 const [dark,switchTheme]=React.useState(false)
 React.useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light'},[dark])
 return <><header><div className="brand">◈ TraceLens　<small>3.0 · 本地快照</small></div><button onClick={()=>switchTheme(!dark)}>{dark?'浅色':'深色'}</button></header><Semantic/></>
}
createRoot(document.getElementById('app')!).render(<Offline/>)

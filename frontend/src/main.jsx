import React, {useEffect, useState, useRef} from 'react'
import {createRoot} from 'react-dom/client'
import {CheckCircle2, ChevronRight, CircleAlert, ClipboardList, Clock3,
  Construction, Droplets, LayoutGrid, Lightbulb, LogIn, Map as MapIcon, MapPin,
  Menu, Moon, Plus, Search, Sun, ThumbsUp, Trash2, Waves, X} from 'lucide-react'
import {categories, stages} from './scenario.mjs'
import {api, changeReport, demo, getBoard, merge, stored, save, reset, sessionUser, ref} from './data'
import Skyline from './Skyline'
import {ReportForm, SignIn, Rewards, IssueDetail, Staff, Insights} from './Pages'
import './styles.css'

const MapBoard = React.lazy(()=>import('./MapBoard'))
class MapFallback extends React.Component {
  state={failed:false}
  static getDerivedStateFromError(){return {failed:true}}
  render(){return this.state.failed?<div className="empty">Map unavailable. <a className="outline" href="/">Show reports</a></div>:this.props.children}
}
const icons = {Pothole:Construction, Garbage:Trash2, Streetlight:Lightbulb, Water:Droplets, Drainage:Waves, Safety:CircleAlert}
const pages = {'/':'Issue board','/map':'Map','/mission-control':'Mission control','/public-impact':'Public impact',
  '/report':'Report an issue','/rewards':'Rewards','/sign-in':'Sign in','/operations':'Operations'}
const headerLinks = ['/','/mission-control','/public-impact','/rewards']
const categoryPath = c=>c==='All'?'/':'/issues/'+c.toLowerCase()
function current(){return location.pathname+location.search}
function App(){
  const [url,setURL]=useState(current)
  const [items,setItems]=useState(null)
  const [user,setUser]=useState(undefined)
  const [error,setError]=useState('')
  const [reload,retry]=useState(0)
  const [dark,setDark]=useState(()=>stored('cf-dark',false))
  const [menu,setMenu]=useState(false)
  const [notice,notify]=useState('')
  const [pending,setPending]=useState(false)
  const [offline,setOffline]=useState(!navigator.onLine)
  const timer=useRef(null)
  function toast(msg){clearTimeout(timer.current);notify(msg);timer.current=setTimeout(()=>notify(''),3400)}
  const page = new URL(url,location.origin)
  const path = page.pathname.replace(/\/+$/,'')||'/'
  const map=path==='/map'
  const params=page.searchParams
  const category=categories.find(c=>categoryPath(c)===path || (map && c===params.get('category'))) || 'All'
  const board=path==='/'||map||category!=='All'
  const issueId=path.match(/^\/issues\/(\d+)$/)?.[1]
  const selected=items?.find(i=>String(i.id)===issueId)
  const title = pages[path]|| (selected?.title ?? (board?category+' reports':issueId?'Report':'Page unavailable'))
  useEffect(()=>{document.title=title+' | CivicFix'},[title])
  useEffect(()=>{
    function pop(){setURL(current());setMenu(false)}
    function network(){setOffline(!navigator.onLine)}
    function sync(){retry(v=>v+1)}
    function keyboard(e){if(e.key==='Escape')setMenu(false)}
    const events={popstate:pop,online:network,offline:network,storage:sync,keydown:keyboard}
    Object.entries(events).forEach(([name,fn])=>addEventListener(name,fn))
    return ()=>Object.entries(events).forEach(([name,fn])=>removeEventListener(name,fn))
  },[])
  useEffect(()=>{
    if('serviceWorker' in navigator && import.meta.env.PROD) navigator.serviceWorker.register('/sw.js').catch(()=>{})
  },[])
  useEffect(()=>{
    let live=true
    setError('')
    getBoard().then(list=>{if(live)setItems(list)}).catch(()=>{if(live)setError('The board could not load. Check your connection and try again.')})
    sessionUser().then(u=>{if(live)setUser(u)}).catch(()=>{if(live)setUser(null)})
    return ()=>{live=false}
  },[reload,offline])
  useEffect(()=>{
    if(!user)return
    const timeout=setTimeout(()=>setUser(null),Math.max(0,(stored('cf-session')?.expires??Date.now()+604800000)-Date.now()))
    return ()=>clearTimeout(timeout)
  },[user])
  function go(to,replace=false,stay=false){
    if(to!==current()){
      history[replace?'replaceState':'pushState']({from:replace?history.state?.from:current()},'',to)
      setURL(to)
    }
    setMenu(false)
    if(!stay){window.scrollTo(0,0); document.getElementById('main')?.focus({preventScroll:true})}
  }
  const link=(to,stay=false)=>({href:to,onClick:e=>{if(!e.metaKey&&!e.ctrlKey&&!e.shiftKey&&!e.altKey){e.preventDefault();go(to,false,stay)}}})
  function back(){
    if(history.state?.from && history.state.from!=='/sign-in' && history.state.from!=='/report') history.back()
    else go('/',true)
  }
  async function run(fn){
    if(pending)return
    setPending(true)
    try{await fn()}catch(e){toast(e.message||'Please try again.')}finally{setPending(false)}
  }
  function accept(row){setItems(merge(items,row))}
  function update(item,action,payload={},done){
    return run(async()=>{
      const row=await changeReport(item,action,payload,user)
      accept(row)
      done?.()
      toast(({confirm:'Confirmation recorded.',comments:'Update added.',transition:'Status updated.','field-verify':'Field visit recorded.'})[action])
    })
  }
  function signIn(u){
    if(demo) save('cf-session',{user:u,expires:Date.now()+604800000})
    setUser(u);go('/operations',true);toast('Welcome, '+u.name+'.')
  }
  async function logout(){
    if(!demo)await api('auth/logout',{})
    save('cf-session',null);setUser(null);go('/',true);toast('Signed out.')
  }
  const props={items:items||[],user,go,link,back,toast,pending,update,run,accept}
  const busy=!items||user===undefined
  const needsData=board||issueId||path==='/operations'||path==='/report'
  let content
  if(needsData&&error) content=<section className="empty" role="alert"><p>{error}</p><button className="solid" onClick={()=>retry(v=>v+1)}>Try again</button></section>
  else if(needsData&&busy) content=<div className="empty" role="status">Loading neighborhood…</div>
  else if(board)content=<Board {...props} {...{category,map,params}} />
  else if(selected)content=<IssueDetail key={selected.id} issue={selected} {...props}/>
  else if(path==='/report')content=<ReportForm {...props}/>
  else if(path==='/operations' && user)content=<Staff {...props} logout={()=>run(logout)}/>
  else if(path==='/sign-in'||path==='/operations')content=<SignIn {...props} signIn={signIn}/>
  else if(path==='/rewards')content=<Rewards {...props}/>
  else if(['/mission-control','/public-impact'].includes(path))content=<Insights key={path} mission={path==='/mission-control'} {...props}/>
  else content=<section className="empty"><h1>{issueId?'Report unavailable':'Page not found'}</h1><p>This link may belong to a different demo session.</p><a className="solid" {...link('/')}>Return to the board</a></section>
  return <div className={'app'+(dark?' dark':'')}>
    <a className="skip" href="#main">Skip to content</a>
    <header><div className="wrap headerInner">
      <a className="brand" {...link('/')} aria-label="CivicFix home"><img src="/favicon.svg" width="36" height="36" alt=""/><span>Civic<b>Fix</b></span></a>
      <nav id="navigation" className={menu?'expanded':''}>{headerLinks.map(p=><a key={p} {...link(p)} aria-current={(p==='/'?board||issueId:p===path)?'page':undefined}>{pages[p]}</a>)}
        {user&&<button onClick={()=>run(logout)}>Sign out</button>}</nav>
      <div className="actions"><button className="icon" aria-label="Toggle theme" title={dark?'Light mode':'Dark mode'} onClick={()=>{setDark(!dark);save('cf-dark',!dark)}}>{dark?<Sun/>:<Moon/>}</button>
        <a className="outline" {...link(user?'/operations':'/sign-in')}><LogIn/>{user?'Operations':'Sign in'}</a>
        <button className="icon hamburger" title="Menu" aria-label="Menu" aria-expanded={menu} aria-controls="navigation" onClick={()=>setMenu(!menu)}>{menu?<X/>:<Menu/>}</button>
      </div>
    </div></header>
    {offline&&<p className="offline">Offline · You can save a report draft on this device.</p>}
    <main className="wrap" tabIndex="-1" id="main">{content}</main>
    <footer className="wrap"><span>CivicFix &nbsp; / &nbsp; Demonstration data only</span>{demo&&<button onClick={()=>{if(window.confirm('Clear reports, points, drafts and sign-in on this device?'))reset()}}>Reset demo</button>}</footer>
    {notice&&<div className="toast" role="status">{notice}</div>}
  </div>
}

function Board({category,map,params,items,link,go,update,pending}){
  const search=params.get('q')||''
  const status=params.get('status')||''
  const sort=params.get('sort')||'Recent'
  function address(c=category,asMap=map,changes={}){
    const query=new URLSearchParams(params)
    for(const [key,value] of Object.entries({...changes,category:asMap&&c!=='All'?c:''})) value?query.set(key,value):query.delete(key)
    return (asMap?'/map':categoryPath(c))+(query.size?'?'+query:'')
  }
  const filtered=items.filter(i=>(category==='All'||category===i.category)&&(!status||i.status===status)&&
    [i.title,i.location,i.category,i.department,ref(i)].join(' ').toLowerCase().includes(search.trim().toLowerCase()))
    .sort((a,b)=>sort==='Priority'?b.priority-a.priority:sort==='Confirmed'?b.confirmations-a.confirmations:Date.parse(b.created_at)-Date.parse(a.created_at))
  const count=s=>items.filter(i=>i.status===s).length
  const metrics=[[ClipboardList,items.length-count('Resolved'),'Open reports'],[Clock3,count('In Progress'),'In progress'],[CheckCircle2,count('Resolved'),'Resolved'],[ThumbsUp,items.reduce((n,x)=>n+x.confirmations,0),'Confirmations']]
  return <>
    <section className="hero"><Skyline/><div className="intro">
      <span className="eyebrow"><MapPin/>Nivora City &nbsp;·&nbsp; Demo</span>
      <h1>Cleaner streets.<br/><em>Better together.</em></h1>
      <p>Report a problem, follow the repair and see what’s changing in your neighborhood.</p>
      <a className="solid" {...link('/report')}><Plus/>Report an issue</a>
    </div></section>
    <section className="stats" aria-label="City totals">{metrics.map(([Icon,n,label])=><div key={label}><i><Icon/></i><div><strong>{n}</strong><span>{label}</span></div></div>)}</section>
    <section className="board"><div className="row spread"><h2>Community issues</h2>
      <div className="switch"><a className={!map?'chosen':''} {...link(address(category,false),true)} title="List view"><LayoutGrid/>List</a><a className={map?'chosen':''} {...link(address(category,true),true)} title="Map view"><MapIcon/>Map</a></div>
    </div>
    <div className="toolbar"><div className="search"><Search/><input type="search" aria-label="Search reports" placeholder="Search by issue, place or ID" value={search} onChange={e=>go(address(category,map,{q:e.target.value}),true,true)}/></div>
      <select aria-label="Status" value={status} onChange={e=>go(address(category,map,{status:e.target.value}),false,true)}><option value="">All statuses</option>{stages.map(s=><option key={s}>{s}</option>)}</select>
      <select aria-label="Sort reports" value={sort} onChange={e=>go(address(category,map,{sort:e.target.value}),false,true)}><option value="Recent">Most recent</option><option value="Priority">Top priority</option><option value="Confirmed">Most confirmed</option></select>
    </div>
    <div className="filters">{['All',...categories].map(c=>{const Icon=icons[c];return <a key={c} {...link(address(c),true)} title={c+' reports'} aria-current={category===c?'page':undefined}>{Icon&&<Icon/>}{c}</a>})}</div>
    {!filtered.length?<div className="empty"><Search/><h3>No matching reports</h3><p>Try a different issue, place or status.</p><a className="outline" {...link(map?'/map':'/',true)}>Clear filters</a></div>:
      map?<MapFallback><React.Suspense fallback={<p>Loading map…</p>}><MapBoard items={filtered} link={link}/></React.Suspense></MapFallback>:
      <div className="cards">{filtered.map(i=>{
        const Icon=icons[i.category]||MapPin
        return <article key={i.id} className={'panel card '+i.category}>
          <div className="row spread"><span className="row category"><i><Icon/></i>{i.category}</span><span className={'badge '+i.status.split(' ')[0]}>{i.status}</span></div>
          <h3><a {...link('/issues/'+i.id)}>{i.title}<ChevronRight/></a></h3>
          <p className="row"><MapPin/>{i.location}</p>
          <div className="row spread cardEnd"><span title="Severity + confirmations + age">Priority <b>{i.priority}</b></span>
          <button disabled={pending||i.confirmed||i.status==='Resolved'} onClick={()=>update(i,'confirm')}><ThumbsUp/>{i.confirmations} {i.confirmed||i.status==='Resolved'?'confirmed':'Confirm'}</button></div>
        </article>
      })}</div>}
    </section>
  </>
}
createRoot(document.getElementById('root')).render(<App/>)

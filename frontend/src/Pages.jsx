import React, {useEffect,useRef,useState} from 'react'
import {ArrowLeft,ArrowRight,Camera,Clipboard,Download,ExternalLink,FileText,LocateFixed,Navigation,Printer,ShieldCheck,ThumbsUp,Wallet} from 'lucide-react'
import {api,dateTime,demo,directions,download,gps,overdue,ref,report,save,stored} from './data'
import {categories,nearby,validGPS} from './scenario.mjs'

function Page({back,title,subtitle,children,small=false}){
  return <section className={small?'page narrow':'page'}>
    <button className="back" onClick={back}><ArrowLeft/>Back</button>
    <h1>{title}</h1><p className="lead">{subtitle}</p>{children}
  </section>
}
function CameraView({capture,close}){
  const video=useRef()
  const [error,fail]=useState('')
  const [ready,setReady]=useState(false)
  useEffect(()=>{
    let stopped=false,stream
    function release(){stream?.getTracks().forEach(t=>t.stop())}
    async function open(){
      try{
        stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}}})
        if(stopped)release()
        else video.current.srcObject=stream
      }catch{fail('Camera unavailable. Allow camera access or cancel to continue.')}
    }
    open()
    return ()=>{stopped=true;release()}
  },[])
  function snap(){
    const v=video.current
    const canvas=document.createElement('canvas')
    canvas.width=Math.min(v.videoWidth,1440)
    canvas.height=canvas.width*v.videoHeight/v.videoWidth
    canvas.getContext('2d').drawImage(v,0,0,canvas.width,canvas.height)
    canvas.toBlob(blob=>blob?capture(new File([blob],'capture.jpg',{type:'image/jpeg'})):fail('Please retake the photo.'),'image/jpeg',.86)
  }
  return <div className="camera"><video autoPlay playsInline muted ref={video} onLoadedData={()=>setReady(true)}/>
    {error&&<p role="alert">{error}</p>}<div className="row">
    <button type="button" className="outline" onClick={close}>Cancel</button><button type="button" className="solid" disabled={!ready} onClick={snap}><Camera/>Capture</button></div></div>
}
export function ReportForm({items,back,link,go,run,toast,pending,accept}){
  const [form,set]=useState(()=>({category:'Pothole',title:'',description:'',severity:3,reporter_name:'',reporter_mobile:'',...stored('cf-draft',{})}))
  const [camera,open]=useState(false)
  const patch=values=>set(was=>({...was,...values}))
  const field=k=>({name:k,value:form[k],onChange:e=>patch({[k]:e.target.value}),required:true})
  function draft(){
    const {title,description,category,severity}=form
    save('cf-draft',{title,description,category,severity})
    toast('Draft saved here. GPS, contact and photo are excluded.')
  }
  const duplicates=nearby(items,form)
  function submit(e){
    e.preventDefault()
    run(async()=>{
      if(!form.title.trim()||!form.description.trim()||!form.reporter_name.trim()) throw Error('Please fill in the report details.')
      if(!validGPS(form))throw Error('Capture GPS first.')
      const row=await report(form)
      accept(row);save('cf-draft',null);go('/issues/'+row.id,true)
      toast('Report created · '+ref(row))
    })
  }
  return <Page small back={back} title="Report an issue" subtitle="No account needed. If there’s immediate danger, contact local emergency services.">
    <form className="panel stack" onSubmit={submit}>
      {demo&&<div className="hint">Demo only. A sample location will appear on the map. Contact details, exact GPS and photos stay out of the saved demo.
        <button type="button" className="outline" onClick={()=>patch({title:'Loose paving near the park',category:'Safety',severity:3,description:'A raised paving slab blocks the accessible entrance.',reporter_name:'Sample resident',reporter_mobile:'0000000000',latitude:28.607,longitude:77.212,sample:true})}>Try a sample report</button></div>}
      <label>Short title<input {...field('title')} maxLength="100" placeholder="What needs fixing?"/></label>
      <label>Category<select {...field('category')}>{categories.map(c=><option key={c}>{c}</option>)}</select></label>
      <label>Description<textarea {...field('description')} maxLength="500" rows="3" placeholder="Include a landmark and who is affected."/></label>
      <label>Severity<select {...field('severity')}>{['Minor','Low','Moderate','High','Critical'].map((v,i)=><option value={i+1} key={v}>{i+1} · {v}</option>)}</select></label>
      <div className="row wrapRow"><button type="button" disabled={pending} className="outline" onClick={()=>run(async()=>patch({...await gps(),sample:false}))}><LocateFixed/>Capture GPS</button>
        <span>{validGPS(form)?form.sample?'Sample location locked':'GPS captured and locked':'Required · read only'}</span></div>
      {duplicates.length>0&&<div className="hint">Similar reports within 150 m. Confirm an existing report if it’s the same problem.
        {duplicates.map(i=><a key={i.id} {...link('/issues/'+i.id)}>{i.title} →</a>)}</div>}
      {camera?<CameraView close={()=>open(false)} capture={media=>{patch({media});open(false)}}/>:<button type="button" className="outline" onClick={()=>open(true)}><Camera/>{form.media?'Photo captured · Retake':'Take a live photo'}</button>}
      <label>Reporter name<input {...field('reporter_name')} maxLength="80" placeholder="Your name"/></label>
      <label>Mobile number<input {...field('reporter_mobile')} type="tel" inputMode="numeric" pattern="[0-9]{10}" maxLength="10" placeholder="10 digits"/></label>
      <div className="row wrapRow"><button className="solid" disabled={pending}>Submit report <ArrowRight/></button>
        <button className="outline" type="button" onClick={()=>run(draft)}>Save draft</button></div>
      <small>Drafts keep only issue details on this device. Reopen this page to finish.</small>
    </form>
  </Page>
}

const roles={admin:'City administrator',volunteer:'Field volunteer',field_officer:'Field officer',department_manager:'Department manager',finance_officer:'Finance officer',moderator:'Moderator',auditor:'Auditor'}
export function SignIn({user,back,signIn,link,run,pending}){
  function login(e){
    e.preventDefault()
    const data=Object.fromEntries(new FormData(e.target))
    run(async()=>signIn(await api('auth/login',data)))
  }
  return <Page small back={back} title="Operations sign-in" subtitle="For volunteers and city teams. Residents can report without signing in.">
    {user?<a {...link('/operations')} className="solid">Open operations</a>:<form className="panel stack" onSubmit={login}>
      <label>Email<input name="email" type="email" placeholder="Enter your email" autoComplete="off" required/></label>
      <label>Password<input name="password" type="password" autoComplete="off" placeholder="Enter your password" required/></label>
      <button className="solid" disabled={pending}>Sign in <ArrowRight/></button>
      <small>Sessions last up to seven days. Sign out on shared devices.</small>
      <details><summary>View demo accounts</summary><p>Enter the email and matching sample password.</p>
        {['volunteer','officer','admin','manager','moderator','finance','auditor'].map(key=><div className="pair" key={key}><span>{key}@civicfix.demo</span><b>{key}123</b></div>)}</details>
    </form>}
  </Page>
}
export function Rewards({back,run,pending,toast}){
  const [wallet,set]=useState(null)
  const [mobile,phone]=useState('')
  const [points,amount]=useState(100)
  async function lookup(){
    set(demo?stored('cf-wallet',{available_points:150,badge:'Civic Champion',history:[]}):await api('rewards?mobile='+encodeURIComponent(mobile)))
  }
  function redeem(e){
    e.preventDefault()
    run(async()=>{
      if(demo)save('cf-wallet',{...wallet,available_points:wallet.available_points-points,history:[{points,status:'Pending review'},...wallet.history]})
      else await api('rewards/redeem',{mobile,points})
      await lookup();toast('Request sent for review. No payment was made.')
    })
  }
  return <Page back={back} small title="CivicRewards" subtitle="Reporters earn points after a pre-existing issue is field verified, confirmed by two residents and resolved.">
    <div className="panel stack"><h2><Wallet/> Rewards wallet</h2><p>100 points = ₹10 · Demo only. No real money changes hands.</p>
      <form className="stack" onSubmit={e=>{e.preventDefault();run(lookup)}}>
        {!demo&&<label>Mobile number<input value={mobile} onChange={e=>{phone(e.target.value);set(null)}} type="tel" pattern="[0-9]{10}" required/></label>}
        <button disabled={pending} className="outline">{demo?'Open sample wallet':'Check my wallet'}</button>
      </form>
      {wallet&&<><div className="hint"><b>{wallet.available_points} points · ₹{Math.floor(wallet.available_points/10)}</b><br/>{wallet.badge}</div>
        {wallet.available_points>=100&&<form className="stack" onSubmit={redeem}><label>Points to redeem<input type="number" min="100" max={wallet.available_points} step="10" value={points} required onChange={e=>amount(Number(e.target.value))}/></label>
          <button className="solid" disabled={pending}>Request ₹{Math.floor(points/10)}</button></form>}
        {wallet.history.map((h,n)=><div className="pair" key={n}><b>{h.points} points</b>{h.status}</div>)}</>}
    </div>
  </Page>
}

export function IssueDetail({issue:i,user,update,back,link,run,pending,toast}){
  const [text,setText]=useState('')
  const [visit,setVisit]=useState(null)
  const role=user?.role
  const f=i.priority_factors
  function verify(e){
    e.preventDefault()
    const values=Object.fromEntries(new FormData(e.target))
    if(!visit)return toast('Check in before recording this visit.')
    update(i,'field-verify',{...values,...visit,witness_count:Number(values.witness_count)})
  }
  function share(){
    run(async()=>{await navigator.clipboard.writeText(location.href);toast('Report link copied.')})
  }
  return <Page back={back} title={i.title} subtitle={ref(i)+' · '+i.category+' · '+i.location}>
    <div className="columns"><div className="stack">
      <section className="panel stack">
        <div className="row spread"><span className={'badge '+i.status.split(' ')[0]}>{i.status}</span><b>{i.department||'Pending assignment'}</b></div>
        <p>{i.description}</p>
        {validGPS(i)&&<a className="outline" target="_blank" rel="noreferrer" href={directions(i)}><Navigation/>Navigate to issue <ExternalLink/></a>}
        <div className="hint"><b>Priority {i.priority}</b><p>{f.severity} severity + {f.confirmations} confirmations + {f.age} days open</p>
          <small>Severity × 10, plus 5 per confirmation and up to 30 age points.</small></div>
        <div className="row wrapRow">
          {i.status!=='Resolved'&&<button className="solid" disabled={pending||i.confirmed} onClick={()=>update(i,'confirm')}><ThumbsUp/>{i.confirmations} · {i.confirmed?'Confirmed':'Confirm'}</button>}
          {(!demo||i.id<1000)&&<button className="outline" onClick={share}><Clipboard/>Copy link</button>}
          {demo?<button className="outline" onClick={()=>window.print()}><Printer/>Print / PDF</button>:<a className="outline" href={'/api/issues/'+i.id+'/pdf'}><FileText/>PDF receipt</a>}
        </div>
        {demo&&<small>Changes are saved in this browser. {i.id<1000?'Shared links open the sample report.':'This practice report is only available on this device.'}</small>}
      </section>
      {['volunteer','admin'].includes(role)&&i.status==='Reported'&&<form className="panel stack" onSubmit={verify}>
        <h2>Record a field visit</h2>
        <button type="button" className="outline" onClick={()=>run(async()=>setVisit(demo?{latitude:i.latitude,longitude:i.longitude}:await gps()))}>
          <LocateFixed/>{visit?'Checked in':demo?'Simulate GPS check-in':'Check in with GPS'}</button>
        <label>Local witnesses<select name="witness_count" required defaultValue=""><option value="">Select count</option><option>4</option><option>5</option></select></label>
        <label>Witness finding<select name="preexisting_status" required defaultValue=""><option value="">Select finding</option><option value="pre_existing">Pre-existing</option><option value="newly_dumped">Newly dumped</option><option value="unclear">Unclear</option></select></label>
        <button className="solid" disabled={pending}>Record verification</button>
      </form>}
      {['admin','field_officer','department_manager'].includes(role)&&['Verified','In Progress'].includes(i.status)&&i.field_verification.verified&&
        <form className="panel stack" onSubmit={e=>{e.preventDefault();const reason=e.target.elements.reason.value.trim();if(reason)update(i,'transition',{status:i.status==='Verified'?'In Progress':'Resolved',reason},()=>e.target.reset())}}>
          <h2>Update repair</h2><label>Reason<input name="reason" required maxLength="200"/></label>
          <button className="solid" disabled={pending}>{i.status==='Verified'?'Start work':'Mark resolved'}</button>
        </form>}
      <section className="panel stack updates"><h2>Community updates</h2>
        {!i.comments.length&&<p>Be the first to share an update.</p>}
        {i.comments.map(c=><div className="hint" key={c.id}><small>{c.author} · {dateTime(c.created_at)}</small><p>{c.body}</p></div>)}
        <form className="stack" onSubmit={e=>{e.preventDefault();update(i,'comments',{body:text},()=>setText(''))}}>
          <textarea aria-label="Community update" placeholder="Add an update without contact details" value={text} rows="3" maxLength="500" required onChange={e=>setText(e.target.value)}/>
          <button className="outline" disabled={!text.trim()||pending}>Post update</button>
        </form>
      </section>
    </div><aside className="panel stack"><h2>Report timeline</h2>
      {i.sla_due_at&&i.status!=='Resolved'&&<span className="hint">{overdue(i)?'Overdue since ':'Target · '}{dateTime(i.sla_due_at)}</span>}
      <ol className="timeline">{i.timeline.map((t,n)=><li key={n}><b>{t.action}</b><small>{dateTime(t.created_at)}</small>{t.detail&&<p>{t.detail}</p>}</li>)}</ol>
      {i.field_verification.verified&&<p><ShieldCheck/> Field verified · {i.field_verification.witness_count} witnesses</p>}
      {i.status==='Resolved'&&<b>{i.reward_points} eligible points</b>}
      {user&&<a className="outline" {...link('/operations')}>Operations</a>}
    </aside></div>
  </Page>
}

export function Staff({items,user,link,go,logout}){
  const role=user.role
  const [status,set]=useState(role==='volunteer'?'Reported':'All')
  const done=items.filter(x=>x.status==='Resolved')
  const queue=items.filter(x=>status==='All'||(status==='Overdue'?overdue(x):x.status===status))
    .sort((a,b)=>b.priority-a.priority)
  return <Page back={()=>go('/')} title={roles[role]||'Operations'} subtitle={role==='volunteer'?'Open a reported issue for directions, check-in and witness feedback.':
    role==='auditor'?'Read-only queue. Open a report to inspect its timeline.':
    role==='finance_officer'?'Review eligible points after verified repairs. No funds are transferred.':
    role==='moderator'?'Review descriptions and community updates.':'Open a verified report to start work or review a repair.'}>
    <div className="row spread wrapRow"><a {...link('/')} className="outline">Citizen view</a><button className="outline" onClick={logout}>Sign out</button></div>
    <div className="panel stack">
      <div className="facts"><div><strong>{items.length}</strong>Reports</div><div><strong>{Math.round(done.length*100/(items.length||1))}%</strong>Resolved</div><div><strong>{items.filter(overdue).length}</strong>Overdue</div></div>
      {role==='finance_officer'&&<p>{done.reduce((s,i)=>s+i.reward_points,0)} eligible points across closed reports.</p>}
      <div className="row spread wrapRow"><select className="short" aria-label="Queue filter" value={status} onChange={e=>set(e.target.value)}>
        {['All','Reported','Verified','In Progress','Resolved','Overdue'].map(s=><option key={s}>{s}</option>)}</select>
        <button className="outline" disabled={!queue.length} onClick={()=>download(queue)}><Download/>Export CSV</button>
      </div>
      {queue.map(i=><a key={i.id} className="pair queue" {...link('/issues/'+i.id)}><div><b>{i.title}</b><small>{i.department} · {i.status} {overdue(i)?'· Overdue':''}</small></div><strong>{i.priority}</strong><ArrowRight/></a>)}
      {!queue.length&&<p>No reports in this queue. Choose another status to see more.</p>}
    </div>
  </Page>
}

export function Insights({mission,back,link}){
  const [data,set]=useState(null)
  const [retry,again]=useState(0)
  const [ward,choose]=useState(0)
  useEffect(()=>{
    let live=true
    set(null)
    api(mission?'demo/mission':'public/transparency').then(result=>{if(live)set(result)}).catch(()=>{if(live)set(false)})
    return ()=>{live=false}
  },[mission,retry])
  const area=data?.wards?.[ward]
  return <Page back={back} title={mission?'Mission control':'Public impact'} subtitle={mission?'Explore ward performance and recurring issues across Nivora City.':'Citywide performance · Demonstration statistics. Personal details are excluded.'}>
    {data===null?<p role="status">Loading city data…</p>:!data?<button className="outline" onClick={()=>again(retry+1)}>Data unavailable · Retry</button>:mission?
      <><div className="filters">{data.wards.map((w,n)=><button key={w.id} aria-pressed={n===ward} onClick={()=>choose(n)}>{w.name}</button>)}</div>
        <div className="columns"><section className="panel stack">
          <span className="eyebrow">{data.country} / {data.state} / {data.city}</span>
          <h2>{area.name}</h2><div className="facts"><div><strong>{area.score}</strong>Cleanliness</div><div><strong>{area.rate}%</strong>Resolved</div><div><strong>{area.open}</strong>Open</div></div>
          <h3>Last six monthly scores</h3><div className="chart">{area.trend.map((n,i)=><div key={i} style={{height:n+'%'}}>{n}</div>)}</div>
          <p>{area.volunteers} volunteers · {area.response_hours}h average response · {area.repeat_sites} recurring sites</p>
        </section><aside className="panel stack"><h2>City alerts</h2>{data.critical_alerts.map(x=><div className="hint" key={x}>{x}</div>)}<a className="outline" {...link('/map')}>Explore the map</a></aside></div>
        <section className="panel stack"><h2>Prevent the next incident</h2>{data.prevention.map(x=><div key={x.location}><b>{x.location}</b><p>{x.pattern} · {x.recommendation}</p></div>)}</section>
      </>:<div className="columns"><section className="panel stack"><h2>Resolution rate</h2>
        <div className="ring" style={{'--rate':data.resolution_rate+'%'}}><strong>{data.resolution_rate}%</strong></div>
        <div className="facts"><div><strong>{data.total}</strong>Reports</div><div><strong>{data.resolved}</strong>Resolved</div><div><strong>{data.cleanliness_score}</strong>Health score</div></div>
        <a className="outline" {...link('/mission-control')}>Compare wards <ArrowRight/></a></section>
        <aside className="panel stack"><h2>Reports by department</h2>
          {Object.entries(data.departments).sort((a,b)=>b[1]-a[1]).map(([name,n])=><div key={name}><div className="row spread">{name}<b>{n}</b></div><progress max={Math.max(...Object.values(data.departments))} value={n}/></div>)}
        </aside></div>}
  </Page>
}

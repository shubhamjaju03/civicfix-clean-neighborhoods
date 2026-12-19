import {makeReport, measure, mutate, csv} from './scenario.mjs'

export const demo = import.meta.env.PROD || import.meta.env.VITE_DEMO === 'true'
const reportKey = 'cf-board-v3'
export function stored(key, fallback=null) {
  try { return JSON.parse(localStorage.getItem(key)) ?? fallback } catch { return fallback }
}
export function save(key, value) {
  try { value == null ? localStorage.removeItem(key) : localStorage.setItem(key, JSON.stringify(value)) }
  catch { throw Error('Storage unavailable. Allow site storage to save changes.') }
}

export async function api(path, body) {
  const options = body instanceof FormData ? {method:'POST',body} : body ?
    {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)} : {}
  const response = await fetch('/api/'+path,{...options,signal:AbortSignal.timeout(15000)})
  const data = await response.json().catch(()=>undefined)
  if (!response.ok || data === undefined) throw Error(data?.error || 'Service unavailable. Please try again.')
  return data
}

export async function getBoard() {
  const saved = demo && stored(reportKey)
  const items = Array.isArray(saved) ? saved : await api('issues')
  if (!Array.isArray(items)) throw Error('Could not load reports.')
  // Some first-run Worker fixtures used the Unix epoch. Rebase those dates only.
  if (demo && items.some(i=>i.id<1000 && Date.parse(i.created_at)<0)) {
    const fresh=await api('issues')
    for(const item of items){
      const seed=fresh.find(i=>i.id===item.id)
      if(!seed || Date.parse(item.created_at)>=0)continue
      const offset=Date.parse(seed.created_at)-Date.parse(item.created_at)
      item.created_at=seed.created_at
      item.sla_due_at=seed.sla_due_at
      for (const event of item.timeline) {
        const ms=Date.parse(event.created_at)
        if(ms<0)event.created_at=new Date(ms+offset).toISOString()
      }
    }
    save(reportKey,items)
  }
  if (demo && !Array.isArray(saved)) save(reportKey, items)
  return demo ? items.map(i=>measure(i)) : items
}
export function merge(items, row) {
  const next = items.some(x=>x.id===row.id) ? items.map(x=>x.id===row.id ? row : x) : [row,...items]
  if (demo) save(reportKey,next)
  return next
}
export function changeReport(item, action, payload, user) {
  return demo ? mutate(item,action,payload,user?.role) : api('issues/'+item.id+'/'+action,payload)
}
export function report(form) {
  if (demo) {
    // Keep names, phone numbers, camera files and exact GPS out of the hosted sandbox.
    const {title,description,category,severity}=form
    return makeReport({title,description,category,severity:Number(severity),status:'Reported',
      id:Date.now(),location:'Demo location · Nivora City',latitude:28.607,longitude:77.212,confirmations:0})
  }
  const body = new FormData()
  Object.entries(form).forEach(([k,v])=>{if(v!=null) body.append(k,v)})
  return api('issues',body)
}
export function download(items) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([csv(items)],{type:'text/csv;charset=utf-8'}))
  link.download='civicfix-reports.csv'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1500)
}
export function reset() {
  for(const key of [reportKey,'cf-wallet','cf-confirmed','cf-session','cf-draft','cf-visits']) save(key,null)
  location.assign('/')
}
export async function sessionUser() {
  if(!demo) return api('auth/me')
  const saved = stored('cf-session')
  return saved?.expires > Date.now() ? saved.user : null
}
export function gps() {
  return new Promise((resolve,reject)=>{
    const fail=()=>reject(Error('Allow location access, then try again.'))
    if(!navigator.geolocation) return fail()
    navigator.geolocation.getCurrentPosition(({coords})=>resolve({latitude:coords.latitude,longitude:coords.longitude}),fail,{enableHighAccuracy:true,timeout:12000})
  })
}
export function directions(issue) {
  return 'https://www.google.com/maps/dir/?api=1&destination='+issue.latitude+','+issue.longitude
}
export const dateTime = value=>new Date(value).toLocaleString('en-IN',{day:'numeric',month:'short',hour:'numeric',minute:'2-digit'})
export const ref = i=>'CF-'+String(i.id).padStart(4,'0')
export const overdue = i=>i.status!=='Resolved' && i.sla_due_at && Date.parse(i.sla_due_at)<Date.now()

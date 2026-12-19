import seed from './backend/neighborhood.json' with { type: 'json' }
import { makeReport, csv, mutate, categories, validGPS, nearby } from './frontend/src/scenario.mjs'

// Workers expose the request clock only during a request.
let sampleBoard
const mission = { country: 'India', state: 'Delhi', city: 'Nivora City', wards: [{ id: 'W-01', name: 'Green Park', score: 91, open: 8, resolved: 142, rate: 94, response_hours: 11, repeat_sites: 2, volunteers: 38, trend:[72,76,80,84,88,91] }, { id: 'W-02', name: 'Shanti Nagar', score: 78, open: 23, resolved: 118, rate: 82, response_hours: 19, repeat_sites: 6, volunteers: 24, trend:[69,70,72,74,76,78] }, { id: 'W-03', name: 'Riverfront', score: 66, open: 41, resolved: 96, rate: 71, response_hours: 31, repeat_sites: 11, volunteers: 17, trend:[74,72,71,69,67,66] }], critical_alerts: ['Open manhole reported near Shanti Nagar', 'Drainage SLA breached in Shanti Nagar', 'Repeated dumping hotspot detected at Ward W-03'], prevention: [{ location: 'Riverfront Market', pattern: 'Garbage dumping repeated 9 times', recommendation: 'Add covered bin + evening pickup route' }, { location: 'Shanti Nagar Block C', pattern: 'Drainage blockage repeated 4 times', recommendation: 'Schedule permanent engineering inspection' }] }
const users = { 'admin@civicfix.demo': ['admin123', 'admin'], 'volunteer@civicfix.demo': ['volunteer123', 'volunteer'], 'officer@civicfix.demo': ['officer123', 'field_officer'], 'manager@civicfix.demo': ['manager123', 'department_manager'], 'finance@civicfix.demo': ['finance123', 'finance_officer'], 'moderator@civicfix.demo': ['moderator123', 'moderator'], 'auditor@civicfix.demo': ['auditor123', 'auditor'] }
const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } })

async function handle(request, env) {
    const url = new URL(request.url)
    if (url.pathname.startsWith('/api/')) {
      const issues = sampleBoard ??= seed.map(row => makeReport(row))
      if (url.pathname === '/api/health') return json({ status: 'ok', mode: 'Cloudflare demo', service: 'CivicFix' })
      if (url.pathname === '/api/issues' && request.method === 'GET') { const category = url.searchParams.get('category'); return json(issues.filter(x => !category || category === 'All' || x.category === category)) }
      // API mutations are previews. Only the visitor's browser retains changes.
      if (url.pathname === '/api/issues' && request.method === 'POST') {
        const data = request.headers.get('content-type')?.startsWith('multipart/') ?
          Object.fromEntries(await request.formData()) : await request.json()
        const {title, description, category} = data
        const gps = {latitude:Number(data.latitude), longitude:Number(data.longitude)}
        const severity = Number(data.severity)
        if (!categories.includes(category) || typeof title !== 'string' || !title.trim() || title.length>100 ||
            typeof description !== 'string' || !description.trim() || description.length>500 || !validGPS(gps) ||
            !String(data.latitude ?? '').trim() || !String(data.longitude ?? '').trim() ||
            ![1,2,3,4,5].includes(severity)) return json({error:'Check report details and GPS.'},400)
        const row = makeReport({...gps,category,title,description,severity,location:gps.latitude.toFixed(5)+', '+gps.longitude.toFixed(5),
          id:Date.now(), status:'Reported', confirmations:0})
        return json({...row,possible_duplicates:nearby(issues,row)},201)
      }
      const item = url.pathname.match(/^\/api\/issues\/(\d+)(?:\/(confirm|comments))?$/)
      if (item) {
        const issue = issues.find(x=>x.id===Number(item[1]))
        if (!issue) return json({error:'Report not found.'},404)
        if (request.method==='POST' && item[2]) return json(mutate(issue,item[2],item[2]==='comments'?await request.json():{}))
        if (request.method==='GET' && !item[2]) return json(issue)
      }
      if (url.pathname === '/api/admin/overview') {
        const counts = key => Object.fromEntries([...new Set(issues.map(x=>x[key]))].map(v=>[v,issues.filter(x=>x[key]===v).length]))
        const resolved = issues.filter(i=>i.status==='Resolved').length
        return json({total:issues.length,resolved,open:issues.length-resolved,resolution_rate:Math.round(100*resolved/issues.length),
          statuses:counts('status'),categories:counts('category'),sla_breaches:issues.filter(x=>x.status!=='Resolved' && Date.parse(x.sla_due_at)<Date.now()).length})
      }
      if (url.pathname === '/api/auth/logout') return json({status:'Signed out'})
      if (url.pathname === '/api/public/transparency') return json({ total: 142, resolved: 118, resolution_rate: 83.1, cleanliness_score: 84, departments: { Sanitation: 42, Roads: 31, Drainage: 26, Water: 19, Electricity: 15, Safety: 9 }, heatmap: issues.map(x => ({ latitude: x.latitude, longitude: x.longitude, category: x.category, status: x.status })) })
      if (url.pathname === '/api/demo/mission') return json(mission)
      if (url.pathname === '/api/auth/me') return json(null)
      if (url.pathname === '/api/auth/login' && request.method === 'POST') { const data = await request.json().catch(() => ({})); const user = users[data.email]; if (!Array.isArray(user) || user[0] !== data.password) return json({ error: 'Invalid demo credentials' }, 401); return json({ email: data.email, role: user[1], name: data.email.split('@')[0] }) }
      if (url.pathname === '/api/rewards') return json({points:150,available_points:150,available_inr:15,reports:4,badge:'Civic Champion',history:[]})
      if (url.pathname === '/api/rewards/redeem' && request.method==='POST') {
        const {points} = await request.json()
        if (!Number.isInteger(points) || points<100 || points>150 || points%10) return json({error:'Invalid amount.'},400)
        return json({status:'Pending review',points,amount_inr:points/10})
      }
      if (url.pathname === '/api/issues/export') return new Response(csv(issues),{headers:{'content-type':'text/csv; charset=utf-8','content-disposition':'attachment; filename="civicfix-issues.csv"'}})
      return json({ error: 'Demo API route not implemented' }, 404)
    }
    const isSpaRoute = url.pathname !== '/' && !url.pathname.includes('.')
    const assetRequest = isSpaRoute ? new Request(new URL('/', request.url), request) : request
    return env.ASSETS.fetch(assetRequest)
}

export default {
  async fetch(request,env) {
    let response
    try { response = await handle(request,env) }
    catch { response = json({error:'Check the supplied details.'},400) }
    const result = new Response(response.body,response)
    result.headers.set('X-Content-Type-Options','nosniff')
    result.headers.set('X-Frame-Options','DENY')
    result.headers.set('Referrer-Policy','strict-origin-when-cross-origin')
    result.headers.set('Permissions-Policy','camera=(self), geolocation=(self), microphone=()')
    result.headers.set('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https://*.tile.openstreetmap.org; media-src 'self' blob:; frame-ancestors 'none'; base-uri 'self'; object-src 'none'; form-action 'self'")
    return result
  }
}

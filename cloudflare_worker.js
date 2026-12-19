const issues = [
  { id: 1, title: 'Large pothole near Gate 2', description: 'Two-wheelers are swerving into the bus lane.', category: 'Pothole', location: 'Green Park Gate 2', latitude: 28.6139, longitude: 77.2090, severity: 4, status: 'Verified', confirmations: 8, priority: 88 },
  { id: 2, title: 'Overflowing bin beside market', description: 'Waste is spilling onto the walkway.', category: 'Garbage', location: 'Riverfront Market', latitude: 28.6250, longitude: 77.2210, severity: 3, status: 'In Progress', confirmations: 12, priority: 84 },
  { id: 3, title: 'Open manhole near Shanti Nagar', description: 'Uncovered and unsafe for pedestrians.', category: 'Safety', location: 'Shanti Nagar Block C', latitude: 28.6010, longitude: 77.1950, severity: 5, status: 'Reported', confirmations: 5, priority: 92 },
  { id: 4, title: 'Streetlight not working', description: 'The lane is dark after sunset and visibility is poor.', category: 'Streetlight', location: 'Green Park Community Lane', latitude: 28.6172, longitude: 77.2141, severity: 3, status: 'Verified', confirmations: 7, priority: 76 },
  { id: 5, title: 'Water leak outside public park', description: 'Clean water is flowing onto the road throughout the day.', category: 'Water', location: 'Riverfront Park Road', latitude: 28.6228, longitude: 77.2164, severity: 4, status: 'In Progress', confirmations: 9, priority: 86 },
  { id: 6, title: 'Drain blocked after rainfall', description: 'Standing water is affecting homes and pedestrians.', category: 'Drainage', location: 'Shanti Nagar Block C', latitude: 28.6042, longitude: 77.1986, severity: 4, status: 'Verified', confirmations: 11, priority: 89 },
  { id: 7, title: 'Unsafe electrical wire near school', description: 'A low-hanging wire is close to the footpath and school entrance.', category: 'Safety', location: 'Nivora Public School Road', latitude: 28.6108, longitude: 77.2037, severity: 5, status: 'Reported', confirmations: 6, priority: 95 }
]
const mission = { country: 'India', state: 'Delhi', city: 'Nivora City', wards: [{ id: 'W-01', name: 'Green Park', score: 91, open: 8, resolved: 142, rate: 94, response_hours: 11, repeat_sites: 2, volunteers: 38 }, { id: 'W-02', name: 'Shanti Nagar', score: 78, open: 23, resolved: 118, rate: 82, response_hours: 19, repeat_sites: 6, volunteers: 24 }, { id: 'W-03', name: 'Riverfront', score: 66, open: 41, resolved: 96, rate: 71, response_hours: 31, repeat_sites: 11, volunteers: 17 }], critical_alerts: ['Open manhole reported near Riverfront Market', 'Drainage SLA breached in Shanti Nagar', 'Repeated dumping hotspot detected at Ward W-03'], prevention: [{ location: 'Riverfront Market', pattern: 'Garbage dumping repeated 9 times', recommendation: 'Add covered bin + evening pickup route' }, { location: 'Shanti Nagar Block C', pattern: 'Drainage blockage repeated 4 times', recommendation: 'Schedule permanent engineering inspection' }] }
const users = { 'admin@civicfix.demo': ['admin123', 'admin'], 'volunteer@civicfix.demo': ['volunteer123', 'volunteer'], 'officer@civicfix.demo': ['officer123', 'field_officer'], 'manager@civicfix.demo': ['manager123', 'department_manager'], 'finance@civicfix.demo': ['finance123', 'finance_officer'], 'moderator@civicfix.demo': ['moderator123', 'moderator'], 'auditor@civicfix.demo': ['auditor123', 'auditor'] }
const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } })

export default {
  async fetch(request, env) {
    const url = new URL(request.url)
    if (url.pathname.startsWith('/api/')) {
      if (url.pathname === '/api/health') return json({ status: 'ok', mode: 'Cloudflare demo', service: 'CivicFix' })
      if (url.pathname === '/api/issues' && request.method === 'GET') { const category = url.searchParams.get('category'); return json(issues.filter(x => !category || category === 'All' || x.category === category)) }
      if (url.pathname === '/api/issues' && request.method === 'POST') { const data = await request.json().catch(() => ({})); const item = { id: issues.length + 1, title: data.title || 'New community issue', description: data.description || '', category: data.category || 'Garbage', location: `${Number(data.latitude || 28.61).toFixed(5)}, ${Number(data.longitude || 77.20).toFixed(5)}`, latitude: Number(data.latitude || 28.61), longitude: Number(data.longitude || 77.20), severity: Number(data.severity || 3), status: 'Reported', confirmations: 0, priority: Number(data.severity || 3) * 10 }; issues.push(item); return json(item, 201) }
      const confirm = url.pathname.match(/^\/api\/issues\/(\d+)\/confirm$/); if (confirm && request.method === 'POST') { const item = issues.find(x => x.id === Number(confirm[1])); if (!item) return json({ error: 'Issue not found' }, 404); item.confirmations++; item.priority += 2; return json(item) }
      if (url.pathname === '/api/admin/overview') return json({ total: issues.length, open: issues.filter(x => x.status !== 'Resolved').length, resolved: issues.filter(x => x.status === 'Resolved').length, resolution_rate: 83.1, statuses: issues.reduce((out, x) => ({ ...out, [x.status]: (out[x.status] || 0) + 1 }), {}), categories: issues.reduce((out, x) => ({ ...out, [x.category]: (out[x.category] || 0) + 1 }), {}), top_locations: [['Riverfront Market', 2], ['Shanti Nagar Block C', 2]], priority_total: issues.reduce((sum, x) => sum + x.priority, 0), sla_breaches: 2 })
      if (url.pathname === '/api/public/transparency') return json({ total: 142, resolved: 118, resolution_rate: 83.1, cleanliness_score: 84, departments: { Sanitation: 42, Roads: 31, Drainage: 26 }, heatmap: issues.map(x => ({ latitude: x.latitude, longitude: x.longitude, category: x.category, status: x.status })) })
      if (url.pathname === '/api/demo/mission') return json(mission)
      if (url.pathname === '/api/auth/me') return json(null)
      if (url.pathname === '/api/auth/login' && request.method === 'POST') { const data = await request.json().catch(() => ({})); const user = users[data.email]; if (!user || user[0] !== data.password) return json({ error: 'Invalid demo credentials' }, 401); return json({ email: data.email, role: user[1], name: data.email.split('@')[0] }) }
      if (url.pathname === '/api/rewards') return json({ points: 70, redeemed_points: 0, available_points: 70, available_inr: 7, reports: 3, badge: 'Community Reporter', history: [] })
      if (url.pathname === '/api/rewards/redeem') return json({ status: 'Pending admin approval', points: 100, amount_inr: 10 })
      const comments = url.pathname.match(/^\/api\/issues\/(\d+)\/comments$/); if (comments && request.method === 'POST') return json({ id: Date.now(), author: 'Community member', body: 'Update recorded for review.' }, 201)
      if (url.pathname === '/api/issues/export') return new Response(['id,title,category,status,priority,location', ...issues.map(x => [x.id, x.title, x.category, x.status, x.priority, x.location].map(value => `"${String(value).replaceAll('"', '""')}"`).join(','))].join('\n'), { headers: { 'content-type': 'text/csv; charset=utf-8', 'content-disposition': 'attachment; filename="civicfix-issues.csv"' } })
      return json({ error: 'Demo API route not implemented' }, 404)
    }
    const isSpaRoute = url.pathname !== '/' && !url.pathname.includes('.')
    const assetRequest = isSpaRoute ? new Request(new URL('/', request.url), request) : request
    const asset = await env.ASSETS.fetch(assetRequest)
    if (asset.status !== 404) return asset
    return env.ASSETS.fetch(new Request(new URL('/index.html', request.url), request))
  }
}

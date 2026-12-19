// Pure presentation model. The public build keeps changes on the visitor's device.
export const policy = {
  Pothole: ['Roads', 72], Streetlight: ['Electricity', 48], Garbage: ['Sanitation', 24],
  Water: ['Water', 24], Drainage: ['Drainage', 24], Safety: ['Public safety', 4]
}
export const categories = Object.keys(policy)
export const stages = ['Reported', 'Verified', 'In Progress', 'Resolved']
const hour = 3600000
const iso = time => new Date(time).toISOString()
export function measure(issue, now = Date.now()) {
  const priority_factors = {
    severity: issue.severity * 10, confirmations: issue.confirmations * 5,
    age: Math.min(30, Math.max(0, Math.floor((now - Date.parse(issue.created_at)) / (24 * hour))))
  }
  const eligible = issue.status === 'Resolved' && issue.confirmations >= 2 && issue.finding === 'pre_existing'
  return { ...issue, priority_factors, priority: Object.values(priority_factors).reduce((a,b) => a+b),
    reward_points: eligible ? 30 + 2 * issue.confirmations : 0 }
}
export function makeReport(row, now = Date.now()) {
  const { hours = 0, ...issue } = row
  const start = now - hours * hour
  const [department, limit] = policy[issue.category]
  const timeline = stages.slice(0, stages.indexOf(issue.status) + 1).map((action, n) =>
    ({action, detail: department, created_at: iso(start + n * hour)}))
  return measure({...issue, department, comments: [], timeline, created_at: iso(start),
    sla_due_at: iso(start + limit * hour), finding: issue.status === 'Reported' ? null : 'pre_existing',
    field_verification: {verified: issue.status !== 'Reported', witness_count: issue.status === 'Reported' ? 0 : 4}}, now)
}
export function mutate(issue, action, data, role) {
  const created_at = iso(Date.now())
  let next = {...issue}
  let event = ''
  if (action === 'confirm') {
    if (issue.confirmed || issue.status === 'Resolved') throw Error('This report can no longer be confirmed.')
    next.confirmations++
    next.confirmed = true
    event = 'Confirmed'
  } else if (action === 'comments') {
    const body = data.body?.trim()
    if (!body || body.length > 500) throw Error('Write a short update first.')
    next.comments = [...issue.comments, {id: crypto.randomUUID(), body, author: 'Community member', created_at}]
    event = 'Commented'
  } else if (action === 'field-verify') {
    if (!['volunteer', 'admin'].includes(role) || issue.status !== 'Reported') throw Error('This visit is unavailable.')
    if (![4,5].includes(data.witness_count) || !['pre_existing','newly_dumped','unclear'].includes(data.preexisting_status)
        || !validGPS(data)) throw Error('Check GPS and witness responses.')
    next.field_verification = {verified:true, witness_count:data.witness_count}
    next.finding = data.preexisting_status
    event = next.status = 'Verified'
  } else if (action === 'transition') {
    if (!['admin','field_officer','department_manager'].includes(role) || !issue.field_verification.verified ||
        !['In Progress','Resolved'].includes(data.status) || stages.indexOf(data.status) !== stages.indexOf(issue.status)+1)
      throw Error('This change requires a verified report and the appropriate role.')
    event = next.status = data.status
  } else throw Error('Unknown operation.')
  return measure({...next, timeline: [...issue.timeline, {action:event, created_at, detail:''}]})
}
export function validGPS({latitude,longitude}) {
  return Number.isFinite(latitude) && Math.abs(latitude)<=90 && Number.isFinite(longitude) && Math.abs(longitude)<=180
}
export function nearby(items, form) {
  if (!validGPS(form)) return []
  return items.filter(x => x.category === form.category && x.status !== 'Resolved' && validGPS(x)
    && Math.hypot(x.latitude-form.latitude, (x.longitude-form.longitude)*Math.cos(form.latitude*Math.PI/180))*111000 <= 150)
}
export function csv(items) {
  const fields = ['id','title','category','location','status','priority','confirmations']
  const cell = v => '"' + String(v).replace(/^([\s]*[=+@-])/, "'$1").replaceAll('"','""') + '"'
  return [fields.join(','), ...items.map(row=>fields.map(f=>cell(row[f])).join(','))].join('\r\n')
}

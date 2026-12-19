import test from 'node:test'
import assert from 'node:assert/strict'
import {makeReport,mutate,csv,nearby} from '../frontend/src/scenario.mjs'
import worker from '../cloudflare_worker.js'
const row = makeReport({id:1,title:'=TEST',category:'Garbage',status:'Reported',latitude:0,longitude:0,severity:4,confirmations:2})
test('Independent visits, transitions and points',()=>{
  const visit = {witness_count:4,preexisting_status:'pre_existing',latitude:0,longitude:0}
  const verified = mutate(row,'field-verify',visit,'volunteer')
  assert.throws(()=>mutate(row,'field-verify',{...visit,witness_count:2},'admin'))
  assert.throws(()=>mutate(verified,'transition',{status:'Resolved'},'admin'))
  assert.throws(()=>mutate(verified,'transition',{status:'In Progress'},'volunteer'))
  const active=mutate(verified,'transition',{status:'In Progress'},'field_officer')
  assert.equal(active.reward_points,0)
  assert.equal(mutate(active,'transition',{status:'Resolved'},'admin').reward_points,34)
  assert.equal(mutate({...active,finding:'unclear'},'transition',{status:'Resolved'},'admin').reward_points,0)
})
test('Public updates, distance, scoring and spreadsheet escaping',()=>{
  assert.equal(nearby([row],{...row,latitude:0.001}).length,1)
  assert.equal(nearby([row],{...row,latitude:0.003}).length,0)
  const confirmed=mutate(row,'confirm',{})
  assert.equal(confirmed.priority,55)
  assert.throws(()=>mutate(confirmed,'confirm',{}))
  assert.equal(mutate(row,'comments',{body:' Update '}).comments[0].body,'Update')
  assert.ok(csv([row]).includes("'=TEST"))
})
test('Worker returns a clean scenario for each viewer',async()=>{
  const call = (path,options)=>worker.fetch(new Request('https://test.invalid/api/'+path,options),{})
  const list = await (await call('issues')).json()
  assert.equal(list.length,9)
  assert.ok(list.every(row=>Date.parse(row.created_at)>Date.now()-5*86400000))
  assert.equal(new Set(list.map(x=>x.category)).size,6)
  const updated=await (await call('issues/1/confirm',{method:'POST'})).json()
  assert.equal(updated.confirmations,list[0].confirmations+1)
  assert.deepEqual(await (await call('issues')).json(),list)
  assert.equal((await call('issues',{method:'POST',body:'{}'})).status,400)
})

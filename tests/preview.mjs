// Exercise the production bundle and Worker together on loopback with no account.
import {createServer} from 'node:http'
import {readFile} from 'node:fs/promises'
import {extname} from 'node:path'
import worker from '../cloudflare_worker.js'
const root = new URL('../frontend/dist/',import.meta.url)
const types = {'.html':'text/html','.css':'text/css','.js':'text/javascript','.webmanifest':'application/manifest+json','.svg':'image/svg+xml'}
const ASSETS = {async fetch(request){
  const name = new URL(request.url).pathname.slice(1)||'index.html'
  const target = new URL(name,root)
  if(!target.href.startsWith(root.href)) return new Response(null,{status:404})
  try{return new Response(await readFile(target),{headers:{'Content-Type':types[extname(name)]||'application/octet-stream'}})}
  catch{return new Response(null,{status:404})}
}}
const local=createServer(async(req,res)=>{
  const request=new Request('http://127.0.0.1:'+local.address().port+req.url,{
    method:req.method,headers:req.headers,body:['GET','HEAD'].includes(req.method)?undefined:req,duplex:'half'})
  const out=await worker.fetch(request,{ASSETS})
  res.writeHead(out.status,Object.fromEntries(out.headers))
  res.end(Buffer.from(await out.arrayBuffer()))
})
local.listen(0,'127.0.0.1',()=>console.log('http://127.0.0.1:'+local.address().port))

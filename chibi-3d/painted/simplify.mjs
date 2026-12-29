// node simplify.mjs in.json out.json: fewer triangles, using only points that were already there (so paint and weights stay exact)
import {readFileSync,writeFileSync} from 'node:fs'
import {MeshoptSimplifier as S} from 'three/examples/jsm/libs/meshopt_simplifier.module.js'
await S.ready
const out={}
for(const [k,m] of Object.entries(JSON.parse(readFileSync(process.argv[2])))){
  const p=new Float32Array(m.p),a=new Float32Array(m.a),n=p.length/3,s=a.length/n
  const [f,e]=S.simplifyWithAttributes(new Uint32Array(m.f),p,3,a,s,m.w,null,m.target*3,m.error,[])
  out[k]={f:Array.from(f),e};
}
writeFileSync(process.argv[3],JSON.stringify(out))

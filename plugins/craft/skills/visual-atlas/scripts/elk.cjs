const ELK=require('../node_modules/elkjs/lib/elk.bundled.js')
const g=JSON.parse(require('fs').readFileSync(0,'utf8'))
const children=g.nodes.map(n=>({id:n.id,width:n.w,height:n.h,ports:[],layoutOptions:{'elk.portConstraints':'FIXED_SIDE'}}))
const edges=g.edges.map((e,i)=>{
 function end(id,k){
  if(!e.ports)return id
  const p={id:'__port'+i+'_'+k,width:0,height:0,layoutOptions:{'elk.port.side':({N:'NORTH',S:'SOUTH',E:'EAST',W:'WEST'})[e.ports[k]]}}
  children.find(n=>n.id===id).ports.push(p);return p.id
 }
 return {id:'__edge'+i,sources:[end(e.from,0)],targets:[end(e.to,1)]}
})
new ELK().layout({id:'__root',children,edges,layoutOptions:{'elk.algorithm':'layered','elk.direction':g.direction,'elk.edgeRouting':'ORTHOGONAL','elk.randomSeed':'1','elk.spacing.nodeNode':'58','elk.layered.spacing.nodeNodeBetweenLayers':String(g.gap)}}).then(r=>console.log(JSON.stringify(r))).catch(()=>process.exit(1))

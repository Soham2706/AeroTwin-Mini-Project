/* Tests the persistent render protocol with a stub DOM/Leaflet (no external tiles). */
const fs=require("fs"), vm=require("vm"), assert=require("assert");
const html=fs.readFileSync("frontend/live_widget/index.html","utf8");
const js=html.match(/<script>([\s\S]*?)<\/script>/)[1];
const no=()=>{};
const ctx=new Proxy({}, {get:(o,k)=>o[k]??no});
const elements=Object.fromEntries(["local","scene","map","mapNote","time","gps"].map(id=>[id,{
  id,hidden:false,textContent:"",width:0,height:0,getContext:()=>ctx,
  getBoundingClientRect:()=>({width:500,height:355})
}]));
let handler, script, mapCreations=0, markerUpdates=0, routeUpdates=0, messageTypes=[];
const parent={postMessage:m=>messageTypes.push(m.type)};
const window={parent,devicePixelRatio:1,addEventListener:(name,f)=>handler=f,L:{}};
const layers=new Set();
const map={fitBounds:no,invalidateSize:no,hasLayer:x=>layers.has(x),removeLayer:x=>layers.delete(x)};
let lines=0;
const L={
 map:()=>{mapCreations++;return map},
 tileLayer:()=>({addTo(){return this},on:no}),
 layerGroup:()=>({addTo(){return this},clearLayers:no}),
 polyline:()=>{const id=lines++;return {addTo(){return this},setLatLngs(){if(id===0)routeUpdates++}}},
 marker:()=>({addTo(target){if(target===map)layers.add(this);return this},setLatLng(){markerUpdates++}}),
 divIcon:x=>x,latLngBounds:()=>({pad(){return this}})
};
const document={body:{getBoundingClientRect:()=>({height:440})},getElementById:id=>elements[id],
 createElement:()=>({}),head:{appendChild:x=>script=x}};
vm.runInNewContext(js,{window,document,L,ResizeObserver:class{observe(){}},Math,Number});
assert(messageTypes.includes("streamlit:componentReady"));
const payload={route_key:"one",geo_route:[[15,74],[15.0001,74.0001]],geo_trail:[[15,74]],geo_position:[15,74],
local_route:[[0,0,1],[2,3,1]],local_trail:[[0,0,1]],position:[0,0,1],quaternion:[0,0,0,1],timestamp:0,obstacles:[],tiles:false,lighting:"day"};
const send=()=>handler({source:parent,data:{type:"streamlit:render",args:{payload}}});
send();assert.equal(elements.map.hidden,true);assert.equal(elements.time.textContent,"0.0 s");
payload.tiles=true;script.onload();
assert.equal(mapCreations,1);assert.equal(routeUpdates,1);assert.equal(markerUpdates,1);
payload.timestamp=2;payload.position=[2,3,1];payload.geo_position=[15.0001,74.0001];send();
assert.equal(mapCreations,1);assert.equal(routeUpdates,1);assert.equal(markerUpdates,2);
assert.equal(elements.time.textContent,"2.0 s");
console.log("Persistent map protocol and local fallback passed (stub DOM).");

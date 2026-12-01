import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';

const base = fs.readFileSync('viewer/static/app.js','utf8').replace(/\ninit\(\);\s*$/, '\n');
const extension = fs.readFileSync('viewer/static/address-query.js','utf8');
const answer = (reference=0x9e0925be, offset=10374) => ({status:0, selection:'house-number',
  requestedHouseNumber:5, queriedStreetID:256, reference, roadRecordOffset:offset, mapPoint:{x:534345,y:4859672}});
const deferred = () => {let resolve;const promise=new Promise(done=>{resolve=done;});return {promise,resolve};};

function harness(handler) {
  const nodes=new Map(), draws=[];
  function get(id) {
    if (!nodes.has(id)) nodes.set(id,{value:'',textContent:'',disabled:false,hidden:false,style:{},
      addEventListener(name,handler){this[name]=handler;},setAttribute(){},before(){},
      getBoundingClientRect:()=>({width:800,height:600}),getContext:()=>({save(){},restore(){},
        beginPath(){},arc(...v){draws.push(v);},fill(){},stroke(){}})});
    return nodes.get(id);
  }
  const context=vm.createContext({document:{getElementById:get,createElement:()=>({setAttribute(){}}),querySelectorAll:()=>[]},
    fetch:async(url,opts)=>({ok:true,json:async()=>await handler(url,JSON.parse(opts.body))}),setTimeout,clearTimeout});
  vm.runInContext(base+`
    drawMap=()=>{};
    selectItem=async(id)=>{state.itemId=id;};
    computeViewport=()=>({project:p=>({x:p.x/1000,y:p.y/10000})});
    state.itemId='member';state.discPath='/test.iso';
    mapCache.member={main:{name:'Monaco',points:[{x:1,y:1}],edges:[{recordOffset:10374},{recordOffset:10340}]}};
  `,context);
  vm.runInContext(extension+`
    globalThis.api={state,mapState,addressQuery,locateAddress,clearAddressQuery,selectItem,resetDiscView,drawMap};
  `,context);
  get('name-id-input').value='256';get('address-number').value='5';
  return {api:context.api,get,draws};
}

test('numbered query draws actual output point and selects exact road',async()=>{
  let sent;const h=harness(async(url,data)=>{sent=data;return answer();});
  await h.api.locateAddress();
  assert.deepEqual(sent,{streetIDs:[256],number:5,discPath:'/test.iso'});
  assert.equal(h.api.mapState.selectedEdge.index,0);
  assert.match(h.get('address-result').textContent,/0x9E0925BE/);
  assert.equal(h.draws.length,1);assert.equal(h.draws[0][0],534.345);
});
test('blank number uses fallback and its distinct road',async()=>{
  const h=harness(async(url,data)=>{assert.equal(data.number,0);return {...answer(0x9e09259c,10340),selection:'street-association'};});
  h.get('address-number').value='';await h.api.locateAddress();
  assert.equal(h.api.mapState.selectedEdge.index,1);assert.match(h.get('address-result').textContent,/no number/);
});
test('miss removes previous address marker and its road selection',async()=>{
  let calls=0;const h=harness(async()=>++calls===1?answer():{status:-1});
  await h.api.locateAddress();await h.api.locateAddress();
  assert.equal(h.api.addressQuery.result,null);assert.equal(h.api.mapState.selectedEdge,null);
  assert.match(h.get('address-result').textContent,/No matching/);
});
test('clear preserves a later manual road selection',async()=>{
  const h=harness(async()=>answer());await h.api.locateAddress();
  h.api.mapState.selectedEdge={name:'manual',index:2};h.api.clearAddressQuery();
  assert.equal(h.api.mapState.selectedEdge.name,'manual');
});
test('late response after member change is ignored',async()=>{
  const pending=deferred(),h=harness(async()=>pending.promise);
  const task=h.api.locateAddress();await h.api.selectItem('other');pending.resolve(answer());await task;
  assert.equal(h.api.addressQuery.result,null);assert.equal(h.get('address-result').textContent,'');
});
test('late response after reopening the same member is ignored',async()=>{
  const pending=deferred(),h=harness(async()=>pending.promise);
  const task=h.api.locateAddress();h.api.resetDiscView();h.api.state.itemId='member';pending.resolve(answer());await task;
  assert.equal(h.api.addressQuery.result,null);assert.equal(h.get('address-locate').disabled,false);
});
test('older query cannot replace newer query',async()=>{
  const pending=deferred();let calls=0;const h=harness(async()=>++calls===1?pending.promise:answer(0x9e09259c,10340));
  const first=h.api.locateAddress();await h.api.locateAddress();pending.resolve(answer());await first;
  assert.equal(h.api.addressQuery.result.reference,0x9e09259c);
});
test('editing query invalidates a pending response',async()=>{
  const pending=deferred(),h=harness(async()=>pending.promise);
  const task=h.api.locateAddress();h.get('address-number').input();pending.resolve(answer());await task;
  assert.equal(h.api.addressQuery.result,null);
});
test('errors restore the locate control and leave no old marker',async()=>{
  const h=harness(async()=>({error:'Unsupported side profile'}));await h.api.locateAddress();
  assert.match(h.get('address-result').textContent,/Unsupported side/);
  assert.equal(h.api.addressQuery.result,null);assert.equal(h.get('address-locate').disabled,false);
});
test('malformed numeric text never sends a query',async()=>{
  const h=harness(async()=>assert.fail('Unexpected request'));
  for (const value of ['5x','1.5','2147483648']) {
    h.get('address-number').value=value;await h.api.locateAddress();
    assert.match(h.get('address-result').textContent,/whole house number/);
  }
});

import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import test from 'node:test';

const sourcePath = process.env.REA_UI_SOURCE || 'viewer/static/app.js';
const original = fs.readFileSync(sourcePath, 'utf8');
assert.match(original, /\ninit\(\);\s*$/);
const source = original.replace(/\ninit\(\);\s*$/, '\n');

function deferred() {
  let resolve;
  const promise = new Promise(done => { resolve = done; });
  return {promise, resolve};
}

function harness(handler) {
  const elements = new Map();
  const get = id => {
    if (!elements.has(id)) elements.set(id, {value:'', hidden:false, disabled:false, textContent:'', innerHTML:'', style:{}});
    return elements.get(id);
  };
  const summaries = [];
  const context = vm.createContext({
    document: {getElementById:get, querySelectorAll:()=>[]},
    localStorage: {setItem(){}, getItem(){return null;}},
    setTimeout, clearTimeout, URLSearchParams,
    fetch: async (url, options) => ({ok:true,json:async()=>await handler(url,options)}),
    __summary: data => summaries.push(data.label),
    __reload: async()=>{},
  });
  vm.runInContext(source + `
    renderMapSummary = __summary;
    drawMap = () => {};
    renderNeighborNote = () => {};
    loadGroupsAndItems = async () => await __reload();
    globalThis.api = {state,mapState,mapCache,onOpenClick,loadMapTab,selectItem,loadNamesTab,
      ensureGlobalPois,resetDiscView:typeof resetDiscView==='function'?resetDiscView:null,
      get globalPois(){return globalPois;}};
  `,context);
  const api = context.api;
  get('iso-path').value = '/edited.iso';
  api.state.itemId = 'same-member';
  vm.runInContext('ensureGlobalPois = () => {};',context);
  return {api,get,summaries,context};
}

const disc = {path:'/edited.iso',memberCount:5955,sizePretty:'4.7 GB',verifiedMD5Count:9};
const ready = {disc,busy:false,error:null,message:'Verified'};

test('opening another ISO with the same member ID fetches its new geometry', async()=>{
  let current = 'original';
  const requests = [];
  const h = harness(async url=>{
    requests.push(url);
    if (url==='/api/open') {current='edited';return {started:true};}
    if (url==='/api/state') return ready;
    if (url.endsWith('/geometry')) return {label:current};
    if (url.endsWith('/neighbor-names')) return {names:[],note:''};
    throw new Error(url);
  });
  h.context.__reload = async()=>{h.api.state.itemId='same-member';await h.api.loadMapTab();};
  await h.api.loadMapTab();
  await h.api.onOpenClick();
  assert.deepEqual(h.summaries,['original','edited']);
  assert.equal(requests.filter(url=>url.endsWith('/geometry')).length,2);
});

if (!process.env.REA_UI_BASELINE_ONLY) {
  test('a failed image open preserves the previous valid selection and geometry', async()=>{
    const h = harness(async url=>url==='/api/open'?{started:true}:{...ready,error:'Invalid image'});
    h.api.state.currentItem={name:'original'};
    h.api.mapCache['same-member']={main:{label:'original'}};
    await h.api.onOpenClick();
    assert.equal(h.api.state.currentItem.name,'original');
    assert.equal(h.api.mapCache['same-member'].main.label,'original');
    assert.equal(h.api.state.discEpoch,0);
    assert.equal(h.get('open-btn').disabled,false);
    assert.equal(h.get('busy-spinner').hidden,true);
  });

  test('late old-image geometry cannot overwrite the current summary or cache', async()=>{
    const old = deferred();let reads=0;
    const h = harness(async url=>{
      if (url.endsWith('/geometry')) return ++reads===1?await old.promise:{label:'edited'};
      if (url.endsWith('/neighbor-names')) return {names:[],note:''};
      throw new Error(url);
    });
    const first=h.api.loadMapTab();
    h.api.resetDiscView();h.api.state.itemId='same-member';
    await h.api.loadMapTab();old.resolve({label:'original'});await first;
    assert.deepEqual(h.summaries,['edited']);
    assert.equal(h.api.mapCache['same-member'].main.label,'edited');
  });

  test('late old-image neighbor discovery cannot overwrite the current neighbors', async()=>{
    const old = deferred();let discoveries=0;
    const h = harness(async url=>{
      if (url.endsWith('/geometry')) return {label:'current'};
      if (url.endsWith('/neighbor-names')) return ++discoveries===1?await old.promise:{names:[],note:'edited'};
      throw new Error(url);
    });
    const first=h.api.loadMapTab();
    while (!discoveries) await new Promise(done=>setImmediate(done));
    h.api.resetDiscView();h.api.state.itemId='same-member';
    await h.api.loadMapTab();old.resolve({names:['old-neighbor'],note:'original'});await first;
    assert.equal(h.api.mapCache['same-member'].neighborNote,'edited');
    assert.deepEqual(Array.from(h.api.mapCache['same-member'].neighborNames),[]);
  });

  test('late old-image POIs cannot replace current-image POIs', async()=>{
    const old=deferred();let calls=0;
    const h=harness(async()=>++calls===1?await old.promise:{available:true,pois:['edited']});
    const first=h.api.ensureGlobalPois();h.api.resetDiscView();
    await h.api.ensureGlobalPois();old.resolve({available:true,pois:['original']});await first;
    assert.deepEqual(Array.from(h.api.globalPois),['edited']);
  });

  test('late selected-item metadata cannot repopulate a new image selection', async()=>{
    const old=deferred();const h=harness(async()=>await old.promise);
    const first=h.api.selectItem('same-member');h.api.resetDiscView();
    h.api.state.itemId='same-member';
    old.resolve({item:{name:'original',size:1}});await first;
    assert.equal(h.api.state.currentItem,null);
  });

  test('late names cannot render into a new image', async()=>{
    const old=deferred();const h=harness(async()=>await old.promise);
    const first=h.api.loadNamesTab();h.api.resetDiscView();h.api.state.itemId='same-member';
    h.get('names-body').innerHTML='edited';old.resolve({tables:[]});await first;
    assert.equal(h.get('names-body').innerHTML,'edited');
  });

  test('reopening the same path also invalidates prior map data', async()=>{
    let image=0;
    const h=harness(async url=>{
      if (url==='/api/open') {image++;return {started:true};}
      if (url==='/api/state') return ready;
      if (url.endsWith('/geometry')) return {label:'generation'+image};
      if (url.endsWith('/neighbor-names')) return {names:[],note:''};
      throw new Error(url);
    });
    h.context.__reload=async()=>{h.api.state.itemId='same-member';await h.api.loadMapTab();};
    await h.api.onOpenClick();await h.api.onOpenClick();
    assert.deepEqual(h.summaries,['generation1','generation2']);
    assert.equal(h.api.state.discEpoch,2);
  });
}

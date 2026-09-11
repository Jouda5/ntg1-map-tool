import json, math, sys
import numpy as np
class cKDTree:
    def __init__(self, points): self.points=points
    def query(self, points):
        distances=[]; indexes=[]
        for block in np.array_split(points,max(1,len(points)//100)):
            squared=((block[:,None,:]-self.points[None,:,:])**2).sum(axis=2)
            idx=squared.argmin(axis=1)
            indexes.extend(idx);distances.extend(np.sqrt(squared[np.arange(len(block)),idx]))
        return np.array(distances),np.array(indexes)

inventory=json.load(open('outputs/projection-inventory.json'))
for region,member in [('monaco','MO00'),('vatican','VA01')]:
    import os
    if not os.path.exists(f'work/osm-{region}.json'): continue
    osm=json.load(open(f'work/osm-{region}.json'))
    nodes={}
    for way in osm['elements']:
        if way.get('tags',{}).get('highway') in ['footway','steps','path','cycleway','construction','proposed']: continue
        for nid,p in zip(way['nodes'],way['geometry']): nodes[nid]=(p['lon'],p['lat'])
    coords=np.array(list(nodes.values())); ids=list(nodes)
    sample=next(s for s in inventory['samples'] if member in s['name'])
    native=np.array([p[:2] for p in sample['points']])
    metric=np.array([111320*math.cos(math.radians(coords[:,1].mean())),111320])
    tree=cKDTree(coords*metric)
    predicted=native*np.array([1/72000,9e-6])
    for i in range(4):
        dist,idx=tree.query(predicted*metric)
        good=dist<15
        print(region,i,'all nearest percentiles',np.percentile(dist,[0,25,50,75,95,100]),'under15',sum(good))
        for axis in range(2):
            fit=np.polyfit(native[good,axis],coords[idx[good],axis],1)
            print('axis',axis,'scale offset',fit)
            predicted[:,axis]=native[:,axis]*fit[0]+fit[1]
    print('examples',[(sample['points'][i],ids[idx[i]],coords[idx[i]].tolist(),dist[i]) for i in np.argsort(dist)[:5]])

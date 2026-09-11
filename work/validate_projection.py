"""Compare fixed ED722 angular coordinates with independent OSM road graphs.
No fitting is performed. All nearest-junction errors, including outliers, are kept.
"""
import json, math, hashlib, itertools
from pathlib import Path
from collections import defaultdict
import numpy as np
from PIL import Image, ImageDraw

REGIONS=[('Monaco','osm-monaco.json',['MO00'],(43.725,7.41,43.75,7.44)),
 ('Vatican','osm-vatican.json',['VA01'],(41.899,12.442,41.907,12.46)),
 ('Krumlov','osm-validation-regions.json',['CZ00','CZ02'],(48.805,14.305,48.815,14.325)),
 ('Lerwick','osm-validation-regions.json',['UK00'],(60.145,-1.16,60.16,-1.14)),
 ('Turku','osm-validation-regions.json',['FI00','FI03','FI04','FI09'],(60.445,22.26,60.455,22.28)),
 ('Paris','osm-validation-regions.json',['FRDX'],(48.85,2.34,48.86,2.36))]
inventory=json.loads(Path('outputs/projection-inventory.json').read_text())
report={'formula':{'longitude_per_x':1/72000,'latitude_per_y':9e-6,'offset':[0,0]},'fitted':False,'regions':[]}
controls=[]
figure=Image.new('RGB',(1800,1100),'white')
def stats(values):
    return dict(zip(['median','p95','max'],np.percentile(values,[50,95,100]).tolist())) if values else None
for region,filename,members,box in REGIONS:
    raw=Path('work',filename).read_bytes(); osm=json.loads(raw)
    positions={}; adj=defaultdict(set); names=defaultdict(set)
    for way in osm['elements']:
        if way.get('tags',{}).get('highway') not in ['motorway','motorway_link','trunk','trunk_link','primary','primary_link','secondary','secondary_link','tertiary','tertiary_link','residential','unclassified','service','living_street']:continue
        for nid,p in zip(way['nodes'],way['geometry']):
            positions[nid]=np.array([p['lon'],p['lat']]); names[nid].add(way['tags'].get('name',str(way['id'])))
        for a,b in zip(way['nodes'],way['nodes'][1:]):adj[a].add(b);adj[b].add(a)
    def inside(p): return box[1]<p[0]<box[3] and box[0]<p[1]<box[2]
    ids=[i for i in positions if len(adj[i])>=3 and inside(positions[i])]
    metric=np.array([111320*math.cos(math.radians((box[0]+box[2])/2)),111320])
    coordinates=np.array([positions[i] for i in ids])
    rows=[];seen=set(); accepted=[]
    for sample in inventory['samples']:
        if not any('_'+m+'_1.' in sample['name'] for m in members):continue
        nadj=defaultdict(set)
        points=sample['points']
        for a,b in sample['edges']:
            if points[a][:2]!=points[b][:2]:nadj[a].add(b);nadj[b].add(a)
        for i,p in enumerate(points):
            geo=np.array(p[:2])*[1/72000,9e-6]
            if len(nadj[i])<3 or not inside(geo) or tuple(p[:2]) in seen:continue
            seen.add(tuple(p[:2]))
            distances=np.linalg.norm((coordinates-geo)*metric,axis=1)
            order=np.argsort(distances); j=order[0]; osmID=ids[j]
            def directions(center,ends):
                return sorted(math.atan2(*((end-center)*metric)[::-1]) for end in ends)
            a=directions(geo,[np.array(points[n][:2])*[1/72000,9e-6] for n in nadj[i]])
            b=directions(positions[osmID],[positions[n] for n in adj[osmID]])
            angle=None
            if len(a)==len(b) and len(a)<=5:
                angle=min(max(abs(math.atan2(math.sin(x-y),math.cos(x-y))) for x,y in zip(a,perm)) for perm in itertools.permutations(b))*180/math.pi
            row={'member':sample['name'],'native':p[:2],'section_offset':p[2],'record_offset':p[3],
                 'iso_offset':sample['offset']+p[3],'osm_node':osmID,'osm_lon_lat':positions[osmID].tolist(),
                 'names':sorted(names[osmID]),'error_metres':float(distances[j]),'second_nearest_metres':float(distances[order[1]]),
                 'max_branch_angle_degrees':angle,'degree':len(a),'osm_degree':len(b)}
            # A deliberately explicit geometric correspondence filter; not surveyed truth.
            row['control_candidate']=bool(distances[j]<10 and distances[order[1]]>20 and angle is not None and angle<25)
            rows.append(row)
            if row['control_candidate']:accepted.append(row);controls.append(dict(region=region,**row))
    r={'name':region,'bbox':box,'source':filename,'sha256':hashlib.sha256(raw).hexdigest(),'osm_timestamp':osm['osm3s']['timestamp_osm_base'],
       'junction_count':len(rows),'nearest_junction_error_metres':stats([r['error_metres'] for r in rows]),
       'control_count':len(accepted),'control_error_metres':stats([r['error_metres'] for r in accepted]),'junctions':rows}
    report['regions'].append(r)
    all_vertices=[(p,way['id'],way.get('tags',{}).get('highway')) for way in osm['elements'] for p in way.get('geometry',[])]
    all_coordinates=np.array([[p['lon'],p['lat']] for p,_,_ in all_vertices])
    r['largest_outlier_diagnostics']=[]
    for row in sorted(rows,key=lambda r:r['error_metres'],reverse=True)[:3]:
        geo=np.array(row['native'])*[1/72000,9e-6]
        distances=np.linalg.norm((all_coordinates-geo)*metric,axis=1);nearest=int(distances.argmin())
        p,way,kind=all_vertices[nearest]
        r['largest_outlier_diagnostics'].append({'native':row['native'],'nearest_road_junction_metres':row['error_metres'],
          'nearest_any_highway_vertex_metres':float(distances[nearest]),'osm_way':way,'highway':kind})
    print(region,r['junction_count'],r['nearest_junction_error_metres'],'controls',r['control_count'],r['control_error_metres'])
    panel=Image.new('RGB',(600,550),'#101922');draw=ImageDraw.Draw(panel)
    def merc(p):return np.array([math.radians(p[0]),math.log(math.tan(math.pi/4+math.radians(p[1])/2))])
    lo=merc([box[1],box[0]]);hi=merc([box[3],box[2]])
    scale=min(560/(hi[0]-lo[0]),470/(hi[1]-lo[1]));center=(lo+hi)/2
    def xy(p):
        v=(merc(p)-center)*scale
        return (300+v[0],295-v[1])
    for way in osm['elements']:
        pts=way.get('geometry',[])
        if len(pts)>1 and any(inside([p['lon'],p['lat']]) for p in pts):
            draw.line([xy([p['lon'],p['lat']]) for p in pts],fill='#b0b0b0',width=3)
    for sample in inventory['samples']:
        if not any('_'+m+'_1.' in sample['name'] for m in members):continue
        for a,b in sample['edges']:
            pa=np.array(sample['points'][a][:2])*[1/72000,9e-6];pb=np.array(sample['points'][b][:2])*[1/72000,9e-6]
            if inside(pa) or inside(pb):draw.line([xy(pa),xy(pb)],fill='#00d8ec',width=1)
    for row in accepted:
        x,y=xy(row['osm_lon_lat']);draw.ellipse((x-4,y-4,x+4,y+4),outline='#ff60df',width=1)
    draw.rectangle((0,0,600,47),fill='#101922')
    draw.text((15,8),region+' | fixed ED722 transform; no fit',fill='white')
    draw.text((15,25),'Gray: OSM   Cyan: decoded straight links   Pink: control candidates',fill='white')
    draw.rectangle((0,529,600,550),fill='#101922')
    draw.text((15,535),'OSM contributors (ODbL) | OSM '+osm['osm3s']['timestamp_osm_base'],fill='white')
    index=len(report['regions'])-1;figure.paste(panel,((index%3)*600,(index//3)*550))
report['controls']=controls
report['interpretation']='Nearest graph-junction comparison with fixed constants. Control candidates are filtered by distance, ambiguity and branch directions; conditional errors are not unbiased accuracy estimates or surveyed matches. All outliers retained.'
Path('outputs/projection-validation.json').write_text(json.dumps(report,indent=2))
figure.save('outputs/projection-validation.png')

import itertools
import math
import unittest
from precision_ordering_probe import raw_links,simple_path_certificate,last_turn_bounds


class OrderingTests(unittest.TestCase):
    def test_real_au06_physical_descriptor_order(self):
        node={'record':{'coordinateWords':2,'recordOffset':395554,
                       'words':[14045,35209,20011,52904,366,52751,43124,34560,36935,42299,33107,5711]},
              'metadata_words':[],'tail_words':[]}
        r=raw_links(node)
        self.assertEqual([x['local_descriptor'] for x in r],[395558,395560,395564])
        self.assertEqual([x['tag'] for x in r],[0x4000,0xc000,0xc000])
        node['record']['words'][-1]=0x8001
        with self.assertRaises(ValueError):raw_links(node)

    def test_reverse_branch_can_still_have_unique_simple_path(self):
        edges={10:{'from':-1,'to':0},11:{'from':0,'to':1},12:{'from':1,'to':2},
               13:{'from':2,'to':3},14:{'from':2,'to':4},15:{'from':4,'to':5},16:{'from':5,'to':2}}
        nodes={i:{'incident_descriptors':[d for d,e in edges.items() if i in (e['from'],e['to'])],
                  'record':{'recordOffset':i*10}} for i in range(6)}
        certificate=simple_path_certificate([0,1,2],[11,12],10,13,nodes,edges)
        self.assertTrue(certificate['unique_simple_boundary_excluding_path'])
        # Independent enumeration: the extra cycle at node 2 cannot reach the
        # leaf 0 without revisiting 2. It is not an alternative simple route.
        paths=[]
        def visit(n,path):
            if n==0:paths.append(path);return
            for d,e in edges.items():
                if d in (10,13) or n not in (e['from'],e['to']):continue
                nxt=e['to'] if n==e['from'] else e['from']
                if nxt not in path:visit(nxt,path+[nxt])
        visit(2,[2]);self.assertEqual(paths,[[2,1,0]])
        nodes[1]['incident_descriptors'].append(99)
        with self.assertRaises(ValueError):simple_path_certificate([0,1,2],[11,12],10,13,nodes,edges)

    def test_last_turn_encloses_shared_vertex_samples(self):
        pts=[dict(x=x,y=y) for x,y in [(100,4825000),(106,4825004),(109,4825008)]]
        bound=last_turn_bounds(pts)
        cells=[[(p['x']+dx,p['y']+dy) for dx,dy in itertools.product((-.5,0,.5),repeat=2)] for p in pts]
        for p in itertools.product(*cells):
            vec=[]
            for a,b in zip(p,p[1:]):
                sx=111195/72000*math.cos(math.radians((a[1]+b[1])/2*9e-6))
                vec.append(((b[0]-a[0])*sx,(b[1]-a[1])*111195*9e-6))
            a,b=vec;angle=abs(math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0],a[0]*b[0]+a[1]*b[1])))
            self.assertLessEqual(bound['lower'],angle);self.assertGreaterEqual(bound['upper'],angle)


if __name__=='__main__':unittest.main()

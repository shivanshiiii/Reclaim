import sys,unittest,base64
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parents[1]/'services/matching-service'),str(Path(__file__).parents[1]/'scripts')]
from engine import rank,rank_pair,cosine,edit_distance,embed,distance
from evaluate import listing,photo
class EngineTests(unittest.TestCase):
    def setUp(self):
        self.a=listing(2,'LOST',0);self.b=listing(2,'FOUND',1)
        for x,v in [(self.a,0),(self.b,1)]:x['embedding']=embed(x['text'],[base64.b64encode(photo(2,v)).decode()])
    def test_cosine(self):
        self.assertAlmostEqual(cosine([1,0],[1,0]),1);self.assertEqual(cosine([1,0],[0,1]),0)
    def test_dimensions(self):
        self.assertEqual(len(self.a['embedding']['text']),384);self.assertEqual(len(self.a['embedding']['images'][0]),512)
    def test_missing(self):
        self.b['embedding']['images']=[];r=rank_pair(self.a,self.b);self.assertIsNone(r['components']['image']);self.assertTrue(0<=r['score']<=1)
    def test_near(self):self.assertAlmostEqual(distance(self.a,self.b),0)
    def test_far(self):
        self.b['lat']=0;self.assertIsNone(rank_pair(self.a,self.b))
    def test_temporal(self):
        self.b['time']=self.a['time']-2*86400000;self.assertIsNone(rank_pair(self.a,self.b))
    def test_topk(self):
        self.assertEqual(len(rank(self.a,[self.b,self.b],1)),1)
    def test_fuzzy(self):self.assertEqual(edit_distance('wallet','walet'),1)
    def test_attributes(self):self.assertEqual(rank_pair(self.a,self.b)['components']['attributes'],1)
    def test_status_type(self):
        self.b['type']='LOST';self.assertIsNone(rank_pair(self.a,self.b))
    def test_score(self):self.assertTrue(0<=rank_pair(self.a,self.b)['score']<=1)
if __name__=='__main__':unittest.main()

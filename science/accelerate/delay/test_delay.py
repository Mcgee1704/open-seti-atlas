import os, unittest
import numpy as np
from delay import Search,features

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=Search(os.environ['DELAY_LIB'],2)

    def test_linear(self):
        for n in [8,17,255,2048,8191]:
            x=np.random.default_rng(42).normal(size=n)
            y=x-x.mean()
            expected=np.correlate(y,y,'full')[n:n+n//2]/(y.var()*np.sqrt(n-np.arange(1,n//2+1)))
            for direct in [True,False]:
                np.testing.assert_allclose(self.engine.scores(x,direct),expected,atol=1e-10)

    def test_no_wrap(self):
        x=np.zeros(129)
        x[[0,128]]=1
        self.assertLess(abs(self.engine.scores(x)[0]),1)

    def test_integer_overflow(self):
        x=np.array([[-128,-128,0,0],[0,0,127,-128],[0,0,0,0]],dtype=np.int8)
        a,b=features(x)
        np.testing.assert_allclose(a,np.log1p([32768.,32513.,0.]))
        np.testing.assert_allclose(b,[1,-1,0])

    def test_rejection(self):
        for x in [np.ones(8),np.ones(7),np.r_[np.arange(10),np.nan]]:
            with self.assertRaises(ValueError): self.engine.scores(x)
        with self.assertRaises(ValueError):features(np.ones((10,4)))
        with self.assertRaises(ValueError):features(np.ones((10,3),dtype=np.int8))

    def test_delay(self):
        v=np.random.default_rng(1).normal(size=1024)
        for sign in (-1,1):
            x=np.r_[v,np.zeros(300),sign*v,np.zeros(400)]
            q=self.engine.scores(x)
            self.assertEqual(np.abs(q).argmax()+1,1324)
            self.assertEqual(np.sign(q[1323]),sign)
if __name__=='__main__':unittest.main()

import os,unittest
import numpy as np
from delay import features
from paired import pair,predictor,measure,Native,ORDER

class PairTests(unittest.TestCase):
    def setUp(self):
        self.engine=Native(os.environ['DELAY_LIB'],2)
        self.data=np.random.default_rng(128).integers(-128,128,(8208,4),dtype=np.int8)

    def test_features(self):
        a=self.data[::-1]
        np.testing.assert_allclose(self.engine.features(a),features(a),atol=1e-14)
        np.testing.assert_allclose(self.engine.measure(a),self.engine.measure(a,True),atol=1e-10)

    def test_control_only(self):
        x=self.data
        y=x[::-1]
        p=pair(self.engine,x,y)
        np.testing.assert_array_equal(p['coefficients'],predictor(y))
        np.testing.assert_allclose(p['off_raw'],self.engine.measure(y[ORDER:]))
        self.assertEqual(p['on_filtered'].shape,(2,4096))

    def test_constant_branch(self):
        x=self.data.copy()
        x[:,2:]=x[:,:2]
        q=measure(self.engine,x)
        self.assertTrue(q[0].any())
        self.assertFalse(q[1].any())
        with self.assertRaises(ValueError):measure(self.engine,x*0)

    def test_invalid(self):
        with self.assertRaises(ValueError):predictor(self.data*0)
        with self.assertRaises(ValueError):pair(self.engine,self.data,self.data[:-1])
        with self.assertRaises(ValueError):pair(self.engine,self.data.astype(float),self.data)

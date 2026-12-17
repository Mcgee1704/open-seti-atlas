"""Compute a second, complete frequency grid using a half-bin phase rotation."""

import numpy as np
from extension import RATES, WIDTH
from gpu125 import GPU125
from neighbours import require


class Shifted(GPU125):
    def __init__(self, tmp):
        super().__init__(tmp)
        # u = t/T - 1/2. A constant phase has no effect on either power.
        for step in (b"step", b"steps"):
            base = step + b"?mul(x,rot(-3.141592653589793f*(float)" + step + b"*u*u)):x"
            new = b"mul(x,rot(-3.141592653589793f*((float)" + step + b"*u*u+u)))"
            require(self.source.count(base) == 1, "Review phase source")
            self.source = self.source.replace(base, new)


def best_half(bank, mean):
    require(
        bank.shape == (len(RATES), len(mean))
        and np.isfinite(mean).all()
        and (mean > 0).all(),
        "Expected every shifted rate and original mean",
    )
    which = bank["peak"].argmax(axis=0)
    top = bank[which, np.arange(len(mean))]
    require(
        (top["at"] >= 0).all()
        and (top["at"] < WIDTH).all()
        and np.isfinite(top["peak"]).all(),
        "Invalid shifted fits",
    )
    return np.stack((top["peak"] / mean, top["at"] + 0.5, RATES[which]))

"""Small deterministic implementation checks; no source or TEST records read."""
import numpy as np
from experiment import Neural, choose_threshold, alert_metrics

rng = np.random.default_rng(9)
x = rng.normal(size=(5, 4)).astype(np.float32)
y = np.arange(5)
weights = np.array([1, 2, 3, 4, 5], dtype=np.float32)
for family in ("ANN", "CNN"):
    net = Neural(family, 4)
    analytic = net.gradients(x, y, weights)
    def loss():
        p = net.forward(x)[-1]
        return -(weights * np.log(p[np.arange(len(y)), y])).sum() / weights.sum()
    for p, grad in zip(net.params, analytic):
        for index in np.ndindex(p.shape):
            value = p[index]
            p[index] = value + .001
            fplus = loss()
            p[index] = value - .001
            fminus = loss()
            p[index] = value
            np.testing.assert_allclose(grad[index], (fplus-fminus)/.002,
                                       atol=.002, rtol=.025)
    np.testing.assert_allclose(net.predict_proba(x).sum(axis=1), 1, atol=1e-6)
# All possible nonzero alerts violate the FPR constraint.
p = np.array([[.2,.2,.2,.2,.2],[.2,.2,.2,.2,.2]], dtype=np.float32)
labels = np.array([0,1])
t = choose_threshold(labels,p)
assert alert_metrics(labels,p,t)["hardware_recall"] == 0
assert alert_metrics(labels,p,t)["fpr"] == 0
print("ANN/CNN weighted gradients, probability normalization and sentinel checked")

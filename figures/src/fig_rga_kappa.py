"""Fig. 2: apparent RGA lambda11 of the partially decoupled plant vs. grade kappa
(Proposition 1, steady state, kappa12 = kappa21 = kappa).  Level 1: static gains
of the factory kit (factory_ref/, 6 Nov 2026).  Level 3: common 3-cm heat sink, one pad
per tab (NB05 E1/E2, 17 Nov 2026); 2 pads (18 Nov), 4 pads (20 Nov 2026). All measured."""
import os, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.linewidth": 0.6,
                     "pdf.fonttype": 42})
K11, K12, K21, K22 = 0.766, 0.133, 0.328, 0.404      # factory kit, 6 Nov 2026, degC/%
phi1 = K12 * K21 / (K11 * K22)
def lam_app(phi, k):
    pa = phi * (1 - k) ** 2 / ((1 - k * phi) ** 2)
    return 1 / (1 - pa)
k = np.linspace(0, 1, 201)
fig, ax = plt.subplots(figsize=(3.4, 2.1))
ax.plot(k, lam_app(phi1, k), color="#1f4e79", lw=1.4,
        label=rf"F, factory ($\lambda_{{11}}={1/(1-phi1):.2f}$)")
K4 = (0.4260, 0.1463, 0.3269, 0.2266)            # NB05 C4: common sink, 4 pads (20 Nov 2026)
phi4 = K4[1] * K4[2] / (K4[0] * K4[3])
ax.plot(k, lam_app(phi4, k), color="#5a8f3c", lw=1.4, ls="-.",
        label=rf"C4, 4 pads ($\lambda_{{11}}={1/(1-phi4):.2f}$)")
K2 = (0.4375, 0.1817, 0.3816, 0.2434)            # NB05 C2: common sink, 2 pads (18 Nov 2026)
phi2 = K2[1] * K2[2] / (K2[0] * K2[3])
ax.plot(k, lam_app(phi2, k), color="#d4892a", lw=1.4, ls="--",
        label=rf"C2, 2 pads ($\lambda_{{11}}={1/(1-phi2):.2f}$)")
K3 = (0.4264, 0.1476, 0.3951, 0.1977)            # NB05 C1: common sink, 1 pad (17 Nov 2026)
phi3 = K3[1] * K3[2] / (K3[0] * K3[3])
ax.plot(k, lam_app(phi3, k), color="#b03a2e", lw=1.4,
        label=rf"C1, 1 pad ($\lambda_{{11}}={1/(1-phi3):.2f}$)")
ax.set_yscale("log"); ax.set_xlim(0, 1); ax.set_ylim(0.95, 4)
ax.set_yticks([1, 1.5, 2, 3, 4]); ax.set_yticklabels(["1", "1.5", "2", "3", "4"])
ax.set_xlabel(r"decoupling grade $\kappa$ ($\kappa_{12}=\kappa_{21}$)")
ax.set_ylabel(r"apparent $\lambda_{11}^{a}(0)$")
ax.grid(alpha=0.3, lw=0.4); ax.legend(frameon=False, fontsize=6.5)
fig.tight_layout(pad=0.3)
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fig_rga_kappa.pdf"))
print("phi1", phi1, "lambda11", 1 / (1 - phi1))

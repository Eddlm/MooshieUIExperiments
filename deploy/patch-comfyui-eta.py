"""Scale the injected re-noise of the stochastic samplers by 0.3.

MooshieUI never passes `eta` or `s_noise` to the sampler, so k-diffusion's
defaults (`eta=1.`, `s_noise=1.`) are exactly what runs — the maximum, where
the first-step injection is strongest (5.75 sigma at 40 steps / karras, and
39.4% of the local sigma at step 0). This patch scales only `s_noise`, the
pure multiplier on the injected noise std, so the sigma ladder and the
sampler's step bookkeeping are untouched; `eta` stays at 1.0. `lcm` is
intentionally excluded: consistency models are trained with that noise.

It fails the image build loudly when a ComfyUI bump moves one of these
functions, instead of silently reverting to the old defaults.
"""

from __future__ import annotations

import pathlib
import re
import sys

SCALE = "0.3"

STOCHASTIC_SAMPLERS = [
    "euler_ancestral",
    "euler_ancestral_RF",
    "euler_ancestral_cfg_pp",
    "dpm_2_ancestral",
    "dpm_2_ancestral_RF",
    "dpmpp_2s_ancestral",
    "dpmpp_2s_ancestral_RF",
    "dpmpp_2s_ancestral_cfg_pp",
    "dpmpp_sde",
    "dpmpp_sde_gpu",
    "dpmpp_2m_sde",
    "dpmpp_2m_sde_heun",
    "dpmpp_2m_sde_gpu",
    "dpmpp_2m_sde_heun_gpu",
    "dpmpp_3m_sde",
    "dpmpp_3m_sde_gpu",
    "res_multistep_ancestral",
    "res_multistep_ancestral_cfg_pp",
    "er_sde",
    "exp_heun_2_x0_sde",
    "seeds_2",
    "seeds_3",
    "sa_solver",
    "sa_solver_pece",
]


def main() -> None:
    target = pathlib.Path(
        sys.argv[1] if len(sys.argv) > 1 else "/opt/comfyui/comfy/k_diffusion/sampling.py"
    )
    with open(target, encoding="utf-8", newline="") as handle:
        source = handle.read()

    patched: list[str] = []
    already: list[str] = []
    missing: list[str] = []

    for name in STOCHASTIC_SAMPLERS:
        def_line_match = re.search(rf"(?m)^def sample_{re.escape(name)}\(.*$", source)
        if def_line_match is None:
            missing.append(name)
            continue
        def_line = def_line_match.group(0)
        if f"s_noise={SCALE}" in def_line:
            already.append(name)
            continue
        new_line, replaced = re.subn(r"s_noise=1\.[0-9]*", f"s_noise={SCALE}", def_line, count=1)
        if replaced == 0:
            missing.append(name)
            continue
        source = source.replace(def_line, new_line, 1)
        patched.append(name)

    if missing:
        sys.exit(
            "patch-comfyui-eta: no s_noise default on: "
            + ", ".join(missing)
            + " - ComfyUI moved these samplers; update deploy/patch-comfyui-eta.py"
        )

    with open(target, "w", encoding="utf-8", newline="") as handle:
        handle.write(source)
    print(
        f"patch-comfyui-eta: s_noise={SCALE} on {len(patched)} functions"
        f" ({len(already)} already scaled)"
    )


if __name__ == "__main__":
    main()

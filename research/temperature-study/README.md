# Temperature study: tooling (development, not preregistered)

Tooling to run campaign-v6 instances at another simulator temperature, and to carry a network's learned memories
from a 27 °C run into a run at another temperature. Nothing here is preregistered. The v6 code is run unchanged
from its frozen trees; these scripts only wrap it.

## Trees and environment

- Frozen code: the v6 freeze commit `08a14148` (on `main`; the branch `research/campaign-v6-freeze` cited by the v6
  report was not present on the remote when this tooling was written, so the commit is named directly) (stage D: `stage_d6.py`, `stage_d7.py`, `indeck_noise4.py`);
  noise tree `458bc7a6` (stage N: `controls4.py`); inverter kit `d599300d`. Each a clean checkout; the SKY130 models
  at `1232782c` cloned into each tree's `research/circuit/pdk` (`fetch_pdk.sh`).
- `envcheck_layered4.py` of the freeze must pass: Python 3.13.18, numpy 2.3.5, ngspice 42 (Ubuntu 24.04
  `ngspice 42+ds-3build1`, `/usr/bin/ngspice` sha256 `820658317b0b5403…`), Lean 4.35.0 (`bin/lean` sha256
  `bf8d54e4…`), the PDK commit.
- The Lean kernel library: `campaign.build_kernel(DIR)` of the freeze (17 s).

## Scripts

| Script | What it does |
|---|---|
| `krwrap.py` | Runs one frozen script with `temp=T` and/or `preset=FILE` applied to the one function that builds every deck (`deck.build`), through an import hook in that process. Without options the script is not wrapped. Logs every wrapped build. |
| `tchain.py` | One instance at one temperature: `chain` (stage D: deck, inverters, D, v5, seal, with campaign.py's argv), `n0` (noiseless training run, optionally from a preset: arms A and C), `readonly` (arm B), `check` (every deck under a folder carries exactly one `.option temp=T` line with the requested value; writes `TEMP_CHECK.json`). At 27 °C without a preset the frozen scripts run unwrapped. Failures are recorded, never retried; no option or stop point is changed. |
| `readonly.py` | Arm B: the network built exactly as `controls4.stagen` builds it (round 0), then only the test slots (all write gates closed), `passes` times. Writes `readonly_record.json` (with the end charges on each `sum` node) and the trace. |
| `transfer.py` | The memories at the end of a run (`u = vmem - sum` per port, from `trace.raw`) as a preset (`kr-preset/1`), and the one-step correction measured at the target temperature (below). |
| `mmcheck.py` | Prints per-instance mismatch model parameters (vth0, u0, toxe) of chosen transistors for the same deck at several temperatures, and the operating vth as a positive control. Exit 1 if a model parameter differs. |
| `analyze_t.py` | One run against the relevant prediction: A against the prediction made at T; B and C against the 27 °C seal. Letters, cell bits, outputs, v6 timing margin per F read (`min(arrivals) + 20000 - latch`), u drift against the trained run, and for lesson slots the writes that moved u by at least `write_mV`. `selftest` runs synthetic cases (all agree, flipped output, wrong word, missing run, failed run, missing read). |
| `arms_smoke.sh` | The pilot's first sequence for one temperature: B probe, correction (u fixed), B, C, then A (stage D + N0). |
| `arms_bc.sh` | Arms B and C at one temperature, both transfer variants: probe, corrections (ii) and (i), B and C for each, the charge check. |

## The memory transfer

### What u is (netlist lines of the flattened v6 deck, port 1 of cell c1_0)

The stored state of a port is `u = v(vmem) - v(sum)` (`instrument.CalNetwork.measure_u`), the voltage across the
storage capacitor:
```
c.xc1_0.x1.cf xc1_0.x1.sum xc1_0.vmem1 {cf0}                       cf0 = 30p
```
`vmem` is the integrator op-amp's output, a driven node (low impedance):
```
xc1_0.x1.xop.xm5 xc1_0.vmem1 xc1_0.x1.xop.o1 0 0 sky130_fd_pr__nfet_01v8 w=16 l=1 ...
xc1_0.x1.xop.xm6 xc1_0.vmem1 xc1_0.x1.ibo vdd vdd sky130_fd_pr__pfet_01v8 w=32 l=2 ...
c.xc1_0.x1.xop.cc xc1_0.x1.xop.oz xc1_0.vmem1 1.5p                 (compensation, inside the op-amp loop)
xc1_0.x1.xmout xc1_0.x1.dq xc1_0.x1.gm xc1_0.vmem1 0 ...           (gain mirror output: source on vmem)
```
`sum` is the floating node. Besides cf, these elements are connected to it:
```
xc1_0.x1.xop.xm1 xc1_0.x1.xop.o1m xc1_0.x1.sum xc1_0.x1.xop.tail vdd sky130_fd_pr__pfet_01v8_lvt w=16 l=1 ...   (gate)
xc1_0.x1.xmsi xc1_0.x1.x xc1_0.x1.si xc1_0.x1.sum 0 sky130_fd_pr__nfet_01v8 w=1 l=0.15 ...                   (source)
s.xc1_0.x1.srst xc1_0.x1.sum xc1_0.x1.drv xc1_0.x1.rsti 0 swr       (preset switch: roff 1e13 after 2.1 us)
b.xc1_0.x1.bleak xc1_0.x1.sum 0 i = v(xc1_0.x1.sum)*v(glc1_01)      (imposed leak: zero in v6, gl = 0)
```
So cf is not alone on the node: what the physics conserves when the temperature changes is the node's total charge
`Q = cf (v(sum) - v(vmem)) + qg(xop.xm1) + qs(xmsi)`, not u. The op-amp input gate dominates the extra term
(qg about 86 fC at 27 °C; qs about 1e-20 C).

### The two variants

The state is reached through the cell's own preset (cell.spice `bdrv`/`srst`, first 2.1 us). At equilibrium,
`vmem = vinit + off/10` and `sum = vcm + off`, where `off` is the op-amp's offset. So `u0 = vinit - vcm - 0.9 off`, and
the offset moves with temperature. Every transfer therefore takes one read-only probe run at T, then one correction
step `vinit' = vinit + (u_target - u_probe)` (`transfer.py correct`). The two variants differ only in `u_target`:
- **(i) conserved charge (the main B/C transfer):** `u_target = u_end + (q_par_T - q_par_27)/cf`, where `q_par = qg + qs`
  (`readonly.py` reads them from ngspice at the run's end). `q_par_27` comes from a read-only run at 27 °C that
  reproduced the trained state; `q_par_T` comes from the probe. `transfer.py qcheck` checks Q on the final run.
- **(ii) u fixed:** `u_target = u_end`.

Setting the node directly with `.ic v(sum)= v(vmem)=` does not work: `vmem` is the op-amp output, and in the
operating point the op-amp overrides the clamp (pilot: u came out at -7.7 mV for an initial condition of -14.4 mV).

## Arm C

C is the v6 lesson calendar (hold 2, max 10 rounds) run from the transferred memories: v6 had no imposed leak
(gl = 0, rlk = 1e18) and no refresh. C can differ from B only once a read changes sign. **C repairs in one direction
only:** a lesson writes a dose when its cell stays silent, which makes the cell more excitable. A cell that temperature
has made too weak (silent where it should fire) can be re-anchored. A cell made too excitable (it fires where it
should be silent) cannot be corrected by learning. `analyze_t.py` reports each disagreement with its direction (an
observed `False` where `True` was predicted is the repairable direction).

At high temperature the SKY130 models leak on `sum` even with gl = 0 (pilot: u drifts by +7.8 uV per slot at 85 °C
and +193 uV per slot at 125 °C, toward a weaker cell). This is part of the v6 circuit at that temperature, not an
added leak. An imposed leak (e.g. rlk = 1e11 as in research/circuit) would be a separate arm on a different circuit,
and is not part of this tooling.

## Usage (one instance)

```
CFG=cfg.json   # spec, seed, the three trees, kernel_build, env_sha256, seal_log, seal_branch, lean_bin, frozen_at=27
tchain.py chain $CFG OUT/T27 27 ; tchain.py n0 $CFG OUT/T27 27                   # reproduction at 27 °C
transfer.py preset OUT/T27/N0 preset27.json
arms_smoke.sh $CFG OUT 60 preset27.json                                          # arms at 60 °C
analyze_t.py run B specs/not1.json SEAL.json OUT/T60/inst/B/readonly_record.json OUT/T27/N0/noisy_record.json
```

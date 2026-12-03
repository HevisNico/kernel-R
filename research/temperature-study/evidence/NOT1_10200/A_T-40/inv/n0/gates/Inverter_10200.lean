import InverterInstanceTiming

/-! The kernel gate of inverter instance 10200 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_10200_K0 : Measures := ⟨(6111 / 12500 : Rat), (49241 / 100000 : Rat), (98129 / 200000 : Rat), (353 / 200000 : Rat), (174909 / 200000 : Rat), (51231 / 1000000 : Rat), (1811 / 500000 : Rat), (7659 / 1000000 : Rat), (8753 / 500000 : Rat), (472467 / 500000 : Rat), (-82277 / 250000 : Rat), (-329107 / 1000000 : Rat), (0 : Rat), (0 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_10200_K3 : Measures := ⟨(6111 / 12500 : Rat), (49241 / 100000 : Rat), (98129 / 200000 : Rat), (353 / 200000 : Rat), (174909 / 200000 : Rat), (51231 / 1000000 : Rat), (1811 / 500000 : Rat), (7659 / 1000000 : Rat), (8753 / 500000 : Rat), (472467 / 500000 : Rat), (-82277 / 250000 : Rat), (-329107 / 1000000 : Rat), (0 : Rat), (0 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_10200_K0 : check design m_10200_K0 k_K0 timing = false := by decide +kernel

theorem Order_10200_K0 : decide (Order design m_10200_K0 k_K0) = false := by decide +kernel
theorem SilenceBefore_10200_K0 : decide (SilenceBefore design m_10200_K0 k_K0) = false := by decide +kernel
theorem SilenceAfter_10200_K0 : decide (SilenceAfter design m_10200_K0 k_K0) = false := by decide +kernel
theorem FiringBefore_10200_K0 : decide (FiringBefore design m_10200_K0 k_K0) = false := by decide +kernel
theorem FiringAfter_10200_K0 : decide (FiringAfter design m_10200_K0 k_K0) = false := by decide +kernel
theorem Timing_10200_K0 : decide (Timing design m_10200_K0 timing) = false := by decide +kernel

theorem check_10200_K3 : check design m_10200_K3 k_K3 timing = false := by decide +kernel

theorem Order_10200_K3 : decide (Order design m_10200_K3 k_K3) = false := by decide +kernel
theorem SilenceBefore_10200_K3 : decide (SilenceBefore design m_10200_K3 k_K3) = false := by decide +kernel
theorem SilenceAfter_10200_K3 : decide (SilenceAfter design m_10200_K3 k_K3) = false := by decide +kernel
theorem FiringBefore_10200_K3 : decide (FiringBefore design m_10200_K3 k_K3) = false := by decide +kernel
theorem FiringAfter_10200_K3 : decide (FiringAfter design m_10200_K3 k_K3) = false := by decide +kernel
theorem Timing_10200_K3 : decide (Timing design m_10200_K3 timing) = false := by decide +kernel

theorem StateBound_10200 : decide (StateBound design (1141313 / 1000000 : Rat) (467429 / 250000 : Rat)) = false := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

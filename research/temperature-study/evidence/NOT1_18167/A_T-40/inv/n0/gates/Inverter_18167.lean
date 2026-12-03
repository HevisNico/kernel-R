import InverterInstanceTiming

/-! The kernel gate of inverter instance 18167 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_18167_K0 : Measures := ⟨(9787 / 20000 : Rat), (49261 / 100000 : Rat), (24549 / 50000 : Rat), (163 / 100000 : Rat), (876863 / 1000000 : Rat), (37577 / 1000000 : Rat), (839 / 200000 : Rat), (17653 / 500000 : Rat), (17887 / 1000000 : Rat), (923501 / 1000000 : Rat), (-337163 / 1000000 : Rat), (-168581 / 500000 : Rat), (0 : Rat), (0 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_18167_K3 : Measures := ⟨(9787 / 20000 : Rat), (49261 / 100000 : Rat), (24549 / 50000 : Rat), (163 / 100000 : Rat), (876863 / 1000000 : Rat), (37577 / 1000000 : Rat), (839 / 200000 : Rat), (17653 / 500000 : Rat), (17887 / 1000000 : Rat), (923501 / 1000000 : Rat), (-337163 / 1000000 : Rat), (-168581 / 500000 : Rat), (0 : Rat), (0 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_18167_K0 : check design m_18167_K0 k_K0 timing = false := by decide +kernel

theorem Order_18167_K0 : decide (Order design m_18167_K0 k_K0) = false := by decide +kernel
theorem SilenceBefore_18167_K0 : decide (SilenceBefore design m_18167_K0 k_K0) = false := by decide +kernel
theorem SilenceAfter_18167_K0 : decide (SilenceAfter design m_18167_K0 k_K0) = false := by decide +kernel
theorem FiringBefore_18167_K0 : decide (FiringBefore design m_18167_K0 k_K0) = false := by decide +kernel
theorem FiringAfter_18167_K0 : decide (FiringAfter design m_18167_K0 k_K0) = false := by decide +kernel
theorem Timing_18167_K0 : decide (Timing design m_18167_K0 timing) = false := by decide +kernel

theorem check_18167_K3 : check design m_18167_K3 k_K3 timing = false := by decide +kernel

theorem Order_18167_K3 : decide (Order design m_18167_K3 k_K3) = false := by decide +kernel
theorem SilenceBefore_18167_K3 : decide (SilenceBefore design m_18167_K3 k_K3) = false := by decide +kernel
theorem SilenceAfter_18167_K3 : decide (SilenceAfter design m_18167_K3 k_K3) = false := by decide +kernel
theorem FiringBefore_18167_K3 : decide (FiringBefore design m_18167_K3 k_K3) = false := by decide +kernel
theorem FiringAfter_18167_K3 : decide (FiringAfter design m_18167_K3 k_K3) = false := by decide +kernel
theorem Timing_18167_K3 : decide (Timing design m_18167_K3 timing) = false := by decide +kernel

theorem StateBound_18167 : decide (StateBound design (1178131 / 1000000 : Rat) (1889807 / 1000000 : Rat)) = false := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

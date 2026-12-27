import InverterInstanceTiming

/-! The kernel gate of inverter instance 85433 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_85433_K0 : Measures := ⟨(480539 / 1000000 : Rat), (24437 / 50000 : Rat), (969279 / 2000000 : Rat), (8201 / 2000000 : Rat), (71 / 500000 : Rat), (40069 / 1000000 : Rat), (691 / 200000 : Rat), (2977 / 200000 : Rat), (13521 / 1000000 : Rat), (191607 / 200000 : Rat), (253 / 250000 : Rat), (1013 / 1000000 : Rat), (4103 / 8000 : Rat), (24 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_85433_K3 : Measures := ⟨(480539 / 1000000 : Rat), (24437 / 50000 : Rat), (969279 / 2000000 : Rat), (8201 / 2000000 : Rat), (71 / 500000 : Rat), (40069 / 1000000 : Rat), (691 / 200000 : Rat), (2977 / 200000 : Rat), (13521 / 1000000 : Rat), (191607 / 200000 : Rat), (253 / 250000 : Rat), (1013 / 1000000 : Rat), (4103 / 8000 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_85433_K0 : check design m_85433_K0 k_K0 timing = true := by decide +kernel

theorem Order_85433_K0 : decide (Order design m_85433_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_85433_K0 : decide (SilenceBefore design m_85433_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_85433_K0 : decide (SilenceAfter design m_85433_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_85433_K0 : decide (FiringBefore design m_85433_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_85433_K0 : decide (FiringAfter design m_85433_K0 k_K0) = true := by decide +kernel
theorem Timing_85433_K0 : decide (Timing design m_85433_K0 timing) = true := by decide +kernel

theorem premises_85433_K0 : Premises design m_85433_K0 k_K0 timing := check_sound check_85433_K0

theorem inverterRead_85433_K0 : InverterRead timing (absentRead m_85433_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_85433_K0

theorem check_85433_K3 : check design m_85433_K3 k_K3 timing = true := by decide +kernel

theorem Order_85433_K3 : decide (Order design m_85433_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_85433_K3 : decide (SilenceBefore design m_85433_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_85433_K3 : decide (SilenceAfter design m_85433_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_85433_K3 : decide (FiringBefore design m_85433_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_85433_K3 : decide (FiringAfter design m_85433_K3 k_K3) = true := by decide +kernel
theorem Timing_85433_K3 : decide (Timing design m_85433_K3 timing) = true := by decide +kernel

theorem premises_85433_K3 : Premises design m_85433_K3 k_K3 timing := check_sound check_85433_K3

theorem inverterRead_85433_K3 : InverterRead timing (absentRead m_85433_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_85433_K3

theorem StateBound_85433 : decide (StateBound design (878153 / 1000000 : Rat) (608013 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

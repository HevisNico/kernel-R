import InverterInstanceTiming

/-! The kernel gate of inverter instance 36608 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_36608_K0 : Measures := ⟨(1502 / 3125 : Rat), (12219 / 25000 : Rat), (4847 / 10000 : Rat), (203 / 50000 : Rat), (73 / 500000 : Rat), (5003 / 100000 : Rat), (67 / 15625 : Rat), (1827 / 200000 : Rat), (813 / 250000 : Rat), (937067 / 1000000 : Rat), (1001 / 1000000 : Rat), (501 / 500000 : Rat), (514347 / 1000000 : Rat), (193 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_36608_K3 : Measures := ⟨(1502 / 3125 : Rat), (12219 / 25000 : Rat), (4847 / 10000 : Rat), (203 / 50000 : Rat), (73 / 500000 : Rat), (5003 / 100000 : Rat), (67 / 15625 : Rat), (1827 / 200000 : Rat), (813 / 250000 : Rat), (937067 / 1000000 : Rat), (1001 / 1000000 : Rat), (501 / 500000 : Rat), (514347 / 1000000 : Rat), (24 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_36608_K0 : check design m_36608_K0 k_K0 timing = true := by decide +kernel

theorem Order_36608_K0 : decide (Order design m_36608_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_36608_K0 : decide (SilenceBefore design m_36608_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_36608_K0 : decide (SilenceAfter design m_36608_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_36608_K0 : decide (FiringBefore design m_36608_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_36608_K0 : decide (FiringAfter design m_36608_K0 k_K0) = true := by decide +kernel
theorem Timing_36608_K0 : decide (Timing design m_36608_K0 timing) = true := by decide +kernel

theorem premises_36608_K0 : Premises design m_36608_K0 k_K0 timing := check_sound check_36608_K0

theorem inverterRead_36608_K0 : InverterRead timing (absentRead m_36608_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36608_K0

theorem check_36608_K3 : check design m_36608_K3 k_K3 timing = true := by decide +kernel

theorem Order_36608_K3 : decide (Order design m_36608_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_36608_K3 : decide (SilenceBefore design m_36608_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_36608_K3 : decide (SilenceAfter design m_36608_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_36608_K3 : decide (FiringBefore design m_36608_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_36608_K3 : decide (FiringAfter design m_36608_K3 k_K3) = true := by decide +kernel
theorem Timing_36608_K3 : decide (Timing design m_36608_K3 timing) = true := by decide +kernel

theorem premises_36608_K3 : Premises design m_36608_K3 k_K3 timing := check_sound check_36608_K3

theorem inverterRead_36608_K3 : InverterRead timing (absentRead m_36608_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_36608_K3

theorem StateBound_36608 : decide (StateBound design (858971 / 1000000 : Rat) (1231183 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

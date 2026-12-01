import InverterInstanceTiming

/-! The kernel gate of inverter instance 38517 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_38517_K0 : Measures := ⟨(6011 / 12500 : Rat), (48873 / 100000 : Rat), (96961 / 200000 : Rat), (157 / 40000 : Rat), (31 / 200000 : Rat), (55593 / 1000000 : Rat), (219 / 31250 : Rat), (1863 / 200000 : Rat), (6037 / 250000 : Rat), (195101 / 200000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (518399 / 1000000 : Rat), (187 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_38517_K3 : Measures := ⟨(6011 / 12500 : Rat), (48873 / 100000 : Rat), (96961 / 200000 : Rat), (157 / 40000 : Rat), (31 / 200000 : Rat), (55593 / 1000000 : Rat), (219 / 31250 : Rat), (1863 / 200000 : Rat), (6037 / 250000 : Rat), (195101 / 200000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (518399 / 1000000 : Rat), (93 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_38517_K0 : check design m_38517_K0 k_K0 timing = true := by decide +kernel

theorem Order_38517_K0 : decide (Order design m_38517_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_38517_K0 : decide (SilenceBefore design m_38517_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_38517_K0 : decide (SilenceAfter design m_38517_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_38517_K0 : decide (FiringBefore design m_38517_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_38517_K0 : decide (FiringAfter design m_38517_K0 k_K0) = true := by decide +kernel
theorem Timing_38517_K0 : decide (Timing design m_38517_K0 timing) = true := by decide +kernel

theorem premises_38517_K0 : Premises design m_38517_K0 k_K0 timing := check_sound check_38517_K0

theorem inverterRead_38517_K0 : InverterRead timing (absentRead m_38517_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_38517_K0

theorem check_38517_K3 : check design m_38517_K3 k_K3 timing = true := by decide +kernel

theorem Order_38517_K3 : decide (Order design m_38517_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_38517_K3 : decide (SilenceBefore design m_38517_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_38517_K3 : decide (SilenceAfter design m_38517_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_38517_K3 : decide (FiringBefore design m_38517_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_38517_K3 : decide (FiringAfter design m_38517_K3 k_K3) = true := by decide +kernel
theorem Timing_38517_K3 : decide (Timing design m_38517_K3 timing) = true := by decide +kernel

theorem premises_38517_K3 : Premises design m_38517_K3 k_K3 timing := check_sound check_38517_K3

theorem inverterRead_38517_K3 : InverterRead timing (absentRead m_38517_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_38517_K3

theorem StateBound_38517 : decide (StateBound design (894173 / 1000000 : Rat) (1238193 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

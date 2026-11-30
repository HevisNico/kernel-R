import InverterInstanceTiming

/-! The kernel gate of inverter instance 46740 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_46740_K0 : Measures := ⟨(9603 / 20000 : Rat), (24439 / 50000 : Rat), (96893 / 200000 : Rat), (863 / 200000 : Rat), (149 / 1000000 : Rat), (22699 / 500000 : Rat), (4293 / 1000000 : Rat), (26839 / 1000000 : Rat), (13629 / 500000 : Rat), (934097 / 1000000 : Rat), (1027 / 1000000 : Rat), (257 / 250000 : Rat), (105143 / 200000 : Rat), (23 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_46740_K3 : Measures := ⟨(9603 / 20000 : Rat), (24439 / 50000 : Rat), (96893 / 200000 : Rat), (863 / 200000 : Rat), (149 / 1000000 : Rat), (22699 / 500000 : Rat), (4293 / 1000000 : Rat), (26839 / 1000000 : Rat), (13629 / 500000 : Rat), (934097 / 1000000 : Rat), (1027 / 1000000 : Rat), (257 / 250000 : Rat), (105143 / 200000 : Rat), (183 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_46740_K0 : check design m_46740_K0 k_K0 timing = true := by decide +kernel

theorem Order_46740_K0 : decide (Order design m_46740_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_46740_K0 : decide (SilenceBefore design m_46740_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_46740_K0 : decide (SilenceAfter design m_46740_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_46740_K0 : decide (FiringBefore design m_46740_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_46740_K0 : decide (FiringAfter design m_46740_K0 k_K0) = true := by decide +kernel
theorem Timing_46740_K0 : decide (Timing design m_46740_K0 timing) = true := by decide +kernel

theorem premises_46740_K0 : Premises design m_46740_K0 k_K0 timing := check_sound check_46740_K0

theorem inverterRead_46740_K0 : InverterRead timing (absentRead m_46740_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_46740_K0

theorem check_46740_K3 : check design m_46740_K3 k_K3 timing = true := by decide +kernel

theorem Order_46740_K3 : decide (Order design m_46740_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_46740_K3 : decide (SilenceBefore design m_46740_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_46740_K3 : decide (SilenceAfter design m_46740_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_46740_K3 : decide (FiringBefore design m_46740_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_46740_K3 : decide (FiringAfter design m_46740_K3 k_K3) = true := by decide +kernel
theorem Timing_46740_K3 : decide (Timing design m_46740_K3 timing) = true := by decide +kernel

theorem premises_46740_K3 : Premises design m_46740_K3 k_K3 timing := check_sound check_46740_K3

theorem inverterRead_46740_K3 : InverterRead timing (absentRead m_46740_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_46740_K3

theorem StateBound_46740 : decide (StateBound design (856201 / 1000000 : Rat) (48169 / 40000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

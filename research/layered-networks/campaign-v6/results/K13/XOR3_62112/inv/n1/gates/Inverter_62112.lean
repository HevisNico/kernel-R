import InverterInstanceTiming

/-! The kernel gate of inverter instance 62112 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_62112_K0 : Measures := ⟨(48063 / 100000 : Rat), (48879 / 100000 : Rat), (48471 / 100000 : Rat), (51 / 12500 : Rat), (19 / 125000 : Rat), (39221 / 1000000 : Rat), (4161 / 1000000 : Rat), (11329 / 1000000 : Rat), (1209 / 50000 : Rat), (943709 / 1000000 : Rat), (1033 / 1000000 : Rat), (517 / 500000 : Rat), (130511 / 250000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_62112_K3 : Measures := ⟨(48063 / 100000 : Rat), (48879 / 100000 : Rat), (48471 / 100000 : Rat), (51 / 12500 : Rat), (19 / 125000 : Rat), (39221 / 1000000 : Rat), (4161 / 1000000 : Rat), (11329 / 1000000 : Rat), (1209 / 50000 : Rat), (943709 / 1000000 : Rat), (1033 / 1000000 : Rat), (517 / 500000 : Rat), (130511 / 250000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_62112_K0 : check design m_62112_K0 k_K0 timing = true := by decide +kernel

theorem Order_62112_K0 : decide (Order design m_62112_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_62112_K0 : decide (SilenceBefore design m_62112_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_62112_K0 : decide (SilenceAfter design m_62112_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_62112_K0 : decide (FiringBefore design m_62112_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_62112_K0 : decide (FiringAfter design m_62112_K0 k_K0) = true := by decide +kernel
theorem Timing_62112_K0 : decide (Timing design m_62112_K0 timing) = true := by decide +kernel

theorem premises_62112_K0 : Premises design m_62112_K0 k_K0 timing := check_sound check_62112_K0

theorem inverterRead_62112_K0 : InverterRead timing (absentRead m_62112_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_62112_K0

theorem check_62112_K3 : check design m_62112_K3 k_K3 timing = true := by decide +kernel

theorem Order_62112_K3 : decide (Order design m_62112_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_62112_K3 : decide (SilenceBefore design m_62112_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_62112_K3 : decide (SilenceAfter design m_62112_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_62112_K3 : decide (FiringBefore design m_62112_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_62112_K3 : decide (FiringAfter design m_62112_K3 k_K3) = true := by decide +kernel
theorem Timing_62112_K3 : decide (Timing design m_62112_K3 timing) = true := by decide +kernel

theorem premises_62112_K3 : Premises design m_62112_K3 k_K3 timing := check_sound check_62112_K3

theorem inverterRead_62112_K3 : InverterRead timing (absentRead m_62112_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_62112_K3

theorem StateBound_62112 : decide (StateBound design (864991 / 1000000 : Rat) (1219169 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

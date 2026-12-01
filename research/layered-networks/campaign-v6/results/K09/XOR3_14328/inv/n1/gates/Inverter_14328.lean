import InverterInstanceTiming

/-! The kernel gate of inverter instance 14328 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_14328_K0 : Measures := ⟨(48017 / 100000 : Rat), (24437 / 50000 : Rat), (96891 / 200000 : Rat), (857 / 200000 : Rat), (143 / 1000000 : Rat), (3931 / 100000 : Rat), (1021 / 500000 : Rat), (25091 / 1000000 : Rat), (2407 / 1000000 : Rat), (96723 / 100000 : Rat), (251 / 250000 : Rat), (201 / 200000 : Rat), (516461 / 1000000 : Rat), (24 / 125 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_14328_K3 : Measures := ⟨(48017 / 100000 : Rat), (24437 / 50000 : Rat), (96891 / 200000 : Rat), (857 / 200000 : Rat), (143 / 1000000 : Rat), (3931 / 100000 : Rat), (1021 / 500000 : Rat), (25091 / 1000000 : Rat), (2407 / 1000000 : Rat), (96723 / 100000 : Rat), (251 / 250000 : Rat), (201 / 200000 : Rat), (516461 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_14328_K0 : check design m_14328_K0 k_K0 timing = true := by decide +kernel

theorem Order_14328_K0 : decide (Order design m_14328_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_14328_K0 : decide (SilenceBefore design m_14328_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_14328_K0 : decide (SilenceAfter design m_14328_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_14328_K0 : decide (FiringBefore design m_14328_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_14328_K0 : decide (FiringAfter design m_14328_K0 k_K0) = true := by decide +kernel
theorem Timing_14328_K0 : decide (Timing design m_14328_K0 timing) = true := by decide +kernel

theorem premises_14328_K0 : Premises design m_14328_K0 k_K0 timing := check_sound check_14328_K0

theorem inverterRead_14328_K0 : InverterRead timing (absentRead m_14328_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_14328_K0

theorem check_14328_K3 : check design m_14328_K3 k_K3 timing = true := by decide +kernel

theorem Order_14328_K3 : decide (Order design m_14328_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_14328_K3 : decide (SilenceBefore design m_14328_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_14328_K3 : decide (SilenceAfter design m_14328_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_14328_K3 : decide (FiringBefore design m_14328_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_14328_K3 : decide (FiringAfter design m_14328_K3 k_K3) = true := by decide +kernel
theorem Timing_14328_K3 : decide (Timing design m_14328_K3 timing) = true := by decide +kernel

theorem premises_14328_K3 : Premises design m_14328_K3 k_K3 timing := check_sound check_14328_K3

theorem inverterRead_14328_K3 : InverterRead timing (absentRead m_14328_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_14328_K3

theorem StateBound_14328 : decide (StateBound design (443251 / 500000 : Rat) (1218537 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

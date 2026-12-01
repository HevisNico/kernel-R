import InverterInstanceTiming

/-! The kernel gate of inverter instance 33375 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_33375_K0 : Measures := ⟨(4807 / 10000 : Rat), (48873 / 100000 : Rat), (96943 / 200000 : Rat), (803 / 200000 : Rat), (77 / 500000 : Rat), (13417 / 250000 : Rat), (131 / 31250 : Rat), (19491 / 1000000 : Rat), (3729 / 250000 : Rat), (952909 / 1000000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (64639 / 125000 : Rat), (187 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_33375_K3 : Measures := ⟨(4807 / 10000 : Rat), (48873 / 100000 : Rat), (96943 / 200000 : Rat), (803 / 200000 : Rat), (77 / 500000 : Rat), (13417 / 250000 : Rat), (131 / 31250 : Rat), (19491 / 1000000 : Rat), (3729 / 250000 : Rat), (952909 / 1000000 : Rat), (1021 / 1000000 : Rat), (511 / 500000 : Rat), (64639 / 125000 : Rat), (93 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_33375_K0 : check design m_33375_K0 k_K0 timing = true := by decide +kernel

theorem Order_33375_K0 : decide (Order design m_33375_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_33375_K0 : decide (SilenceBefore design m_33375_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_33375_K0 : decide (SilenceAfter design m_33375_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_33375_K0 : decide (FiringBefore design m_33375_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_33375_K0 : decide (FiringAfter design m_33375_K0 k_K0) = true := by decide +kernel
theorem Timing_33375_K0 : decide (Timing design m_33375_K0 timing) = true := by decide +kernel

theorem premises_33375_K0 : Premises design m_33375_K0 k_K0 timing := check_sound check_33375_K0

theorem inverterRead_33375_K0 : InverterRead timing (absentRead m_33375_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33375_K0

theorem check_33375_K3 : check design m_33375_K3 k_K3 timing = true := by decide +kernel

theorem Order_33375_K3 : decide (Order design m_33375_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_33375_K3 : decide (SilenceBefore design m_33375_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_33375_K3 : decide (SilenceAfter design m_33375_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_33375_K3 : decide (FiringBefore design m_33375_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_33375_K3 : decide (FiringAfter design m_33375_K3 k_K3) = true := by decide +kernel
theorem Timing_33375_K3 : decide (Timing design m_33375_K3 timing) = true := by decide +kernel

theorem premises_33375_K3 : Premises design m_33375_K3 k_K3 timing := check_sound check_33375_K3

theorem inverterRead_33375_K3 : InverterRead timing (absentRead m_33375_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_33375_K3

theorem StateBound_33375 : decide (StateBound design (436749 / 500000 : Rat) (308131 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

import InverterInstanceTiming

/-! The kernel gate of inverter instance 29811 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_29811_K0 : Measures := ⟨(24033 / 50000 : Rat), (48877 / 100000 : Rat), (96943 / 200000 : Rat), (811 / 200000 : Rat), (167 / 1000000 : Rat), (4103 / 100000 : Rat), (2863 / 1000000 : Rat), (5239 / 500000 : Rat), (2209 / 500000 : Rat), (28333 / 31250 : Rat), (51 / 50000 : Rat), (1021 / 1000000 : Rat), (257211 / 500000 : Rat), (39 / 200 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_29811_K3 : Measures := ⟨(24033 / 50000 : Rat), (48877 / 100000 : Rat), (96943 / 200000 : Rat), (811 / 200000 : Rat), (167 / 1000000 : Rat), (4103 / 100000 : Rat), (2863 / 1000000 : Rat), (5239 / 500000 : Rat), (2209 / 500000 : Rat), (28333 / 31250 : Rat), (51 / 50000 : Rat), (1021 / 1000000 : Rat), (257211 / 500000 : Rat), (97 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_29811_K0 : check design m_29811_K0 k_K0 timing = true := by decide +kernel

theorem Order_29811_K0 : decide (Order design m_29811_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_29811_K0 : decide (SilenceBefore design m_29811_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_29811_K0 : decide (SilenceAfter design m_29811_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_29811_K0 : decide (FiringBefore design m_29811_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_29811_K0 : decide (FiringAfter design m_29811_K0 k_K0) = true := by decide +kernel
theorem Timing_29811_K0 : decide (Timing design m_29811_K0 timing) = true := by decide +kernel

theorem premises_29811_K0 : Premises design m_29811_K0 k_K0 timing := check_sound check_29811_K0

theorem inverterRead_29811_K0 : InverterRead timing (absentRead m_29811_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_29811_K0

theorem check_29811_K3 : check design m_29811_K3 k_K3 timing = true := by decide +kernel

theorem Order_29811_K3 : decide (Order design m_29811_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_29811_K3 : decide (SilenceBefore design m_29811_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_29811_K3 : decide (SilenceAfter design m_29811_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_29811_K3 : decide (FiringBefore design m_29811_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_29811_K3 : decide (FiringAfter design m_29811_K3 k_K3) = true := by decide +kernel
theorem Timing_29811_K3 : decide (Timing design m_29811_K3 timing) = true := by decide +kernel

theorem premises_29811_K3 : Premises design m_29811_K3 k_K3 timing := check_sound check_29811_K3

theorem inverterRead_29811_K3 : InverterRead timing (absentRead m_29811_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_29811_K3

theorem StateBound_29811 : decide (StateBound design (831149 / 1000000 : Rat) (1220393 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

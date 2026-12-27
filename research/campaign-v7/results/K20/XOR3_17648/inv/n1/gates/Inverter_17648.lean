import InverterInstanceTiming

/-! The kernel gate of inverter instance 17648 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_17648_K0 : Measures := ⟨(48097 / 100000 : Rat), (48877 / 100000 : Rat), (48487 / 100000 : Rat), (39 / 10000 : Rat), (153 / 1000000 : Rat), (10487 / 200000 : Rat), (441 / 100000 : Rat), (55789 / 1000000 : Rat), (61 / 1000000 : Rat), (918049 / 1000000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (513371 / 1000000 : Rat), (91 / 500 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_17648_K3 : Measures := ⟨(48097 / 100000 : Rat), (48877 / 100000 : Rat), (48487 / 100000 : Rat), (39 / 10000 : Rat), (153 / 1000000 : Rat), (10487 / 200000 : Rat), (441 / 100000 : Rat), (55789 / 1000000 : Rat), (61 / 1000000 : Rat), (918049 / 1000000 : Rat), (63 / 62500 : Rat), (1009 / 1000000 : Rat), (513371 / 1000000 : Rat), (181 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_17648_K0 : check design m_17648_K0 k_K0 timing = true := by decide +kernel

theorem Order_17648_K0 : decide (Order design m_17648_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_17648_K0 : decide (SilenceBefore design m_17648_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_17648_K0 : decide (SilenceAfter design m_17648_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_17648_K0 : decide (FiringBefore design m_17648_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_17648_K0 : decide (FiringAfter design m_17648_K0 k_K0) = true := by decide +kernel
theorem Timing_17648_K0 : decide (Timing design m_17648_K0 timing) = true := by decide +kernel

theorem premises_17648_K0 : Premises design m_17648_K0 k_K0 timing := check_sound check_17648_K0

theorem inverterRead_17648_K0 : InverterRead timing (absentRead m_17648_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_17648_K0

theorem check_17648_K3 : check design m_17648_K3 k_K3 timing = true := by decide +kernel

theorem Order_17648_K3 : decide (Order design m_17648_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_17648_K3 : decide (SilenceBefore design m_17648_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_17648_K3 : decide (SilenceAfter design m_17648_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_17648_K3 : decide (FiringBefore design m_17648_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_17648_K3 : decide (FiringAfter design m_17648_K3 k_K3) = true := by decide +kernel
theorem Timing_17648_K3 : decide (Timing design m_17648_K3 timing) = true := by decide +kernel

theorem premises_17648_K3 : Premises design m_17648_K3 k_K3 timing := check_sound check_17648_K3

theorem inverterRead_17648_K3 : InverterRead timing (absentRead m_17648_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_17648_K3

theorem StateBound_17648 : decide (StateBound design (420801 / 500000 : Rat) (38507 / 31250 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

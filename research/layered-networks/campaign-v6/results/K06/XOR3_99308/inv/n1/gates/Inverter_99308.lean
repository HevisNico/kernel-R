import InverterInstanceTiming

/-! The kernel gate of inverter instance 99308 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_99308_K0 : Measures := ⟨(48073 / 100000 : Rat), (12219 / 25000 : Rat), (96949 / 200000 : Rat), (803 / 200000 : Rat), (161 / 1000000 : Rat), (38687 / 1000000 : Rat), (4499 / 1000000 : Rat), (9317 / 500000 : Rat), (30219 / 1000000 : Rat), (18491 / 20000 : Rat), (209 / 200000 : Rat), (523 / 500000 : Rat), (524061 / 1000000 : Rat), (187 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_99308_K3 : Measures := ⟨(48073 / 100000 : Rat), (12219 / 25000 : Rat), (96949 / 200000 : Rat), (803 / 200000 : Rat), (161 / 1000000 : Rat), (38687 / 1000000 : Rat), (4499 / 1000000 : Rat), (9317 / 500000 : Rat), (30219 / 1000000 : Rat), (18491 / 20000 : Rat), (209 / 200000 : Rat), (523 / 500000 : Rat), (524061 / 1000000 : Rat), (93 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_99308_K0 : check design m_99308_K0 k_K0 timing = true := by decide +kernel

theorem Order_99308_K0 : decide (Order design m_99308_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_99308_K0 : decide (SilenceBefore design m_99308_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_99308_K0 : decide (SilenceAfter design m_99308_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_99308_K0 : decide (FiringBefore design m_99308_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_99308_K0 : decide (FiringAfter design m_99308_K0 k_K0) = true := by decide +kernel
theorem Timing_99308_K0 : decide (Timing design m_99308_K0 timing) = true := by decide +kernel

theorem premises_99308_K0 : Premises design m_99308_K0 k_K0 timing := check_sound check_99308_K0

theorem inverterRead_99308_K0 : InverterRead timing (absentRead m_99308_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_99308_K0

theorem check_99308_K3 : check design m_99308_K3 k_K3 timing = true := by decide +kernel

theorem Order_99308_K3 : decide (Order design m_99308_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_99308_K3 : decide (SilenceBefore design m_99308_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_99308_K3 : decide (SilenceAfter design m_99308_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_99308_K3 : decide (FiringBefore design m_99308_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_99308_K3 : decide (FiringAfter design m_99308_K3 k_K3) = true := by decide +kernel
theorem Timing_99308_K3 : decide (Timing design m_99308_K3 timing) = true := by decide +kernel

theorem premises_99308_K3 : Premises design m_99308_K3 k_K3 timing := check_sound check_99308_K3

theorem inverterRead_99308_K3 : InverterRead timing (absentRead m_99308_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_99308_K3

theorem StateBound_99308 : decide (StateBound design (847497 / 1000000 : Rat) (1216791 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

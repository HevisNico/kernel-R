import InverterInstanceTiming

/-! The kernel gate of inverter instance 35395 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_35395_K0 : Measures := ⟨(601 / 1250 : Rat), (6109 / 12500 : Rat), (12119 / 25000 : Rat), (99 / 25000 : Rat), (167 / 1000000 : Rat), (43943 / 1000000 : Rat), (4279 / 1000000 : Rat), (769 / 125000 : Rat), (1093 / 250000 : Rat), (946799 / 1000000 : Rat), (1029 / 1000000 : Rat), (103 / 100000 : Rat), (516913 / 1000000 : Rat), (39 / 200 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_35395_K3 : Measures := ⟨(601 / 1250 : Rat), (6109 / 12500 : Rat), (12119 / 25000 : Rat), (99 / 25000 : Rat), (167 / 1000000 : Rat), (43943 / 1000000 : Rat), (4279 / 1000000 : Rat), (769 / 125000 : Rat), (1093 / 250000 : Rat), (946799 / 1000000 : Rat), (1029 / 1000000 : Rat), (103 / 100000 : Rat), (516913 / 1000000 : Rat), (97 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_35395_K0 : check design m_35395_K0 k_K0 timing = true := by decide +kernel

theorem Order_35395_K0 : decide (Order design m_35395_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_35395_K0 : decide (SilenceBefore design m_35395_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_35395_K0 : decide (SilenceAfter design m_35395_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_35395_K0 : decide (FiringBefore design m_35395_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_35395_K0 : decide (FiringAfter design m_35395_K0 k_K0) = true := by decide +kernel
theorem Timing_35395_K0 : decide (Timing design m_35395_K0 timing) = true := by decide +kernel

theorem premises_35395_K0 : Premises design m_35395_K0 k_K0 timing := check_sound check_35395_K0

theorem inverterRead_35395_K0 : InverterRead timing (absentRead m_35395_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_35395_K0

theorem check_35395_K3 : check design m_35395_K3 k_K3 timing = true := by decide +kernel

theorem Order_35395_K3 : decide (Order design m_35395_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_35395_K3 : decide (SilenceBefore design m_35395_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_35395_K3 : decide (SilenceAfter design m_35395_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_35395_K3 : decide (FiringBefore design m_35395_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_35395_K3 : decide (FiringAfter design m_35395_K3 k_K3) = true := by decide +kernel
theorem Timing_35395_K3 : decide (Timing design m_35395_K3 timing) = true := by decide +kernel

theorem premises_35395_K3 : Premises design m_35395_K3 k_K3 timing := check_sound check_35395_K3

theorem inverterRead_35395_K3 : InverterRead timing (absentRead m_35395_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_35395_K3

theorem StateBound_35395 : decide (StateBound design (867907 / 1000000 : Rat) (1207213 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

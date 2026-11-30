import InverterInstanceTiming

/-! The kernel gate of inverter instance 60995 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_60995_K0 : Measures := ⟨(24039 / 50000 : Rat), (391 / 800 : Rat), (96953 / 200000 : Rat), (797 / 200000 : Rat), (137 / 1000000 : Rat), (38887 / 1000000 : Rat), (4019 / 1000000 : Rat), (4859 / 250000 : Rat), (23683 / 1000000 : Rat), (946857 / 1000000 : Rat), (1011 / 1000000 : Rat), (253 / 250000 : Rat), (101903 / 200000 : Rat), (47 / 250 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_60995_K3 : Measures := ⟨(24039 / 50000 : Rat), (391 / 800 : Rat), (96953 / 200000 : Rat), (797 / 200000 : Rat), (137 / 1000000 : Rat), (38887 / 1000000 : Rat), (4019 / 1000000 : Rat), (4859 / 250000 : Rat), (23683 / 1000000 : Rat), (946857 / 1000000 : Rat), (1011 / 1000000 : Rat), (253 / 250000 : Rat), (101903 / 200000 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_60995_K0 : check design m_60995_K0 k_K0 timing = true := by decide +kernel

theorem Order_60995_K0 : decide (Order design m_60995_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_60995_K0 : decide (SilenceBefore design m_60995_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_60995_K0 : decide (SilenceAfter design m_60995_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_60995_K0 : decide (FiringBefore design m_60995_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_60995_K0 : decide (FiringAfter design m_60995_K0 k_K0) = true := by decide +kernel
theorem Timing_60995_K0 : decide (Timing design m_60995_K0 timing) = true := by decide +kernel

theorem premises_60995_K0 : Premises design m_60995_K0 k_K0 timing := check_sound check_60995_K0

theorem inverterRead_60995_K0 : InverterRead timing (absentRead m_60995_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_60995_K0

theorem check_60995_K3 : check design m_60995_K3 k_K3 timing = true := by decide +kernel

theorem Order_60995_K3 : decide (Order design m_60995_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_60995_K3 : decide (SilenceBefore design m_60995_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_60995_K3 : decide (SilenceAfter design m_60995_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_60995_K3 : decide (FiringBefore design m_60995_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_60995_K3 : decide (FiringAfter design m_60995_K3 k_K3) = true := by decide +kernel
theorem Timing_60995_K3 : decide (Timing design m_60995_K3 timing) = true := by decide +kernel

theorem premises_60995_K3 : Premises design m_60995_K3 k_K3 timing := check_sound check_60995_K3

theorem inverterRead_60995_K3 : InverterRead timing (absentRead m_60995_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_60995_K3

theorem StateBound_60995 : decide (StateBound design (867961 / 1000000 : Rat) (152503 / 125000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

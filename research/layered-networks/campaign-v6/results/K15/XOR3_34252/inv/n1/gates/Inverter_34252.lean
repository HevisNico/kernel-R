import InverterInstanceTiming

/-! The kernel gate of inverter instance 34252 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_34252_K0 : Measures := ⟨(24031 / 50000 : Rat), (12219 / 25000 : Rat), (48469 / 100000 : Rat), (407 / 100000 : Rat), (151 / 1000000 : Rat), (40609 / 1000000 : Rat), (7131 / 1000000 : Rat), (29751 / 1000000 : Rat), (221 / 250000 : Rat), (984181 / 1000000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (517107 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_34252_K3 : Measures := ⟨(24031 / 50000 : Rat), (12219 / 25000 : Rat), (48469 / 100000 : Rat), (407 / 100000 : Rat), (151 / 1000000 : Rat), (40609 / 1000000 : Rat), (7131 / 1000000 : Rat), (29751 / 1000000 : Rat), (221 / 250000 : Rat), (984181 / 1000000 : Rat), (1017 / 1000000 : Rat), (509 / 500000 : Rat), (517107 / 1000000 : Rat), (19 / 100 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_34252_K0 : check design m_34252_K0 k_K0 timing = true := by decide +kernel

theorem Order_34252_K0 : decide (Order design m_34252_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_34252_K0 : decide (SilenceBefore design m_34252_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_34252_K0 : decide (SilenceAfter design m_34252_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_34252_K0 : decide (FiringBefore design m_34252_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_34252_K0 : decide (FiringAfter design m_34252_K0 k_K0) = true := by decide +kernel
theorem Timing_34252_K0 : decide (Timing design m_34252_K0 timing) = true := by decide +kernel

theorem premises_34252_K0 : Premises design m_34252_K0 k_K0 timing := check_sound check_34252_K0

theorem inverterRead_34252_K0 : InverterRead timing (absentRead m_34252_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_34252_K0

theorem check_34252_K3 : check design m_34252_K3 k_K3 timing = true := by decide +kernel

theorem Order_34252_K3 : decide (Order design m_34252_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_34252_K3 : decide (SilenceBefore design m_34252_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_34252_K3 : decide (SilenceAfter design m_34252_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_34252_K3 : decide (FiringBefore design m_34252_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_34252_K3 : decide (FiringAfter design m_34252_K3 k_K3) = true := by decide +kernel
theorem Timing_34252_K3 : decide (Timing design m_34252_K3 timing) = true := by decide +kernel

theorem premises_34252_K3 : Premises design m_34252_K3 k_K3 timing := check_sound check_34252_K3

theorem inverterRead_34252_K3 : InverterRead timing (absentRead m_34252_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_34252_K3

theorem StateBound_34252 : decide (StateBound design (450939 / 500000 : Rat) (606663 / 500000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

import InverterInstanceTiming

/-! The kernel gate of inverter instance 22621 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_22621_K0 : Measures := ⟨(48051 / 100000 : Rat), (24439 / 50000 : Rat), (96929 / 200000 : Rat), (827 / 200000 : Rat), (19 / 125000 : Rat), (42507 / 1000000 : Rat), (1857 / 1000000 : Rat), (1299 / 125000 : Rat), (283 / 250000 : Rat), (480693 / 500000 : Rat), (503 / 500000 : Rat), (1007 / 1000000 : Rat), (51559 / 100000 : Rat), (39 / 200 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_22621_K3 : Measures := ⟨(48051 / 100000 : Rat), (24439 / 50000 : Rat), (96929 / 200000 : Rat), (827 / 200000 : Rat), (19 / 125000 : Rat), (42507 / 1000000 : Rat), (1857 / 1000000 : Rat), (1299 / 125000 : Rat), (283 / 250000 : Rat), (480693 / 500000 : Rat), (503 / 500000 : Rat), (1007 / 1000000 : Rat), (51559 / 100000 : Rat), (97 / 500 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_22621_K0 : check design m_22621_K0 k_K0 timing = true := by decide +kernel

theorem Order_22621_K0 : decide (Order design m_22621_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_22621_K0 : decide (SilenceBefore design m_22621_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_22621_K0 : decide (SilenceAfter design m_22621_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_22621_K0 : decide (FiringBefore design m_22621_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_22621_K0 : decide (FiringAfter design m_22621_K0 k_K0) = true := by decide +kernel
theorem Timing_22621_K0 : decide (Timing design m_22621_K0 timing) = true := by decide +kernel

theorem premises_22621_K0 : Premises design m_22621_K0 k_K0 timing := check_sound check_22621_K0

theorem inverterRead_22621_K0 : InverterRead timing (absentRead m_22621_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_22621_K0

theorem check_22621_K3 : check design m_22621_K3 k_K3 timing = true := by decide +kernel

theorem Order_22621_K3 : decide (Order design m_22621_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_22621_K3 : decide (SilenceBefore design m_22621_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_22621_K3 : decide (SilenceAfter design m_22621_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_22621_K3 : decide (FiringBefore design m_22621_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_22621_K3 : decide (FiringAfter design m_22621_K3 k_K3) = true := by decide +kernel
theorem Timing_22621_K3 : decide (Timing design m_22621_K3 timing) = true := by decide +kernel

theorem premises_22621_K3 : Premises design m_22621_K3 k_K3 timing := check_sound check_22621_K3

theorem inverterRead_22621_K3 : InverterRead timing (absentRead m_22621_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_22621_K3

theorem StateBound_22621 : decide (StateBound design (881229 / 1000000 : Rat) (244303 / 200000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

import InverterInstanceTiming

/-! The kernel gate of inverter instance 52773 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_52773_K0 : Measures := ⟨(2403 / 5000 : Rat), (488821 / 1000000 : Rat), (969421 / 2000000 : Rat), (8221 / 2000000 : Rat), (83 / 500000 : Rat), (21279 / 500000 : Rat), (1511 / 500000 : Rat), (10269 / 1000000 : Rat), (19941 / 1000000 : Rat), (897657 / 1000000 : Rat), (507 / 500000 : Rat), (203 / 200000 : Rat), (256239 / 500000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_52773_K3 : Measures := ⟨(2403 / 5000 : Rat), (488821 / 1000000 : Rat), (969421 / 2000000 : Rat), (8221 / 2000000 : Rat), (83 / 500000 : Rat), (21279 / 500000 : Rat), (1511 / 500000 : Rat), (10269 / 1000000 : Rat), (19941 / 1000000 : Rat), (897657 / 1000000 : Rat), (507 / 500000 : Rat), (203 / 200000 : Rat), (256239 / 500000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_52773_K0 : check design m_52773_K0 k_K0 timing = true := by decide +kernel

theorem Order_52773_K0 : decide (Order design m_52773_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_52773_K0 : decide (SilenceBefore design m_52773_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_52773_K0 : decide (SilenceAfter design m_52773_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_52773_K0 : decide (FiringBefore design m_52773_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_52773_K0 : decide (FiringAfter design m_52773_K0 k_K0) = true := by decide +kernel
theorem Timing_52773_K0 : decide (Timing design m_52773_K0 timing) = true := by decide +kernel

theorem premises_52773_K0 : Premises design m_52773_K0 k_K0 timing := check_sound check_52773_K0

theorem inverterRead_52773_K0 : InverterRead timing (absentRead m_52773_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_52773_K0

theorem check_52773_K3 : check design m_52773_K3 k_K3 timing = true := by decide +kernel

theorem Order_52773_K3 : decide (Order design m_52773_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_52773_K3 : decide (SilenceBefore design m_52773_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_52773_K3 : decide (SilenceAfter design m_52773_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_52773_K3 : decide (FiringBefore design m_52773_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_52773_K3 : decide (FiringAfter design m_52773_K3 k_K3) = true := by decide +kernel
theorem Timing_52773_K3 : decide (Timing design m_52773_K3 timing) = true := by decide +kernel

theorem premises_52773_K3 : Premises design m_52773_K3 k_K3 timing := check_sound check_52773_K3

theorem inverterRead_52773_K3 : InverterRead timing (absentRead m_52773_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_52773_K3

theorem StateBound_52773 : decide (StateBound design (2571 / 3125 : Rat) (1209321 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

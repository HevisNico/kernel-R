import InverterInstanceTiming

/-! The kernel gate of inverter instance 93656 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_93656_K0 : Measures := ⟨(48099 / 100000 : Rat), (24437 / 50000 : Rat), (96973 / 200000 : Rat), (31 / 8000 : Rat), (137 / 1000000 : Rat), (4889 / 100000 : Rat), (1939 / 500000 : Rat), (1761 / 200000 : Rat), (19173 / 1000000 : Rat), (961041 / 1000000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (508943 / 1000000 : Rat), (19 / 100 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_93656_K3 : Measures := ⟨(48099 / 100000 : Rat), (24437 / 50000 : Rat), (96973 / 200000 : Rat), (31 / 8000 : Rat), (137 / 1000000 : Rat), (4889 / 100000 : Rat), (1939 / 500000 : Rat), (1761 / 200000 : Rat), (19173 / 1000000 : Rat), (961041 / 1000000 : Rat), (1013 / 1000000 : Rat), (507 / 500000 : Rat), (508943 / 1000000 : Rat), (47 / 250 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_93656_K0 : check design m_93656_K0 k_K0 timing = true := by decide +kernel

theorem Order_93656_K0 : decide (Order design m_93656_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_93656_K0 : decide (SilenceBefore design m_93656_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_93656_K0 : decide (SilenceAfter design m_93656_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_93656_K0 : decide (FiringBefore design m_93656_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_93656_K0 : decide (FiringAfter design m_93656_K0 k_K0) = true := by decide +kernel
theorem Timing_93656_K0 : decide (Timing design m_93656_K0 timing) = true := by decide +kernel

theorem premises_93656_K0 : Premises design m_93656_K0 k_K0 timing := check_sound check_93656_K0

theorem inverterRead_93656_K0 : InverterRead timing (absentRead m_93656_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_93656_K0

theorem check_93656_K3 : check design m_93656_K3 k_K3 timing = true := by decide +kernel

theorem Order_93656_K3 : decide (Order design m_93656_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_93656_K3 : decide (SilenceBefore design m_93656_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_93656_K3 : decide (SilenceAfter design m_93656_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_93656_K3 : decide (FiringBefore design m_93656_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_93656_K3 : decide (FiringAfter design m_93656_K3 k_K3) = true := by decide +kernel
theorem Timing_93656_K3 : decide (Timing design m_93656_K3 timing) = true := by decide +kernel

theorem premises_93656_K3 : Premises design m_93656_K3 k_K3 timing := check_sound check_93656_K3

theorem inverterRead_93656_K3 : InverterRead timing (absentRead m_93656_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_93656_K3

theorem StateBound_93656 : decide (StateBound design (440471 / 500000 : Rat) (1229619 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

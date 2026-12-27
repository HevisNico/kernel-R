import InverterInstanceTiming

/-! The kernel gate of inverter instance 23673 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_23673_K0 : Measures := ⟨(24011 / 50000 : Rat), (24437 / 50000 : Rat), (1514 / 3125 : Rat), (213 / 50000 : Rat), (149 / 1000000 : Rat), (437 / 12500 : Rat), (2153 / 500000 : Rat), (18223 / 1000000 : Rat), (107 / 10000 : Rat), (234207 / 250000 : Rat), (1007 / 1000000 : Rat), (63 / 62500 : Rat), (513949 / 1000000 : Rat), (193 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_23673_K3 : Measures := ⟨(24011 / 50000 : Rat), (24437 / 50000 : Rat), (1514 / 3125 : Rat), (213 / 50000 : Rat), (149 / 1000000 : Rat), (437 / 12500 : Rat), (2153 / 500000 : Rat), (18223 / 1000000 : Rat), (107 / 10000 : Rat), (234207 / 250000 : Rat), (1007 / 1000000 : Rat), (63 / 62500 : Rat), (513949 / 1000000 : Rat), (24 / 125 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_23673_K0 : check design m_23673_K0 k_K0 timing = true := by decide +kernel

theorem Order_23673_K0 : decide (Order design m_23673_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_23673_K0 : decide (SilenceBefore design m_23673_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_23673_K0 : decide (SilenceAfter design m_23673_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_23673_K0 : decide (FiringBefore design m_23673_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_23673_K0 : decide (FiringAfter design m_23673_K0 k_K0) = true := by decide +kernel
theorem Timing_23673_K0 : decide (Timing design m_23673_K0 timing) = true := by decide +kernel

theorem premises_23673_K0 : Premises design m_23673_K0 k_K0 timing := check_sound check_23673_K0

theorem inverterRead_23673_K0 : InverterRead timing (absentRead m_23673_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_23673_K0

theorem check_23673_K3 : check design m_23673_K3 k_K3 timing = true := by decide +kernel

theorem Order_23673_K3 : decide (Order design m_23673_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_23673_K3 : decide (SilenceBefore design m_23673_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_23673_K3 : decide (SilenceAfter design m_23673_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_23673_K3 : decide (FiringBefore design m_23673_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_23673_K3 : decide (FiringAfter design m_23673_K3 k_K3) = true := by decide +kernel
theorem Timing_23673_K3 : decide (Timing design m_23673_K3 timing) = true := by decide +kernel

theorem premises_23673_K3 : Premises design m_23673_K3 k_K3 timing := check_sound check_23673_K3

theorem inverterRead_23673_K3 : InverterRead timing (absentRead m_23673_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_23673_K3

theorem StateBound_23673 : decide (StateBound design (858799 / 1000000 : Rat) (75867 / 62500 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

import InverterInstanceTiming

/-! The kernel gate of inverter instance 12870 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_12870_K0 : Measures := ⟨(6007 / 12500 : Rat), (391 / 800 : Rat), (96931 / 200000 : Rat), (819 / 200000 : Rat), (147 / 1000000 : Rat), (9189 / 200000 : Rat), (2123 / 1000000 : Rat), (21847 / 1000000 : Rat), (3289 / 250000 : Rat), (972427 / 1000000 : Rat), (101 / 100000 : Rat), (1011 / 1000000 : Rat), (32403 / 62500 : Rat), (189 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_12870_K3 : Measures := ⟨(6007 / 12500 : Rat), (391 / 800 : Rat), (96931 / 200000 : Rat), (819 / 200000 : Rat), (147 / 1000000 : Rat), (9189 / 200000 : Rat), (2123 / 1000000 : Rat), (21847 / 1000000 : Rat), (3289 / 250000 : Rat), (972427 / 1000000 : Rat), (101 / 100000 : Rat), (1011 / 1000000 : Rat), (32403 / 62500 : Rat), (187 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_12870_K0 : check design m_12870_K0 k_K0 timing = true := by decide +kernel

theorem Order_12870_K0 : decide (Order design m_12870_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_12870_K0 : decide (SilenceBefore design m_12870_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_12870_K0 : decide (SilenceAfter design m_12870_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_12870_K0 : decide (FiringBefore design m_12870_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_12870_K0 : decide (FiringAfter design m_12870_K0 k_K0) = true := by decide +kernel
theorem Timing_12870_K0 : decide (Timing design m_12870_K0 timing) = true := by decide +kernel

theorem premises_12870_K0 : Premises design m_12870_K0 k_K0 timing := check_sound check_12870_K0

theorem inverterRead_12870_K0 : InverterRead timing (absentRead m_12870_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_12870_K0

theorem check_12870_K3 : check design m_12870_K3 k_K3 timing = true := by decide +kernel

theorem Order_12870_K3 : decide (Order design m_12870_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_12870_K3 : decide (SilenceBefore design m_12870_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_12870_K3 : decide (SilenceAfter design m_12870_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_12870_K3 : decide (FiringBefore design m_12870_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_12870_K3 : decide (FiringAfter design m_12870_K3 k_K3) = true := by decide +kernel
theorem Timing_12870_K3 : decide (Timing design m_12870_K3 timing) = true := by decide +kernel

theorem premises_12870_K3 : Premises design m_12870_K3 k_K3 timing := check_sound check_12870_K3

theorem inverterRead_12870_K3 : InverterRead timing (absentRead m_12870_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_12870_K3

theorem StateBound_12870 : decide (StateBound design (222811 / 250000 : Rat) (1222881 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

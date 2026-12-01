import InverterInstanceTiming

/-! The kernel gate of inverter instance 12272 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_12272_K0 : Measures := ⟨(6011 / 12500 : Rat), (611 / 1250 : Rat), (12121 / 25000 : Rat), (99 / 25000 : Rat), (81 / 500000 : Rat), (3857 / 100000 : Rat), (1093 / 250000 : Rat), (1361 / 200000 : Rat), (3361 / 1000000 : Rat), (934051 / 1000000 : Rat), (507 / 500000 : Rat), (203 / 200000 : Rat), (64329 / 125000 : Rat), (197 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_12272_K3 : Measures := ⟨(6011 / 12500 : Rat), (611 / 1250 : Rat), (12121 / 25000 : Rat), (99 / 25000 : Rat), (81 / 500000 : Rat), (3857 / 100000 : Rat), (1093 / 250000 : Rat), (1361 / 200000 : Rat), (3361 / 1000000 : Rat), (934051 / 1000000 : Rat), (507 / 500000 : Rat), (203 / 200000 : Rat), (64329 / 125000 : Rat), (39 / 200 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_12272_K0 : check design m_12272_K0 k_K0 timing = true := by decide +kernel

theorem Order_12272_K0 : decide (Order design m_12272_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_12272_K0 : decide (SilenceBefore design m_12272_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_12272_K0 : decide (SilenceAfter design m_12272_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_12272_K0 : decide (FiringBefore design m_12272_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_12272_K0 : decide (FiringAfter design m_12272_K0 k_K0) = true := by decide +kernel
theorem Timing_12272_K0 : decide (Timing design m_12272_K0 timing) = true := by decide +kernel

theorem premises_12272_K0 : Premises design m_12272_K0 k_K0 timing := check_sound check_12272_K0

theorem inverterRead_12272_K0 : InverterRead timing (absentRead m_12272_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_12272_K0

theorem check_12272_K3 : check design m_12272_K3 k_K3 timing = true := by decide +kernel

theorem Order_12272_K3 : decide (Order design m_12272_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_12272_K3 : decide (SilenceBefore design m_12272_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_12272_K3 : decide (SilenceAfter design m_12272_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_12272_K3 : decide (FiringBefore design m_12272_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_12272_K3 : decide (FiringAfter design m_12272_K3 k_K3) = true := by decide +kernel
theorem Timing_12272_K3 : decide (Timing design m_12272_K3 timing) = true := by decide +kernel

theorem premises_12272_K3 : Premises design m_12272_K3 k_K3 timing := check_sound check_12272_K3

theorem inverterRead_12272_K3 : InverterRead timing (absentRead m_12272_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_12272_K3

theorem StateBound_12272 : decide (StateBound design (6849 / 8000 : Rat) (1220699 / 1000000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

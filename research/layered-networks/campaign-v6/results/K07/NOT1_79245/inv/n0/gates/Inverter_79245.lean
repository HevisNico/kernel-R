import InverterInstanceTiming

/-! The kernel gate of inverter instance 79245 (SKY130 tt_mm, its seed), written by
research/circuit/inverter/instances/invinst/gate.py from its MEASURE.json. Each theorem asserts a verdict of
the Python mirror by `decide +kernel`; the file compiles only if the kernel agrees with every one. -/

namespace LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

open KernelR.Circuit.Gate LearnedCoincidence.MonotoneDNF.InverterInstance

def design : Design := ⟨(1 / 4 : Rat), (3 / 10 : Rat), (3 / 10 : Rat), (9 / 2 : Rat), (1 : Rat), (9 / 10 : Rat)⟩
def timing : InverterTiming := ⟨(1 / 4 : Rat), (2 / 5 : Rat), (13 / 20 : Rat)⟩

def m_79245_K0 : Measures := ⟨(24023 / 50000 : Rat), (48871 / 100000 : Rat), (96917 / 200000 : Rat), (33 / 8000 : Rat), (29 / 200000 : Rat), (9923 / 250000 : Rat), (291 / 100000 : Rat), (16711 / 1000000 : Rat), (8391 / 500000 : Rat), (482489 / 500000 : Rat), (199 / 200000 : Rat), (249 / 250000 : Rat), (511107 / 1000000 : Rat), (191 / 1000 : Rat)⟩
def k_K0 : Allowance := ⟨(0 : Rat), (0 : Rat)⟩

def m_79245_K3 : Measures := ⟨(24023 / 50000 : Rat), (48871 / 100000 : Rat), (96917 / 200000 : Rat), (33 / 8000 : Rat), (29 / 200000 : Rat), (9923 / 250000 : Rat), (291 / 100000 : Rat), (16711 / 1000000 : Rat), (8391 / 500000 : Rat), (482489 / 500000 : Rat), (199 / 200000 : Rat), (249 / 250000 : Rat), (511107 / 1000000 : Rat), (189 / 1000 : Rat)⟩
def k_K3 : Allowance := ⟨(1253 / 500000 : Rat), (2597 / 1000000 : Rat)⟩

theorem check_79245_K0 : check design m_79245_K0 k_K0 timing = true := by decide +kernel

theorem Order_79245_K0 : decide (Order design m_79245_K0 k_K0) = true := by decide +kernel
theorem SilenceBefore_79245_K0 : decide (SilenceBefore design m_79245_K0 k_K0) = true := by decide +kernel
theorem SilenceAfter_79245_K0 : decide (SilenceAfter design m_79245_K0 k_K0) = true := by decide +kernel
theorem FiringBefore_79245_K0 : decide (FiringBefore design m_79245_K0 k_K0) = true := by decide +kernel
theorem FiringAfter_79245_K0 : decide (FiringAfter design m_79245_K0 k_K0) = true := by decide +kernel
theorem Timing_79245_K0 : decide (Timing design m_79245_K0 timing) = true := by decide +kernel

theorem premises_79245_K0 : Premises design m_79245_K0 k_K0 timing := check_sound check_79245_K0

theorem inverterRead_79245_K0 : InverterRead timing (absentRead m_79245_K0) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_79245_K0

theorem check_79245_K3 : check design m_79245_K3 k_K3 timing = true := by decide +kernel

theorem Order_79245_K3 : decide (Order design m_79245_K3 k_K3) = true := by decide +kernel
theorem SilenceBefore_79245_K3 : decide (SilenceBefore design m_79245_K3 k_K3) = true := by decide +kernel
theorem SilenceAfter_79245_K3 : decide (SilenceAfter design m_79245_K3 k_K3) = true := by decide +kernel
theorem FiringBefore_79245_K3 : decide (FiringBefore design m_79245_K3 k_K3) = true := by decide +kernel
theorem FiringAfter_79245_K3 : decide (FiringAfter design m_79245_K3 k_K3) = true := by decide +kernel
theorem Timing_79245_K3 : decide (Timing design m_79245_K3 timing) = true := by decide +kernel

theorem premises_79245_K3 : Premises design m_79245_K3 k_K3 timing := check_sound check_79245_K3

theorem inverterRead_79245_K3 : InverterRead timing (absentRead m_79245_K3) ∧ InverterRead timing presentRead :=
  inverterRead_of_premises premises_79245_K3

theorem StateBound_79245 : decide (StateBound design (27643 / 31250 : Rat) (305157 / 250000 : Rat)) = true := by decide +kernel

end LearnedCoincidence.MonotoneDNF.InverterInstance.Instances

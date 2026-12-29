/-!
Exact algebra for Route D. The hypotheses concern quantities measured on a
common basis. Whether a simulation meets them is an empirical question.
All field and order structures come from Lean's standard library.
-/

namespace NatureEmissionsV8
open Std Lean.Grind Lean.Grind.Semiring Lean.Grind.CommSemiring Lean.Grind.AddCommGroup

variable {F : Type} [Field F]

/-- Isolation, fixed network, rerouting and full adaptation, in that order. -/
theorem exact_cross_scale_additive_decomposition (ΔI ΔF ΔR ΔA : F) :
    ΔA = ΔI + (ΔF - ΔI) + (ΔR - ΔF) + (ΔA - ΔR) := by
  have step (x y : F) : x + (y - x) = y := by rw [add_comm, sub_add_cancel]
  rw [step, step, step]

theorem amf_exact_scaling (ΔI ΔA AMF : F) (hne : ΔI ≠ 0) (h : AMF = ΔA / ΔI) :
    AMF * ΔI = ΔA := by
  rw [h, Field.div_eq_mul_inv, mul_assoc, Field.inv_mul_cancel hne, mul_one]

theorem exact_cordon_substitution_identity
    (macroAll macroOutside macroCordon microCordon : F)
    (partition : macroAll = macroOutside + macroCordon) :
    macroAll - macroCordon + microCordon = macroOutside + microCordon := by
  rw [partition, add_sub_cancel]

/-- The unit service-load boundary, independent of the emissions contour. -/
theorem exact_critical_demand_boundary (X₀ d p ε pi4 : F)
    (hX : X₀ ≠ 0) (hp : 1 + p * ε ≠ 0) (hpi : 1 - pi4 ≠ 0) :
    X₀ * d * (1 + p * ε) / (1 - pi4) = 1 ↔
      d = (1 - pi4) / (X₀ * (1 + p * ε)) := by
  have hden : X₀ * (1 + p * ε) ≠ 0 := by
    intro h
    have hz := congrArg (fun z => X₀⁻¹ * z) h
    rw [← mul_assoc, Field.inv_mul_cancel hX, one_mul, mul_zero] at hz
    exact hp hz
  rw [mul_comm X₀ d, mul_assoc, Field.div_eq_mul_inv, Field.div_eq_mul_inv]
  constructor
  · intro h
    have heq := congrArg (fun z => z * (1 - pi4)) h
    rw [mul_assoc _ (1 - pi4)⁻¹, Field.inv_mul_cancel hpi, mul_one, one_mul] at heq
    exact (calc
      d = d * (X₀ * (1 + p * ε)) * (X₀ * (1 + p * ε))⁻¹ := by
        rw [mul_assoc, Field.mul_inv_cancel hden, mul_one]
      _ = _ := congrArg (· * (X₀ * (1 + p * ε))⁻¹) heq)
  · intro h
    rw [h, mul_assoc _ _ (X₀ * (1 + p * ε)), Field.inv_mul_cancel hden,
        mul_one, Field.mul_inv_cancel hpi]

section Ordered
variable [LE F] [LT F] [IsLinearOrder F] [LawfulOrderLT F] [OrderedRing F]

/-- The command is bounded by both speeds. Withholding cannot add eligibility. -/
theorem grg_non_acceleration_and_grgh_refinement
    [Min F] [Max F] [LawfulOrderInf F] [LawfulOrderSup F]
    (vCmd v vLim vStar bC Δt g ℓ : F)
    (cmd : vCmd = min v (min vLim (max vStar (v - bC * Δt))))
    (hg : g = 0 ∨ g = 1) (hℓ : ℓ = 0 ∨ ℓ = 1) :
    vCmd ≤ v ∧ vCmd ≤ vLim ∧ g * (1 - ℓ) ≤ g := by
  have bound : vCmd ≤ min v (min vLim (max vStar (v - bC * Δt))) := by
    rw [cmd]
    exact IsPreorder.le_refl _
  obtain ⟨hv, hrest⟩ := (LawfulOrderInf.le_min_iff _ _ _).mp bound
  refine ⟨hv, ((LawfulOrderInf.le_min_iff _ _ _).mp hrest).1, ?_⟩
  cases hg with
  | inl h => rw [h, zero_mul]; exact IsPreorder.le_refl _
  | inr h =>
    rw [h, one_mul]
    cases hℓ with
    | inl h =>
      have h₁ : (1 : F) - 0 = 1 := sub_eq_iff.mpr (add_zero _).symm
      rw [h, h₁]
      exact IsPreorder.le_refl _
    | inr h => rw [h, sub_self]; exact le_of_lt OrderedRing.zero_lt_one

private theorem translate_lt {x y : F} (h : x < y) (z : F) : x + z < y + z := by
  obtain ⟨le, nle⟩ := (LawfulOrderLT.lt_iff _ _).mp h
  exact (LawfulOrderLT.lt_iff _ _).mpr
    ⟨OrderedAdd.add_le_left le z, fun h' => nle ((OrderedAdd.add_le_left_iff z).mpr h')⟩

/-- Signed change per unit exposure for benefit b and loss l. -/
def deltaE (b l ω : F) : F := -(1 - ω) * b + ω * l

theorem exact_breakeven_vulnerable_share (b l ω : F) (hb : 0 < b) (hl : 0 < l) :
    let ωStar := b / (b + l)
    deltaE b l ωStar = 0 ∧
    deltaE b l ω = (b + l) * (ω - ωStar) ∧
    (ω < ωStar → deltaE b l ω < 0) ∧
    (ωStar < ω → 0 < deltaE b l ω) := by
  intro ωStar
  have hsum : 0 < b + l := by
    have h := translate_lt hb l
    rw [AddCommMonoid.zero_add] at h
    exact (LawfulOrderLT.lt_iff _ _).mpr
      ⟨IsPreorder.le_trans _ _ _ (le_of_lt hl) (le_of_lt h), fun hle =>
        ((LawfulOrderLT.lt_iff _ _).mp hl).2 (IsPreorder.le_trans _ _ _ (le_of_lt h) hle)⟩
  have hn : b + l ≠ 0 := by
    intro h
    rw [h] at hsum
    exact ((LawfulOrderLT.lt_iff _ _).mp hsum).2 (IsPreorder.le_refl _)
  have root : (b + l) * ωStar = b := by
    rw [mul_comm, amf_exact_scaling _ _ _ hn rfl]
  have linear (x : F) : deltaE b l x = (b + l) * x - b := by
    have offset : -(1 - x) + 1 = x := by
      calc
        _ = -(1 - x) + (1 - x + x) := congrArg (-(1 - x) + ·) sub_add_cancel.symm
        _ = x := by rw [← add_assoc, neg_add_cancel, AddCommMonoid.zero_add]
    symm
    apply sub_eq_iff.mpr
    unfold deltaE
    have scaled := congrArg (· * b) offset
    rw [right_distrib, one_mul] at scaled
    rw [add_assoc, add_comm (x * l) b, ← add_assoc, scaled, mul_comm (b + l) x,
        left_distrib]
  have factor : deltaE b l ω = (b + l) * (ω - ωStar) := by
    rw [linear]
    apply sub_eq_iff.mpr
    calc
      _ = (b + l) * (ω - ωStar) + (b + l) * ωStar := by rw [← left_distrib, sub_add_cancel]
      _ = _ := by rw [root]
  have zeroAt : deltaE b l ωStar = 0 := by rw [linear, root, sub_self]
  have increasing {x y : F} (h : x < y) : deltaE b l x < deltaE b l y := by
    rw [linear, linear, sub_eq_add_neg, sub_eq_add_neg]
    exact translate_lt (OrderedRing.mul_lt_mul_of_pos_left h hsum) (-b)
  exact ⟨zeroAt, factor, fun h => zeroAt ▸ increasing h, fun h => zeroAt ▸ increasing h⟩

end Ordered

theorem exact_signed_net_electricity_conservation
    [LE F] [IsPreorder F] [OrderedAdd F] (gross regen net : F)
    (hg : 0 ≤ gross) (hr : 0 ≤ regen) (balance : net = gross - regen) :
    -(gross + regen) ≤ net ∧ net ≤ gross + regen := by
  have increase (x y : F) (h : 0 ≤ y) : x ≤ x + y := by
    have hx := OrderedAdd.add_le_left h x
    rw [AddCommMonoid.zero_add, add_comm y x] at hx
    exact hx
  rw [balance]
  constructor
  · apply (OrderedAdd.add_le_left_iff (gross + regen)).mpr
    rw [neg_add_cancel, add_comm gross regen, ← add_assoc, sub_add_cancel]
    exact IsPreorder.le_trans _ _ _ hg (increase _ _ hg)
  · apply (OrderedAdd.add_le_left_iff regen).mpr
    rw [sub_add_cancel]
    exact IsPreorder.le_trans _ _ _ (increase _ _ hr) (increase _ _ hr)

/-- The denominator removes pre-window arrivals and removals. -/
theorem exact_scored_cohort_conservation (D due Apre Mpre A R W M : F)
    (scored : D = due - (Apre + Mpre)) (partition : D = A + R + W + M) (hne : D ≠ 0) :
    D - (A + R + W + M) = 0 ∧ A / D + (R + W + M) / D = 1 := by
  constructor
  · have balance := scored.symm.trans partition
    rw [scored, balance, sub_self]
  · rw [Field.div_eq_mul_inv, Field.div_eq_mul_inv, ← right_distrib,
        ← add_assoc, ← add_assoc, ← partition, Field.mul_inv_cancel hne]

end NatureEmissionsV8

#print axioms NatureEmissionsV8.exact_cross_scale_additive_decomposition
#print axioms NatureEmissionsV8.amf_exact_scaling
#print axioms NatureEmissionsV8.exact_cordon_substitution_identity
#print axioms NatureEmissionsV8.grg_non_acceleration_and_grgh_refinement
#print axioms NatureEmissionsV8.exact_critical_demand_boundary
#print axioms NatureEmissionsV8.exact_breakeven_vulnerable_share
#print axioms NatureEmissionsV8.exact_signed_net_electricity_conservation
#print axioms NatureEmissionsV8.exact_scored_cohort_conservation

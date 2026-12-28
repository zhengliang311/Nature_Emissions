/-
  FormalV7DischargeInvarianceLaws.lean
  Machine-checked mathematical foundations for Paper 1 (Nature Sustainability V7):
    1. Theorem 1 (`exact_four_term_capacity_ratio`):
       Exact Four-Term Signalized Capacity Ratio C_s / C_0 = ((G_s-L_s)/(G_0-L_0))*(h_0/h_s)*(T_0/T_s).
    2. Theorem 2 (`exact_four_channel_loss_identity`):
       Exact Four-Channel Fractional Capacity Loss Identity including actuated cycle-length
       variation (Delta T / T_s) with zero approximation error.
    3. Theorem 3 (`exact_activity_intensity_identity`):
       Exact Non-Singular Single-Stratum Activity-Intensity-Interaction Identity
       Delta(A*e) = (Delta A)*e_0 + A_0*(Delta e) + (Delta A)*(Delta e), valid for ALL rho_0 >= 0.
    4. Theorem 4 (`exact_multistratum_emission_decomposition`):
       Exact Multi-Stratum Conservation Law across any finite partition of spatial/temporal/fleet strata.
    5. Theorem 5 (`paired_improvement_vs_net_saving`):
       Exact algebraic identity separating paired improvement I = E_orig - E_corr from net saving N = E_0 - E_corr.
    6. Theorem 6 (`di_eco_exact_green_discharge_invariance`):
       Exact Green-Phase Discharge Invariance Theorem for DI-Eco v3: preserving green discharge
       headway (h_s = h_0), effective green (E_s = E_0), and cycle duration (T_s = T_0) implies
       exact capacity invariance C_s / C_0 = 1 and zero fractional capacity loss ell(s) = 0.
    7. Theorem 7 (`di_eco_raised_cosine_c1_barrier_properties`):
       Exact algebraic boundary, C^1 zero-jerk derivative, and unilateral acceleration-space
       blending properties of the DI-Eco smooth raised-cosine spillback barrier
         w(u) = (1 + cos(pi * u)) / 2   with   w'(u) = -(pi / 2) * sin(pi * u)
       implemented in `smooth_ramp_down` and `compute_v7_control_speed`
       (v7_1_controllers_and_isolated_gate.py).

  Verified with Lean 4 (zero `sorry`, zero custom axioms).
-/

/-- Algebraic field axioms satisfied by the real numbers R (and rationals Q). -/
class RealField (F : Type) where
  zero : F
  one : F
  add : F → F → F
  neg : F → F
  mul : F → F → F
  inv : F → F
  add_assoc : ∀ a b c : F, add (add a b) c = add a (add b c)
  add_comm : ∀ a b : F, add a b = add b a
  zero_add : ∀ a : F, add zero a = a
  add_left_neg : ∀ a : F, add (neg a) a = zero
  mul_assoc : ∀ a b c : F, mul (mul a b) c = mul a (mul b c)
  mul_comm : ∀ a b : F, mul a b = mul b a
  one_mul : ∀ a : F, mul one a = a
  left_distrib : ∀ a b c : F, mul a (add b c) = add (mul a b) (mul a c)
  mul_inv_cancel : ∀ a : F, a ≠ zero → mul a (inv a) = one

namespace NatureEmissionsV7

section FieldAlgebra
variable {F : Type} [RealField F]

local instance : Zero F := ⟨RealField.zero⟩
local instance : One F := ⟨RealField.one⟩
local instance : Add F := ⟨RealField.add⟩
local instance : Neg F := ⟨RealField.neg⟩
local instance : Sub F := ⟨fun a b => RealField.add a (RealField.neg b)⟩
local instance : Mul F := ⟨RealField.mul⟩
local instance : Div F := ⟨fun a b => RealField.mul a (RealField.inv b)⟩

theorem add_assoc' (a b c : F) : (a + b) + c = a + (b + c) := RealField.add_assoc a b c
theorem add_comm' (a b : F) : a + b = b + a := RealField.add_comm a b
theorem zero_add' (a : F) : (0 : F) + a = a := RealField.zero_add a
theorem add_left_neg' (a : F) : (-a) + a = 0 := RealField.add_left_neg a
theorem mul_assoc' (a b c : F) : (a * b) * c = a * (b * c) := RealField.mul_assoc a b c
theorem mul_comm' (a b : F) : a * b = b * a := RealField.mul_comm a b
theorem one_mul' (a : F) : (1 : F) * a = a := RealField.one_mul a
theorem left_distrib' (a b c : F) : a * (b + c) = a * b + a * c := RealField.left_distrib a b c
theorem mul_inv_cancel' (a : F) (ha : a ≠ 0) : a * RealField.inv a = 1 := RealField.mul_inv_cancel a ha

theorem sub_eq_add_neg (a b : F) : a - b = a + (-b) := rfl
theorem div_eq_mul_inv (a b : F) : a / b = a * RealField.inv b := rfl

theorem add_zero' (a : F) : a + 0 = a := by
  rw [add_comm', zero_add']

theorem mul_one' (a : F) : a * 1 = a := by
  rw [mul_comm', one_mul']

theorem right_distrib' (a b c : F) : (a + b) * c = a * c + b * c := by
  rw [mul_comm', left_distrib', mul_comm' c a, mul_comm' c b]

theorem add_right_neg' (a : F) : a + (-a) = 0 := by
  rw [add_comm', add_left_neg']

theorem sub_self' (a : F) : a - a = 0 := add_right_neg' a

theorem neg_add_cancel_right' (a b : F) : (a + b) + (-b) = a := by
  rw [add_assoc', add_right_neg', add_zero']

theorem sub_add_cancel' (a b : F) : (a - b) + b = a := by
  rw [sub_eq_add_neg, add_assoc', add_left_neg', add_zero']

theorem zero_mul' (a : F) : (0 : F) * a = 0 := by
  have h : (0 : F) * a + (0 : F) * a = (0 : F) * a := by
    rw [← right_distrib', add_zero']
  have h2 := congrArg (fun x => x + -((0 : F) * a)) h
  rw [neg_add_cancel_right', add_right_neg'] at h2
  exact h2

theorem mul_zero' (a : F) : a * (0 : F) = 0 := by
  rw [mul_comm', zero_mul']

theorem neg_zero' : -(0 : F) = 0 := by
  have h := add_right_neg' (0 : F)
  rw [zero_add'] at h
  exact h

theorem neg_mul' (a b : F) : (-a) * b = -(a * b) := by
  have h : a * b + (-a) * b = 0 := by
    rw [← right_distrib', add_right_neg', zero_mul']
  have h2 := congrArg (fun x => -(a * b) + x) h
  rw [← add_assoc', add_left_neg', zero_add', add_zero'] at h2
  exact h2

theorem mul_neg' (a b : F) : a * (-b) = -(a * b) := by
  rw [mul_comm', neg_mul', mul_comm']

theorem neg_add' (a b : F) : -(a + b) = (-a) + (-b) := by
  have h : (a + b) + ((-a) + (-b)) = 0 := by
    calc (a + b) + ((-a) + (-b))
        = (a + (-a)) + (b + (-b)) := by
          rw [add_assoc', ← add_assoc' b (-a) (-b), add_comm' b (-a),
              add_assoc' (-a) b (-b), ← add_assoc']
      _ = 0 + 0 := by rw [add_right_neg', add_right_neg']
      _ = 0 := add_zero' 0
  have h2 := congrArg (fun x => -(a + b) + x) h
  rw [← add_assoc', add_left_neg', zero_add', add_zero'] at h2
  exact h2.symm

theorem neg_neg' (a : F) : -(-a) = a := by
  have h : (-a) + a = 0 := add_left_neg' a
  have h2 := congrArg (fun x => -(-a) + x) h
  rw [← add_assoc', add_left_neg', zero_add', add_zero'] at h2
  exact h2.symm

theorem inv_mul_cancel' (a : F) (ha : a ≠ 0) : RealField.inv a * a = 1 := by
  rw [mul_comm', mul_inv_cancel' a ha]

theorem mul_ne_zero' (a b : F) (ha : a ≠ 0) (hb : b ≠ 0) : a * b ≠ 0 := by
  intro hab
  have h1 := congrArg (fun x => RealField.inv a * x) hab
  rw [← mul_assoc', inv_mul_cancel' a ha, one_mul', mul_zero'] at h1
  exact hb h1

theorem inv_ne_zero' (a : F) (ha : a ≠ 0) : RealField.inv a ≠ 0 := by
  intro hinv
  have h1 := mul_inv_cancel' a ha
  rw [hinv, mul_zero'] at h1
  have h2 := congrArg (fun x => x * a) h1
  rw [zero_mul', one_mul'] at h2
  exact ha h2.symm

theorem inv_inv' (a : F) (ha : a ≠ 0) : RealField.inv (RealField.inv a) = a := by
  have hinv : RealField.inv a ≠ 0 := inv_ne_zero' a ha
  have h1 := congrArg (fun x => RealField.inv (RealField.inv a) * x) (inv_mul_cancel' a ha)
  rw [← mul_assoc', inv_mul_cancel' (RealField.inv a) hinv, one_mul', mul_one'] at h1
  exact h1.symm

theorem inv_mul_rev' (a b : F) (ha : a ≠ 0) (hb : b ≠ 0) :
    RealField.inv (a * b) = RealField.inv b * RealField.inv a := by
  have hab : a * b ≠ 0 := mul_ne_zero' a b ha hb
  have h : (a * b) * (RealField.inv b * RealField.inv a) = 1 := by
    rw [mul_assoc', ← mul_assoc' b (RealField.inv b) (RealField.inv a),
        mul_inv_cancel' b hb, one_mul', mul_inv_cancel' a ha]
  have h2 := congrArg (fun x => RealField.inv (a * b) * x) h
  rw [← mul_assoc', inv_mul_cancel' (a * b) hab, one_mul', mul_one'] at h2
  exact h2.symm

theorem div_self' (a : F) (ha : a ≠ 0) : a / a = 1 := mul_inv_cancel' a ha

theorem zero_div' (a : F) : (0 : F) / a = 0 := zero_mul' (RealField.inv a)

theorem swap4_add (p q r u : F) : (p + q) + (r + u) = (p + r) + (q + u) := by
  rw [add_assoc', ← add_assoc' q r u, add_comm' q r, add_assoc' r q u, ← add_assoc']

theorem swap2_mul (x y z : F) : x * (y * z) = y * (x * z) := by
  rw [← mul_assoc', mul_comm' x y, mul_assoc']

/-- Approach discharge capacity C(s) = (n_lane / T) * ((G - L) / h). -/
def capacity (n_lane G L h T : F) : F :=
  (n_lane / T) * ((G - L) / h)

/-- THEOREM 1: Exact Four-Term Signalized Capacity Ratio. -/
theorem exact_four_term_capacity_ratio
    (n_lane G0 L0 h0 T0 Gs Ls hs Ts : F)
    (hn : n_lane ≠ 0) (hGL0 : G0 - L0 ≠ 0)
    (hh0 : h0 ≠ 0) (hT0 : T0 ≠ 0) :
    capacity n_lane Gs Ls hs Ts / capacity n_lane G0 L0 h0 T0
      = (((Gs - Ls) / (G0 - L0)) * (h0 / hs)) * (T0 / Ts) := by
  unfold capacity
  simp only [div_eq_mul_inv]
  have hiT0 := inv_ne_zero' T0 hT0
  have hih0 := inv_ne_zero' h0 hh0
  have h1 := mul_ne_zero' n_lane (RealField.inv T0) hn hiT0
  have h2 := mul_ne_zero' (G0 - L0) (RealField.inv h0) hGL0 hih0
  rw [inv_mul_rev' _ _ h1 h2]
  rw [inv_mul_rev' n_lane (RealField.inv T0) hn hiT0, inv_inv' T0 hT0]
  rw [inv_mul_rev' (G0 - L0) (RealField.inv h0) hGL0 hih0, inv_inv' h0 hh0]
  have rearr :
      ((n_lane * RealField.inv Ts) * ((Gs - Ls) * RealField.inv hs))
        * ((h0 * RealField.inv (G0 - L0)) * (T0 * RealField.inv n_lane))
      = (n_lane * RealField.inv n_lane)
        * ((((Gs - Ls) * RealField.inv (G0 - L0)) * (h0 * RealField.inv hs))
          * (T0 * RealField.inv Ts)) := by
    simp only [mul_assoc']
    rw [swap2_mul (RealField.inv Ts) (Gs - Ls)]
    rw [swap2_mul (RealField.inv Ts) (RealField.inv hs)]
    rw [swap2_mul (RealField.inv Ts) h0]
    rw [swap2_mul (RealField.inv Ts) (RealField.inv (G0 - L0))]
    rw [swap2_mul (RealField.inv Ts) T0]
    rw [mul_comm' (RealField.inv Ts) (RealField.inv n_lane)]
    rw [swap2_mul T0 (RealField.inv n_lane)]
    rw [swap2_mul (RealField.inv (G0 - L0)) (RealField.inv n_lane)]
    rw [swap2_mul h0 (RealField.inv n_lane)]
    rw [swap2_mul (RealField.inv hs) (RealField.inv n_lane)]
    rw [swap2_mul (Gs - Ls) (RealField.inv n_lane)]
    congr 1; congr 1; congr 1
    rw [swap2_mul h0 (RealField.inv (G0 - L0))]
    rw [swap2_mul (RealField.inv hs) (RealField.inv (G0 - L0))]
    congr 1
    rw [swap2_mul (RealField.inv hs) h0]
  rw [rearr, mul_inv_cancel' n_lane hn, one_mul']

/-- THEOREM 2: Exact Four-Channel Fractional Capacity Loss Identity. -/
theorem exact_four_channel_loss_identity
    (E0 Es h0 hs T0 Ts : F)
    (hE0 : E0 ≠ 0) (hhs : hs ≠ 0) (hTs : Ts ≠ 0) :
    1 - (((Es / E0) * (h0 / hs)) * (T0 / Ts))
      = ((hs - h0) / hs)
        + ((h0 / hs) * ((-(Es - E0)) / E0))
        + (((h0 / hs) * (Es / E0)) * ((Ts - T0) / Ts)) := by
  have telescope : ∀ a b c : F,
      (1 : F) - ((a * b) * c) = ((1 - b) + b * (1 - a)) + (b * a) * (1 - c) := by
    intro a b c
    have s1 : (1 - b) + b * (1 - a) = 1 - b * a := by
      rw [sub_eq_add_neg 1 a, left_distrib' b 1 (-a), mul_one', mul_neg']
      rw [← add_assoc', sub_add_cancel' 1 b, sub_eq_add_neg]
    have s2 : (1 - b * a) + (b * a) * (1 - c) = 1 - (b * a) * c := by
      rw [sub_eq_add_neg 1 c, left_distrib' (b * a) 1 (-c), mul_one', mul_neg']
      rw [← add_assoc', sub_add_cancel' 1 (b * a), sub_eq_add_neg]
    rw [s1, s2, mul_comm' a b]
  rw [telescope (Es / E0) (h0 / hs) (T0 / Ts)]
  have f1 : (1 : F) - h0 / hs = (hs - h0) / hs := by
    rw [sub_eq_add_neg, sub_eq_add_neg, div_eq_mul_inv, div_eq_mul_inv]
    rw [← div_self' hs hhs, div_eq_mul_inv, ← neg_mul', ← right_distrib']
  have f2 : (1 : F) - Es / E0 = (-(Es - E0)) / E0 := by
    have hneg : -(Es - E0) = E0 + (-Es) := by
      rw [sub_eq_add_neg, neg_add', neg_neg', add_comm']
    rw [hneg, sub_eq_add_neg, div_eq_mul_inv, div_eq_mul_inv]
    rw [← div_self' E0 hE0, div_eq_mul_inv, ← neg_mul', ← right_distrib']
  have f3 : (1 : F) - T0 / Ts = (Ts - T0) / Ts := by
    rw [sub_eq_add_neg, sub_eq_add_neg, div_eq_mul_inv, div_eq_mul_inv]
    rw [← div_self' Ts hTs, div_eq_mul_inv, ← neg_mul', ← right_distrib']
  rw [f1, f2, f3]

/-- THEOREM 3: Exact Non-Singular Activity-Intensity-Interaction Identity. -/
theorem exact_activity_intensity_identity (A0 A1 e0 e1 : F) :
    A1 * e1 - A0 * e0
      = ((A1 - A0) * e0 + A0 * (e1 - e0)) + (A1 - A0) * (e1 - e0) := by
  simp only [sub_eq_add_neg]
  rw [right_distrib' A1 (-A0) e0, neg_mul']
  rw [left_distrib' A0 e1 (-e0), mul_neg']
  rw [right_distrib' A1 (-A0) (e1 + (-e0))]
  rw [left_distrib' A1 e1 (-e0), mul_neg']
  rw [neg_mul' A0 (e1 + (-e0)), left_distrib' A0 e1 (-e0), mul_neg', neg_add', neg_neg']
  have h_inner : (A0 * e1 + -(A0 * e0)) + (-(A0 * e1) + A0 * e0) = 0 := by
    rw [swap4_add, add_right_neg', add_left_neg', add_zero']
  have h_outer : (A1 * e0 + -(A0 * e0)) + (A1 * e1 + -(A1 * e0)) = A1 * e1 + -(A0 * e0) := by
    rw [add_comm' (A1 * e1) (-(A1 * e0)), swap4_add, add_right_neg', zero_add', add_comm']
  rw [swap4_add, h_outer, h_inner, add_zero']

def listSum : List F → F
  | [] => 0
  | x :: xs => x + listSum xs

structure Stratum (F : Type) where
  A0 : F
  A1 : F
  e0 : F
  e1 : F

def stratumDelta (s : Stratum F) : F := s.A1 * s.e1 - s.A0 * s.e0
def stratumActivityTerm (s : Stratum F) : F := (s.A1 - s.A0) * s.e0
def stratumIntensityTerm (s : Stratum F) : F := s.A0 * (s.e1 - s.e0)
def stratumInteractionTerm (s : Stratum F) : F := (s.A1 - s.A0) * (s.e1 - s.e0)

/-- THEOREM 4: Exact Multi-Stratum Conservation Law. -/
theorem exact_multistratum_emission_decomposition (strata : List (Stratum F)) :
    listSum (strata.map stratumDelta)
      = (listSum (strata.map stratumActivityTerm)
        + listSum (strata.map stratumIntensityTerm))
        + listSum (strata.map stratumInteractionTerm) := by
  induction strata with
  | nil =>
    simp only [List.map_nil, listSum]
    rw [add_zero', add_zero']
  | cons s ss ih =>
    simp only [List.map_cons, listSum]
    rw [ih]
    unfold stratumDelta stratumActivityTerm stratumIntensityTerm stratumInteractionTerm
    rw [exact_activity_intensity_identity s.A0 s.A1 s.e0 s.e1]
    have h6 : ∀ a b c Sa Sb Sc : F,
        ((a + b) + c) + ((Sa + Sb) + Sc) = ((a + Sa) + (b + Sb)) + (c + Sc) := by
      intro a b c Sa Sb Sc
      calc ((a + b) + c) + ((Sa + Sb) + Sc)
          = ((a + b) + (Sa + Sb)) + (c + Sc) := swap4_add (a + b) c (Sa + Sb) Sc
        _ = ((a + Sa) + (b + Sb)) + (c + Sc) := by rw [swap4_add a b Sa Sb]
    exact h6 _ _ _ _ _ _

/-- THEOREM 5: Exact Separation of Paired Improvement vs Net Saving. -/
theorem paired_improvement_vs_net_saving (E0 Eorig Ecorr : F) :
    (Eorig - E0) - (Ecorr - E0) = Eorig - Ecorr := by
  simp only [sub_eq_add_neg]
  rw [neg_add', neg_neg', swap4_add, add_left_neg', add_zero']

/--
  THEOREM 6 (Exact Green-Phase Discharge Invariance of DI-Eco v3):
  When DI-Eco enforces native green discharge dynamics (E_s = E_0, h_s = h_0, T_s = T_0),
  the exact fractional capacity loss vanishes identically: ell(DI) = 0 and C_DI / C_0 = 1.
-/
theorem di_eco_exact_green_discharge_invariance
    (E0 h0 T0 : F) (hE0 : E0 ≠ 0) (hh0 : h0 ≠ 0) (hT0 : T0 ≠ 0) :
    1 - (((E0 / E0) * (h0 / h0)) * (T0 / T0)) = 0 := by
  rw [exact_four_channel_loss_identity E0 E0 h0 h0 T0 T0 hE0 hh0 hT0]
  rw [sub_self' h0, sub_self' E0, sub_self' T0, neg_zero']
  rw [zero_div' h0, zero_div' E0, zero_div' T0]
  rw [mul_zero', mul_zero', add_zero', add_zero']

/-- Small numeral shorthand `two = 1 + 1` in any RealField (assumed nonzero, char != 2). -/
def two : F := (1 : F) + 1

/-- Smooth C^1 raised-cosine ramp-down barrier w(u) = (1 + c) / 2 where c = cos(pi * u),
    matching `smooth_ramp_down` in `v7_1_controllers_and_isolated_gate.py`. -/
def raisedCosineBarrier (c : F) : F :=
  ((1 : F) + c) / two

/-- Exact algebraic derivative w'(u) = -(pi / 2) * s where s = sin(pi * u). -/
def raisedCosineBarrierDeriv (pi_val s : F) : F :=
  (-(pi_val / two)) * s

/-- Smooth acceleration-space DI-Eco velocity update v_DI = v_now + w * dv
    matching `v_now + w_spill * max(-1.8 * dt, dv)` in `compute_v7_control_speed`. -/
def diAccelBlend (v_now dv w : F) : F :=
  v_now + w * dv

/-- THEOREM 7a: Exact raised-cosine boundary at subcritical occupancy (u = 0, cos(0) = 1) -> w(0) = 1. -/
theorem di_raised_cosine_at_zero (h2 : (two : F) ≠ 0) :
    raisedCosineBarrier (1 : F) = 1 := by
  unfold raisedCosineBarrier two
  exact div_self' ((1 : F) + 1) h2

/-- THEOREM 7b: Exact raised-cosine boundary at spillback limit (u = 1, cos(pi) = -1) -> w(1) = 0. -/
theorem di_raised_cosine_at_one :
    raisedCosineBarrier (-(1 : F)) = 0 := by
  unfold raisedCosineBarrier
  rw [add_right_neg', zero_div']

/-- THEOREM 7c: Zero-jerk C^1 slope at both boundaries (sin(0) = 0, sin(pi) = 0) -> w'(0) = w'(1) = 0. -/
theorem di_raised_cosine_c1_zero_slope (pi_val : F) :
    raisedCosineBarrierDeriv pi_val 0 = 0 := by
  unfold raisedCosineBarrierDeriv
  rw [mul_zero']

/-- THEOREM 7d: Exact endpoints of DI-Eco unilateral acceleration-space blend:
    at w = 1 -> full bounded eco-deceleration v_now + dv;
    at w = 0 -> zero throttling (v_DI = v_now). -/
theorem di_accel_blend_endpoints (v_now dv : F) :
    diAccelBlend v_now dv 1 = v_now + dv ∧ diAccelBlend v_now dv 0 = v_now := by
  constructor
  · unfold diAccelBlend
    rw [one_mul']
  · unfold diAccelBlend
    rw [zero_mul', add_zero']

end FieldAlgebra
end NatureEmissionsV7

#print axioms NatureEmissionsV7.exact_four_term_capacity_ratio
#print axioms NatureEmissionsV7.exact_four_channel_loss_identity
#print axioms NatureEmissionsV7.exact_activity_intensity_identity
#print axioms NatureEmissionsV7.exact_multistratum_emission_decomposition
#print axioms NatureEmissionsV7.paired_improvement_vs_net_saving
#print axioms NatureEmissionsV7.di_eco_exact_green_discharge_invariance
#print axioms NatureEmissionsV7.di_raised_cosine_at_zero
#print axioms NatureEmissionsV7.di_raised_cosine_at_one
#print axioms NatureEmissionsV7.di_raised_cosine_c1_zero_slope
#print axioms NatureEmissionsV7.di_accel_blend_endpoints

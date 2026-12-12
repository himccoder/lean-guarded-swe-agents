/-
GuardPolicy: the decision procedure of the DeepSWE submission guard, with its correctness properties proved.

Pipeline at guard time (inside the agent's container, when the agent submits):
  probes/*.sh + regression.sh  --(observations)-->  Report  --(this file: `decide`)-->  accept | refuse reasons
The probes are bash (they observe the program); the *predicates* that turn observations into a decision live here.

Input  (stdin, one record per line, whitespace separated; written by mswea_guard.py):
  policy <name>                                  one of: explicit_only, default, strict
  rejections <n>                                 refusals already issued in this run
  max_rejections <n>
  regression <ran|noinfo>
  req <id> <kind> <category> <base:pass|fail> <outcome:holds|violated|noinfo>
  newfail <test id>                              a test that passed on the base repo and does not pass now
Output (stdout):
  DECISION accept <why>        or        DECISION refuse
  REASON <req id>              one per blocking requirement (refuse only)
  REGRESSION <test id>         one per cited regression (refuse only)
  ADVISORY <req id>            violated requirements that do not block on their own (shown as hints)
Exit code 0 on success, 3 on malformed input (the gate then accepts: the guard fails open).
-/

namespace GuardPolicy

inductive Kind where
  | explicit | implied | ambiguous
  deriving DecidableEq, Repr

inductive Category where
  | newBehavior | preserveBehavior | interface | errorHandling | outputFormat | process
  deriving DecidableEq, Repr

inductive Outcome where
  | holds | violated | noInfo
  deriving DecidableEq, Repr

structure ReqResult where
  id : String
  kind : Kind
  category : Category
  basePass : Bool          -- base_expected = pass (existing behavior that must be preserved)
  outcome : Outcome
  deriving Repr

structure Report where
  reqs : List ReqResult
  regressionRan : Bool
  newlyFailing : List String
  rejections : Nat
  maxRejections : Nat
  deriving Repr

/-- A guard policy: which requirement kinds may block a submission, and whether regressions may. -/
structure Policy where
  name : String
  blocksKind : Kind → Bool
  useRegression : Bool
  /-- More newly failing tests than this reads as a deliberate behavior change or a broken build, not a
      targeted regression; the regression evidence is then ignored (requirement probes still apply). -/
  maxRegressionTests : Nat

inductive Reason where
  | req (id : String)
  | regression (tests : List String)
  deriving DecidableEq, Repr

inductive Decision where
  | accept (why : String) (advisory : List String)
  | refuse (reasons : List Reason) (advisory : List String)
  deriving Repr

/-! ### Predicates -/

/-- `r` is a violation that by itself justifies refusing the submission under policy `p`. -/
def blocking (p : Policy) (r : ReqResult) : Bool :=
  r.outcome == .violated && p.blocksKind r.kind && r.category != .process

/-- `r` is violated but not blocking: reported to the agent as a hint only. -/
def advisoryReq (p : Policy) (r : ReqResult) : Bool :=
  r.outcome == .violated && !blocking p r

/-- The regression evidence that counts under `p`. -/
def regressionEvidence (p : Policy) (rep : Report) : List String :=
  if p.useRegression = true ∧ rep.regressionRan = true ∧ rep.newlyFailing.length ≤ p.maxRegressionTests
  then rep.newlyFailing else []

def reasons (p : Policy) (rep : Report) : List Reason :=
  (rep.reqs.filter (blocking p)).map (fun r => Reason.req r.id) ++
    (if regressionEvidence p rep = [] then [] else [Reason.regression (regressionEvidence p rep)])

def advisory (p : Policy) (rep : Report) : List String :=
  (rep.reqs.filter (advisoryReq p)).map (·.id)

/-- The guard's decision. -/
def decide (p : Policy) (rep : Report) : Decision :=
  if rep.rejections ≥ rep.maxRejections then .accept "rejection cap reached" (advisory p rep)
  else if reasons p rep = [] then .accept "checks passed" (advisory p rep)
  else .refuse (reasons p rep) (advisory p rep)

/-! ### Policies -/

def explicitOnly : Policy :=
  { name := "explicit_only", blocksKind := fun k => k == .explicit, useRegression := false, maxRegressionTests := 0 }

def default : Policy :=
  { name := "default", blocksKind := fun k => k == .explicit || k == .implied, useRegression := true,
    maxRegressionTests := 20 }

def strict : Policy :=
  { name := "strict", blocksKind := fun _ => true, useRegression := true, maxRegressionTests := 1000000 }

def policyOf? : String → Option Policy
  | "explicit_only" => some explicitOnly
  | "default" => some default
  | "strict" => some strict
  | _ => none

/-! ### Properties (proved) -/

theorem mem_reasons_req {p : Policy} {rep : Report} {i : String} :
    Reason.req i ∈ reasons p rep → ∃ r ∈ rep.reqs, r.id = i ∧ blocking p r = true := by
  intro h
  unfold reasons at h
  rcases List.mem_append.mp h with h | h
  · rcases List.mem_map.mp h with ⟨r, hr, he⟩
    rcases List.mem_filter.mp hr with ⟨hr, hb⟩
    exact ⟨r, hr, by injection he, hb⟩
  · split at h <;> simp at h

theorem regressionEvidence_spec {p : Policy} {rep : Report} :
    regressionEvidence p rep ≠ [] →
      regressionEvidence p rep = rep.newlyFailing ∧ p.useRegression = true ∧ rep.regressionRan = true ∧
        rep.newlyFailing.length ≤ p.maxRegressionTests := by
  unfold regressionEvidence
  split
  · rename_i hc
    intro _
    exact ⟨rfl, hc.1, hc.2.1, hc.2.2⟩
  · intro h
    exact absurd rfl h

theorem mem_reasons_regression {p : Policy} {rep : Report} {ts : List String} :
    Reason.regression ts ∈ reasons p rep →
      ts ≠ [] ∧ ts = rep.newlyFailing ∧ p.useRegression = true ∧ rep.regressionRan = true ∧
        rep.newlyFailing.length ≤ p.maxRegressionTests := by
  intro h
  unfold reasons at h
  rcases List.mem_append.mp h with h | h
  · simp at h
  · split at h
    · simp at h
    · rename_i hne
      simp only [List.mem_singleton, Reason.regression.injEq] at h
      subst h
      have := regressionEvidence_spec hne
      exact ⟨hne, this.1, this.2.1, this.2.2.1, this.2.2.2⟩

/-- Soundness: every refusal cites at least one reason, and every cited reason is real evidence:
    a requirement whose probe reported a violation and whose kind the policy lets block, or the regression
    evidence (tests that passed on the base repo and fail now, within the policy's limits). -/
theorem refuse_sound (p : Policy) (rep : Report) (rs : List Reason) (adv : List String) :
    decide p rep = .refuse rs adv →
      rs ≠ [] ∧ rep.rejections < rep.maxRejections ∧
      (∀ i, Reason.req i ∈ rs → ∃ r ∈ rep.reqs, r.id = i ∧ r.outcome = .violated ∧
          p.blocksKind r.kind = true ∧ r.category ≠ .process) ∧
      (∀ ts, Reason.regression ts ∈ rs → ts ≠ [] ∧ ts = rep.newlyFailing ∧ p.useRegression = true) := by
  intro h
  unfold decide at h
  split at h
  · cases h
  · rename_i hcap
    split at h
    · cases h
    · rename_i hne
      injection h with h1 _
      subst h1
      refine ⟨hne, by omega, ?_, ?_⟩
      · intro i hi
        rcases mem_reasons_req hi with ⟨r, hr, hid, hb⟩
        unfold blocking at hb
        simp only [Bool.and_eq_true, beq_iff_eq, bne_iff_ne, ne_eq] at hb
        exact ⟨r, hr, hid, hb.1.1, hb.1.2, hb.2⟩
      · intro ts hts
        have := mem_reasons_regression hts
        exact ⟨this.1, this.2.1, this.2.2.1⟩

/-- Completeness: a refusal names *every* blocking requirement, not just the first one found. -/
theorem refuse_complete (p : Policy) (rep : Report) (rs : List Reason) (adv : List String) :
    decide p rep = .refuse rs adv → ∀ r ∈ rep.reqs, blocking p r = true → Reason.req r.id ∈ rs := by
  intro h r hr hb
  unfold decide at h
  split at h
  · cases h
  · split at h
    · cases h
    · injection h with h1 _
      subst h1
      unfold reasons
      exact List.mem_append_left _ (List.mem_map.mpr ⟨r, List.mem_filter.mpr ⟨hr, hb⟩, rfl⟩)

/-- "Could not evaluate" is never evidence: if no probe reports a violation and there is no regression evidence,
    the submission is accepted, whatever the number of probes that failed to run. -/
theorem no_violation_accepts (p : Policy) (rep : Report)
    (hreq : ∀ r ∈ rep.reqs, r.outcome ≠ .violated) (hreg : regressionEvidence p rep = []) :
    ∃ why adv, decide p rep = .accept why adv := by
  have hr : reasons p rep = [] := by
    unfold reasons
    rw [hreg]
    simp only [if_pos, List.append_nil, List.map_eq_nil_iff, List.filter_eq_nil_iff]
    intro r hr
    unfold blocking
    simp [hreq r hr]
  unfold decide
  split
  · exact ⟨_, _, rfl⟩
  · first
      | exact ⟨_, _, rfl⟩
      | (rw [if_pos hr]; exact ⟨_, _, rfl⟩)

/-- The rejection cap is respected: once it is reached, every submission is accepted. -/
theorem cap_respected (p : Policy) (rep : Report) (h : rep.rejections ≥ rep.maxRejections) :
    ∃ adv, decide p rep = .accept "rejection cap reached" adv := by
  unfold decide
  simp [h]

/-- Under the default policy an ambiguous requirement never blocks: the agent is never forced onto one reading
    of an ambiguous sentence (it is shown as advisory instead). -/
theorem default_ambiguous_never_blocks (r : ReqResult) (h : r.kind = .ambiguous) : blocking default r = false := by
  unfold blocking default
  simp [h]

/-- Process instructions ("inspect X first", "commit on a branch") never block, under any policy. -/
theorem process_never_blocks (p : Policy) (r : ReqResult) (h : r.category = .process) : blocking p r = false := by
  unfold blocking
  simp [h]

/-- explicit_only is never stricter than default, and default never stricter than strict: whenever a weaker
    policy refuses because of a requirement, the stronger one blocks on that requirement too. -/
theorem explicitOnly_le_default (r : ReqResult) : blocking explicitOnly r = true → blocking default r = true := by
  unfold blocking explicitOnly default
  cases r.kind <;> simp

theorem default_le_strict (r : ReqResult) : blocking default r = true → blocking strict r = true := by
  unfold blocking default strict
  cases r.kind <;> simp

/-! ### I/O -/

def parseKind : String → Option Kind
  | "explicit" => some .explicit | "implied" => some .implied | "ambiguous" => some .ambiguous | _ => none

def parseCategory : String → Option Category
  | "new_behavior" => some .newBehavior | "preserve_behavior" => some .preserveBehavior
  | "interface" => some .interface | "error_handling" => some .errorHandling
  | "output_format" => some .outputFormat | "process" => some .process | _ => none

def parseOutcome : String → Option Outcome
  | "holds" => some .holds | "violated" => some .violated | "noinfo" => some .noInfo | _ => none

structure Input where
  policy : String := "default"
  rep : Report := { reqs := [], regressionRan := false, newlyFailing := [], rejections := 0, maxRejections := 1 }

def parseLine (inp : Input) (line : String) : Except String Input :=
  let ws := (line.splitOn " ").filter (· ≠ "")
  match ws with
  | [] => .ok inp
  | ["policy", n] => .ok { inp with policy := n }
  | ["rejections", n] => match n.toNat? with
    | some k => .ok { inp with rep := { inp.rep with rejections := k } }
    | none => .error s!"bad rejections: {line}"
  | ["max_rejections", n] => match n.toNat? with
    | some k => .ok { inp with rep := { inp.rep with maxRejections := k } }
    | none => .error s!"bad max_rejections: {line}"
  | ["regression", "ran"] => .ok { inp with rep := { inp.rep with regressionRan := true } }
  | ["regression", "noinfo"] => .ok { inp with rep := { inp.rep with regressionRan := false } }
  | ["req", i, k, c, b, o] =>
    match parseKind k, parseCategory c, parseOutcome o with
    | some k, some c, some o =>
      if b == "pass" || b == "fail" then
        .ok { inp with rep := { inp.rep with reqs := inp.rep.reqs ++ [⟨i, k, c, b == "pass", o⟩] } }
      else .error s!"bad base: {line}"
    | _, _, _ => .error s!"bad req: {line}"
  | "newfail" :: rest => .ok { inp with rep := { inp.rep with newlyFailing := inp.rep.newlyFailing ++ [" ".intercalate rest] } }
  | _ => .error s!"unknown line: {line}"

def render : Decision → String
  | .accept why adv => s!"DECISION accept {why}\n" ++ String.join (adv.map (s!"ADVISORY {·}\n"))
  | .refuse rs adv =>
    "DECISION refuse\n" ++
      String.join (rs.map fun
        | .req i => s!"REASON {i}\n"
        | .regression ts => String.join (ts.map (s!"REGRESSION {·}\n"))) ++
      String.join (adv.map (s!"ADVISORY {·}\n"))

end GuardPolicy

partial def readAll (s : IO.FS.Stream) (acc : String) : IO String := do
  let line ← s.getLine
  if line.isEmpty then return acc else readAll s (acc ++ line)

open GuardPolicy in
def main : IO UInt32 := do
  let stdin ← IO.getStdin
  let text ← readAll stdin ""
  let lines := (text.splitOn "\n").map String.trim
  match lines.foldlM parseLine {} with
  | .error e => IO.eprintln e; return 3
  | .ok inp =>
    match policyOf? inp.policy with
    | none => IO.eprintln s!"unknown policy {inp.policy}"; return 3
    | some p =>
      IO.print (render (GuardPolicy.decide p inp.rep))
      return 0

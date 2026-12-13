namespace IntSolverBench

theorem center_exchange_conserves_sum (m0 m1 d : Int) :
    (m0 - 2 * d) + 2 * (m1 + d) = m0 + 2 * m1 := by
  omega

theorem interior_exchange_conserves_sum (ma mb d : Int) :
    2 * (ma - d) + 2 * (mb + d) = 2 * ma + 2 * mb := by
  omega

structure State16x4 where
  mass   : Nat
  flux   : Nat
  energy : Nat
  tag    : Nat
  h_m    : mass < 65536
  h_f    : flux < 65536
  h_e    : energy < 65536
  h_t    : tag < 65536

def pack64 (s : State16x4) : Nat :=
  s.mass + s.flux * 65536 + s.energy * 4294967296 + s.tag * 281474976710656

theorem pack64_roundtrip (s : State16x4) :
    pack64 s % 65536 = s.mass ∧
    (pack64 s / 65536) % 65536 = s.flux ∧
    (pack64 s / 4294967296) % 65536 = s.energy ∧
    (pack64 s / 281474976710656) % 65536 = s.tag := by
  unfold pack64
  have := s.h_m; have := s.h_f; have := s.h_e; have := s.h_t
  omega

end IntSolverBench

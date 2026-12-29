from canonical_compute import compute_tier3_crossing
if __name__ == "__main__":
    for g in [0.002,0.001,0.0005]: print(f"Tier III [g={g}] -> tau_c = {compute_tier3_crossing(g):.16f}")

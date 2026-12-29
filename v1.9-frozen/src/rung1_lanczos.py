from canonical_compute import compute_rung1_ground_state
if __name__ == "__main__":
    for name in ["T8","Q3","W8"]:
        val,res=compute_rung1_ground_state(name)
        print(f"Rung 1 [{name}]: E_0 = {val:.10f} (res norm = {res:.2e})")

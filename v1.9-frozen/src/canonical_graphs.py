"""Canonical graph topology, cycle bases, incidence matrices, and XOR masks."""
import json
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
with open(ROOT / "data" / "graphs.json", encoding="utf-8") as f: _graphs = json.load(f)
with open(ROOT / "data" / "cycle_bases.json", encoding="utf-8") as f: _bases = json.load(f)
EDGES: Dict[str, List[Tuple[int,int]]] = {n:[tuple(e) for e in d["edges"]] for n,d in _graphs.items()}
NUM_VERTICES: Dict[str,int] = {n:int(d["vertices"]) for n,d in _graphs.items()}
CYCLE_BASES = _bases

def get_incidence_matrix(name: str) -> np.ndarray:
    D=np.zeros((NUM_VERTICES[name],len(EDGES[name])),dtype=np.uint8)
    for i,(u,v) in enumerate(EDGES[name]): D[u,i]^=1; D[v,i]^=1
    return D

def get_cycle_matrix(name: str) -> np.ndarray:
    B=np.zeros((len(CYCLE_BASES[name]),len(EDGES[name])),dtype=np.uint8)
    for r,cycle in enumerate(CYCLE_BASES[name]):
        for i in cycle: B[r,i]^=1
    return B

def get_logical_masks(name: str) -> np.ndarray:
    B=get_cycle_matrix(name)
    return np.dot((1 << np.arange(B.shape[0],dtype=np.uint64)), B)

def get_mask_spectrum(name: str):
    return np.unique(get_logical_masks(name), return_counts=True)

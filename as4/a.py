import numpy as np
import math

def get_energy_and_coords(filename):
    """
    Parses a Gaussian .out file to extract the final SCF energy 
    and the last available coordinates for C, N, and Cl.
    """
    energy = None
    coords = {}
    atom_map = {6: 'C', 7: 'N', 17: 'Cl'} # Atomic numbers
    
    with open(filename, 'r') as f:
        lines = f.readlines()
        
    # 1. Extract Energy (Last "SCF Done")
    for line in lines:
        if "SCF Done:" in line:
            parts = line.split()
            # Format: SCF Done:  E(RHF) =  -555.xxxxxxxxx A.U.
            energy = float(parts[4])
            
    # 2. Extract Coordinates (Last "Input orientation" or "Standard orientation")
    # finding the last occurrence
    coord_start_indices = [i for i, line in enumerate(lines) 
                           if "Standard orientation" in line or "Input orientation" in line]
    
    if not coord_start_indices:
        return energy, None

    last_coord_start = coord_start_indices[-1]
    
    # Parse the coordinate block
    # Skip header lines (usually 4 lines to get to data)
    for i in range(last_coord_start + 5, len(lines)):
        line = lines[i]
        if "----------------" in line:
            break # End of block
        
        parts = line.split()
        if len(parts) < 6: continue
        
        try:
            atomic_num = int(parts[1])
            if atomic_num in atom_map:
                atom_sym = atom_map[atomic_num]
                # Gaussian standard orientation: Center# Atomic# AtomicType X Y Z
                x = float(parts[3])
                y = float(parts[4])
                z = float(parts[5])
                coords[atom_sym] = np.array([x, y, z])
        except ValueError:
            continue

    return energy, coords

def dist(p1, p2):
    return np.linalg.norm(p1 - p2)

# File names mapping
files = {
    "Reactant Gas": "react_nh3_ch3cl_gas.out",
    "Reactant Aq":  "react_nh3_ch3cl_aq.out",
    "TS Gas":       "ts_nh3_ch3_cl_gas.out",
    "TS Aq":        "ts_nh3_ch3_cl_aq.out",
    "Product Gas":  "prod_nh3ch3_cl_gas.out",
    "Product Aq":   "prod_nh3ch3_cl_aq.out"
}

results = {}

print(f"{'Species':<20} {'Phase':<10} {'Energy (Ha)':<15} {'C-N (A)':<10} {'C-Cl (A)':<10}")
print("-" * 70)

for name, fname in files.items():
    try:
        e, c = get_energy_and_coords(fname)
        if e is not None and c is not None and 'C' in c and 'N' in c and 'Cl' in c:
            d_cn = dist(c['C'], c['N'])
            d_ccl = dist(c['C'], c['Cl'])
            results[name] = {'E': e, 'CN': d_cn, 'CCl': d_ccl}
            print(f"{name:<20} {e:.6f}        {d_cn:.3f}      {d_ccl:.3f}")
        else:
            print(f"Could not parse {fname} completely.")
    except FileNotFoundError:
        print(f"File {fname} not found. Please make sure files are in the same directory.")

print("\n" + "="*30 + "\n Calculated Results \n" + "="*30)

# Constants
H_to_kcal = 627.509

# Reaction Energies & Barriers
for phase in ["Gas", "Aq"]:
    e_react = results[f"Reactant {phase}"]['E']
    e_ts = results[f"TS {phase}"]['E']
    e_prod = results[f"Product {phase}"]['E']
    
    rxn_energy = (e_prod - e_react) * H_to_kcal
    barrier = (e_ts - e_react) * H_to_kcal
    
    print(f"Phase: {phase}")
    print(f"  Reaction Energy: {rxn_energy:.1f} kcal/mol")
    print(f"  Barrier:         {barrier:.1f} kcal/mol")

# Solvation Energies
print("\nSolvation Energies (kcal/mol):")
for species in ["Reactant", "TS", "Product"]:
    e_gas = results[f"{species} Gas"]['E']
    e_aq = results[f"{species} Aq"]['E']
    solv_e = (e_aq - e_gas) * H_to_kcal
    print(f"  {species:<10}: {solv_e:.1f}")
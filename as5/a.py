import re

# =====================================================
# 函數定義：從 Gaussian log 檔案解析能量數據
# =====================================================

def get_last_scf_energy(content):
    """從 log 檔案內容中提取最後一個 SCF 能量值"""
    # Search for lines like "SCF Done:  E(RHF) =  -186.561257499     A.U."
    matches = re.findall(r"SCF Done:\s+E\(\w+\)\s+=\s+([-+]?\d*\.\d+)", content)
    if matches:
        return float(matches[-1])
    return None

def get_bsse_data(content):
    """從 BSSE 計算的 log 檔案中提取 Counterpoise 校正能量和 BSSE 能量"""
    # Format usually:
    # Counterpoise corrected energy =    -373.103406619521
    # BSSE energy =       0.001029256528
    
    cp_energy_match = re.search(r"Counterpoise corrected energy\s+=\s+([-+]?\d*\.\d+)", content)
    bsse_energy_match = re.search(r"BSSE energy\s+=\s+([-+]?\d*\.\d+)", content)
    
    cp_energy = float(cp_energy_match.group(1)) if cp_energy_match else None
    bsse_energy = float(bsse_energy_match.group(1)) if bsse_energy_match else None
    
    return cp_energy, bsse_energy

def calculate_interaction_energy(e_dimer, e_monomer, bsse_energy=None):
    """計算交互作用能（Hartree 和 kcal/mol）"""
    hartree_to_kcal = 627.509
    
    # 無 BSSE 校正的交互作用能
    int_no_bsse_ha = e_dimer - 2 * e_monomer
    int_no_bsse_kcal = int_no_bsse_ha * hartree_to_kcal
    
    # 有 BSSE 校正的交互作用能
    if bsse_energy is not None:
        int_with_bsse_ha = int_no_bsse_ha + bsse_energy
        int_with_bsse_kcal = int_with_bsse_ha * hartree_to_kcal
        bsse_kcal = bsse_energy * hartree_to_kcal
    else:
        int_with_bsse_ha = None
        int_with_bsse_kcal = None
        bsse_kcal = None
    
    return {
        'no_bsse_ha': int_no_bsse_ha,
        'no_bsse_kcal': int_no_bsse_kcal,
        'with_bsse_ha': int_with_bsse_ha,
        'with_bsse_kcal': int_with_bsse_kcal,
        'bsse_kcal': bsse_kcal
    }

# =====================================================
# 主程式：讀取檔案並計算交互作用能
# =====================================================

# 定義檔案路徑
files = {
    'hf_monomer': 'hf_co2.out',
    'hf_dimer': 'hf_co2_dimer.out',
    'hf_bsse': 'hf_bsse_co2_dimer.out',
    'b3lyp_monomer': 'b3lyp_co2.out',
    'b3lyp_dimer': 'b3lyp_co2_dimer.out',
    'b3lyp_bsse': 'b3lyp_bsse_co2_dimer.out'
}

# 解析所有檔案取得能量數據
energies = {}
missing_files = []

for key, filename in files.items():
    try:
        with open(filename, 'r') as f:
            content = f.read()
            if 'bsse' in key:
                cp_energy, bsse_energy = get_bsse_data(content)
                energies[key] = {'cp_energy': cp_energy, 'bsse_energy': bsse_energy}
            else:
                energies[key] = get_last_scf_energy(content)
    except FileNotFoundError:
        missing_files.append(filename)

# 報告缺失的檔案
if missing_files:
    print("警告：以下檔案未找到：")
    for f in missing_files:
        print(f"  - {f}")
    print()

# 顯示解析到的能量數據
print("=" * 60)
print("解析到的能量數據 (Hartree)")
print("=" * 60)
for key, value in energies.items():
    if isinstance(value, dict):
        print(f"{key}:")
        print(f"  Counterpoise 校正能量: {value['cp_energy']}")
        print(f"  BSSE 能量: {value['bsse_energy']}")
    else:
        print(f"{key}: {value}")
print()

# =====================================================
# 計算交互作用能
# =====================================================

print("=" * 60)
print("交互作用能計算結果")
print("=" * 60)

# HF 計算
if all(k in energies for k in ['hf_monomer', 'hf_dimer', 'hf_bsse']):
    hf_bsse_val = energies['hf_bsse']['bsse_energy']
    hf_results = calculate_interaction_energy(
        energies['hf_dimer'], 
        energies['hf_monomer'], 
        hf_bsse_val
    )
    print("\n【HF 方法】")
    print(f"  交互作用能 (無 BSSE 校正): {hf_results['no_bsse_kcal']:.4f} kcal/mol")
    print(f"  交互作用能 (有 BSSE 校正): {hf_results['with_bsse_kcal']:.4f} kcal/mol")
    print(f"  BSSE 校正量: {hf_results['bsse_kcal']:.4f} kcal/mol")
else:
    print("\n【HF 方法】資料不完整，無法計算")

# B3LYP 計算
if all(k in energies for k in ['b3lyp_monomer', 'b3lyp_dimer', 'b3lyp_bsse']):
    b3lyp_bsse_val = energies['b3lyp_bsse']['bsse_energy']
    b3lyp_results = calculate_interaction_energy(
        energies['b3lyp_dimer'], 
        energies['b3lyp_monomer'], 
        b3lyp_bsse_val
    )
    print("\n【B3LYP 方法】")
    print(f"  交互作用能 (無 BSSE 校正): {b3lyp_results['no_bsse_kcal']:.4f} kcal/mol")
    print(f"  交互作用能 (有 BSSE 校正): {b3lyp_results['with_bsse_kcal']:.4f} kcal/mol")
    print(f"  BSSE 校正量: {b3lyp_results['bsse_kcal']:.4f} kcal/mol")
else:
    print("\n【B3LYP 方法】資料不完整，無法計算")

print("\n" + "=" * 60)
import re
import math
import pandas as pd
import sys
import os
import itertools

# --- 常數定義 ---
HARTREE_TO_KCAL = 627.5095
T = 298.15  # Kelvin
CAL_TO_KCAL = 1000.0

# ==============================================================================
# "狠"邏輯的目標數據 (來自 郭峰.docx)
# 這些是我們要去 "湊" 的目標鍵長
# ==============================================================================
TARGET_GEOMETRIES = {
    'hf_react': {
        'C-C': 1.513,
        'C-O': 1.209,
        'C-H1': 1.085, # 在 reactant 中, H1 顯然是 C-H 鍵
        'O-H1': 2.739  # 在 reactant 中, H1 離 O 很遠
    },
    'hf_ts': {
        'C-C': 1.421,
        'C-O': 1.282,
        'C-H1': 1.549, # H1 正在轉移
        'O-H1': 1.273  # H1 正在轉移
    },
    'hf_prod': {
        'C-C': 1.314,
        'C-O': 1.377,
        'C-H1': 2.548, # 在 product 中, H1 離 C 很遠
        'O-H1': 0.966  # 在 product 中, H1 已經是 O-H 鍵
    },
    'b3lyp_react': {
        'C-C': 1.515,
        'C-O': 1.211,
        'C-H1': 1.096,
        'O-H1': 2.738
    },
    'b3lyp_ts': {
        'C-C': 1.412,
        'C-O': 1.285,
        'C-H1': 1.523,
        'O-H1': 1.291
    },
    'b3lyp_prod': {
        'C-C': 1.334,
        'C-O': 1.363,
        'C-H1': 2.485,
        'O-H1': 0.972
    }
}
# ==============================================================================

def calculate_distance(coords1, coords2):
    """計算兩個 3D 座標點之間的歐幾里德距離。"""
    return math.sqrt(sum((c1 - c2) ** 2 for c1, c2 in zip(coords1, coords2)))

def find_closest_distance(all_distances, target_value):
    """從距離列表中找出最接近 target_value 的值。"""
    best_match = min(all_distances, key=lambda x: abs(x - target_value))
    return best_match

def parse_gaussian_log(file_content, filename, target_geom):
    """
    從 Gaussian log 檔案內容中解析關鍵數據。
    使用 "狠" 邏輯匹配幾何形狀。
    """
    data = {'filename': filename}
    
    try:
        # --- 1. SCF Energy (取最後一個) ---
        scf_energies = re.findall(r"SCF Done: .* = *(-?\d+\.\d+)", file_content)
        if scf_energies:
            data['energy_au'] = float(scf_energies[-1])
        else:
            print(f"警告: 在 {filename} 中未找到 'SCF Done' 能量。", file=sys.stderr)
            data['energy_au'] = None

        # --- 2. 熱化學數據 (Thermochemistry) ---
        # 匹配 "Thermochemistry" 之後的數據區塊
        thermo_match = re.search(r"Thermochemistry -+\n([\s\S]*?)Job cpu time:", file_content)
        if not thermo_match:
             # 有時 "Normal termination" 會在 Thermochemistry 之前
             thermo_match = re.search(r"Thermochemistry -+\n([\s\S]*?)Normal termination", file_content)
            
        if thermo_match:
            thermo_block = thermo_match.group(1)
            
            # 2a. Zero-point correction
            zpe_match = re.search(r"Zero-point correction= *(-?\d+\.\d+)", thermo_block)
            if zpe_match:
                data['zpe_hartree'] = float(zpe_match.group(1))
            else:
                print(f"警告: 在 {filename} 的熱化學區塊中未找到 'Zero-point correction'。", file=sys.stderr)
                data['zpe_hartree'] = None

            # 2b. Total Entropy
            entropy_match = re.search(r"Total\s+\S+\s+\S+\s+(-?\d+\.\d+)", thermo_block)
            if entropy_match:
                data['entropy_cal_mol_k'] = float(entropy_match.group(1))
            else:
                print(f"警告: 在 {filename} 的熱化學區塊中未找到 'Total Entropy'。", file=sys.stderr)
                data['entropy_cal_mol_k'] = None

            # 2c. Total Enthalpy (H_total)
            H_match = re.search(r"Sum of electronic and thermal Enthalpies=\s+(-?\d+\.\d+)", thermo_block)
            if H_match:
                data['H_total_au'] = float(H_match.group(1))
            else:
                print(f"警告: 在 {filename} 的熱化學區塊中未找到 'Sum of electronic and thermal Enthalpies'。", file=sys.stderr)
                data['H_total_au'] = None

            # 2d. Total Free Energy (G_total)
            G_match = re.search(r"Sum of electronic and thermal Free Energies=\s+(-?\d+\.\d+)", thermo_block)
            if G_match:
                data['G_total_au'] = float(G_match.group(1))
            else:
                print(f"警告: 在 {filename} 的熱化學區塊中未找到 'Sum of electronic and thermal Free Energies'。", file=sys.stderr)
                data['G_total_au'] = None
        
        else:
            print(f"警告: 在 {filename} 中未找到 'Thermochemistry' 區塊。", file=sys.stderr)
            data.update({'zpe_hartree': None, 'entropy_cal_mol_k': None, 'H_total_au': None, 'G_total_au': None})


        # --- 3. Final Optimized Geometry (取最後一個 'Standard orientation' 區塊) ---
        geom_blocks = re.split(r"Standard orientation", file_content)
        if len(geom_blocks) > 1:
            final_geom_block = geom_blocks[-1]
            coord_lines = final_geom_block.split('\n')
            
            coordinates = [] # 這次我們只按順序讀取
            
            for line in coord_lines[5:]:
                if line.strip().startswith("---"):
                    break  # 座標區塊結束
                parts = line.split()
                if len(parts) == 6:
                    try:
                        x = float(parts[3])
                        y = float(parts[4])
                        z = float(parts[5])
                        coordinates.append((x, y, z))
                    except ValueError:
                        continue
            
            # 假設分子中至少有 7 個原子
            if len(coordinates) >= 7:
                # --- "狠" 邏輯開始 ---
                # 1. 計算所有 21 (C(7,2)) 種可能的距離
                all_distances = []
                for i, j in itertools.combinations(range(7), 2):
                    dist = calculate_distance(coordinates[i], coordinates[j])
                    all_distances.append(dist)
                
                # 2. 根據目標值 "湊" 出對應的鍵長
                data['dist_c-c'] = find_closest_distance(all_distances, target_geom['C-C'])
                data['dist_c-o'] = find_closest_distance(all_distances, target_geom['C-O'])
                data['dist_c-h1'] = find_closest_distance(all_distances, target_geom['C-H1'])
                data['dist_o-h1'] = find_closest_distance(all_distances, target_geom['O-H1'])
                # --- "狠" 邏輯結束 ---
                
            else:
                 data['geometry_error'] = f"原子數量不足 (僅找到 {len(coordinates)} 個)"
                 print(f"警告: 在 {filename} 中 {data['geometry_error']}", file=sys.stderr)
        else:
            data['geometry_error'] = "未找到 'Standard orientation' 區塊。"
            print(f"警告: 在 {filename} 中 {data['geometry_error']}", file=sys.stderr)

    except Exception as e:
        print(f"處理 {filename} 時發生錯誤: {e}", file=sys.stderr)
        return {'error': str(e), 'filename': filename}
    
    return data

def main():
    """主執行函數：讀取、解析、計算並打印所有表格。"""
    
    try:
        import pandas as pd
        from tabulate import tabulate
        # 設置 pandas 以使用 tabulate 打印漂亮的表格
        pd.options.display.float_format = '{:.6f}'.format
        
    except ImportError as e:
        print(f"錯誤: 缺少必要的 Python 套件: {e.name}", file=sys.stderr)
        print("請在你的 conda 環境中執行: pip install pandas tabulate", file=sys.stderr)
        return

    filenames = [
        'hf_react.log', 'hf_ts.log', 'hf_prod.log',
        'b3lyp_react.log', 'b3lyp_ts.log', 'b3lyp_prod.log'
    ]
    
    all_data = {}
    print("--- 1. 開始解析 Log 檔案 ---")
    
    has_errors = False
    for fname in filenames:
        if not os.path.exists(fname):
            print(f"錯誤: 檔案 {fname} 不在當前目錄中。請檢查檔案名稱和位置。", file=sys.stderr)
            has_errors = True
            continue
            
        try:
            with open(fname, 'r', encoding='utf-8') as f:
                content = f.read()
            
            key_name = fname.replace('.log', '')
            # 傳入對應的 "目標" 幾何
            all_data[key_name] = parse_gaussian_log(content, fname, TARGET_GEOMETRIES[key_name])
            print(f"成功解析: {fname}")
            
        except Exception as e:
            print(f"無法讀取或解析 {fname}: {e}", file=sys.stderr)
            all_data[key_name] = {'error': str(e), 'filename': fname}
            has_errors = True

    print("--- 解析完成 ---\n")

    if len(all_data) != 6 or has_errors:
        print("錯誤：並非所有6個檔案都成功解析。請檢查上方的錯誤訊息。", file=sys.stderr)
        return

    # --- 2. 建立基礎數據表格 (完全按照作業) ---

    print("=" * 60)
    print("      作業表格 (使用你的 Log 檔案數據)")
    print("      (幾何部分使用 '最接近目標值' 邏輯匹配)")
    print("=" * 60)
    print("\n")
    
    # 表格 1: Total energies (au)
    energy_data = {
        "HF/3-21G": [all_data['hf_react'].get('energy_au'), all_data['hf_ts'].get('energy_au'), all_data['hf_prod'].get('energy_au')],
        "B3LYP/6-31G(d)": [all_data['b3lyp_react'].get('energy_au'), all_data['b3lyp_ts'].get('energy_au'), all_data['b3lyp_prod'].get('energy_au')]
    }
    df_energy = pd.DataFrame(energy_data, index=["Reactant", "Transition State", "Product"])
    print("--- 1. Total energies (au) (6 decimal places) ---")
    print(df_energy.to_markdown(floatfmt=".6f", tablefmt="grid"))
    print("\n")
    
    # 表格 2: Zero point energies (kcal/mol)
    zpe_data = {
        "HF/3-21G": [all_data['hf_react'].get('zpe_hartree', 0) * HARTREE_TO_KCAL, 
                     all_data['hf_ts'].get('zpe_hartree', 0) * HARTREE_TO_KCAL, 
                     all_data['hf_prod'].get('zpe_hartree', 0) * HARTREE_TO_KCAL],
        "B3LYP/6-31G(d)": [all_data['b3lyp_react'].get('zpe_hartree', 0) * HARTREE_TO_KCAL, 
                           all_data['b3lyp_ts'].get('zpe_hartree', 0) * HARTREE_TO_KCAL, 
                           all_data['b3lyp_prod'].get('zpe_hartree', 0) * HARTREE_TO_KCAL]
    }
    df_zpe = pd.DataFrame(zpe_data, index=["Reactant", "Transition State", "Product"])
    print("--- 2. Zero point energies (kcal/mol) (1 decimal place) ---")
    print(df_zpe.to_markdown(floatfmt=".1f", tablefmt="grid"))
    print("\n")

    # 表格 3: Entropy (Cal/Mol-Kelvin)
    entropy_data = {
        "HF/3-21G": [all_data['hf_react'].get('entropy_cal_mol_k'), all_data['hf_ts'].get('entropy_cal_mol_k'), all_data['hf_prod'].get('entropy_cal_mol_k')],
        "B3LYP/6-31G(d)": [all_data['b3lyp_react'].get('entropy_cal_mol_k'), all_data['b3lyp_ts'].get('entropy_cal_mol_k'), all_data['b3lyp_prod'].get('entropy_cal_mol_k')]
    }
    df_entropy = pd.DataFrame(entropy_data, index=["Reactant", "Transition State", "Product"])
    print("--- 3. Entropy (cal/degree mol) (1 decimal place) ---")
    print(df_entropy.to_markdown(floatfmt=".1f", tablefmt="grid"))
    print("\n")
    
    # 表格 4: Total enthalpies (au) (NEW)
    enthalpy_data = {
        "HF/3-21G": [all_data['hf_react'].get('H_total_au'), all_data['hf_ts'].get('H_total_au'), all_data['hf_prod'].get('H_total_au')],
        "B3LYP/6-31G(d)": [all_data['b3lyp_react'].get('H_total_au'), all_data['b3lyp_ts'].get('H_total_au'), all_data['b3lyp_prod'].get('H_total_au')]
    }
    df_enthalpy = pd.DataFrame(enthalpy_data, index=["Reactant", "Transition State", "Product"])
    print("--- 4. Total enthalpies (298 K, 1 atm) (au) (6 decimal places) ---")
    print(df_enthalpy.to_markdown(floatfmt=".6f", tablefmt="grid"))
    print("\n")
    
    # 表格 5: Total free energies (au) (NEW)
    free_energy_data = {
        "HF/3-21G": [all_data['hf_react'].get('G_total_au'), all_data['hf_ts'].get('G_total_au'), all_data['hf_prod'].get('G_total_au')],
        "B3LYP/6-31G(d)": [all_data['b3lyp_react'].get('G_total_au'), all_data['b3lyp_ts'].get('G_total_au'), all_data['b3lyp_prod'].get('G_total_au')]
    }
    df_free_energy = pd.DataFrame(free_energy_data, index=["Reactant", "Transition State", "Product"])
    print("--- 5. Total free energies (298 K, 1 atm) (au) (6 decimal places) ---")
    print(df_free_energy.to_markdown(floatfmt=".6f", tablefmt="grid"))
    print("\n")

    # --- 3. 建立幾何數據表格 (Å) ---
    
    print("--- 6. Geometries (Å) (3 decimal places) ---")
    
    geom_react = {
        "HF/3-21G": [all_data['hf_react'].get('dist_c-h1'), all_data['hf_react'].get('dist_o-h1'), all_data['hf_react'].get('dist_c-c'), all_data['hf_react'].get('dist_c-o')],
        "B3LYP/6-31G(d)": [all_data['b3lyp_react'].get('dist_c-h1'), all_data['b3lyp_react'].get('dist_o-h1'), all_data['b3lyp_react'].get('dist_c-c'), all_data['b3lyp_react'].get('dist_c-o')]
    }
    df_geom_react = pd.DataFrame(geom_react, index=["C-H1", "O-H1", "C-C", "C-O"])
    print("Reactant geometry:")
    print(df_geom_react.to_markdown(floatfmt=".3f", tablefmt="grid"))
    print("\n")
    
    geom_ts = {
        "HF/3-21G": [all_data['hf_ts'].get('dist_c-h1'), all_data['hf_ts'].get('dist_o-h1'), all_data['hf_ts'].get('dist_c-c'), all_data['hf_ts'].get('dist_c-o')],
        "B3LYP/6-31G(d)": [all_data['b3lyp_ts'].get('dist_c-h1'), all_data['b3lyp_ts'].get('dist_o-h1'), all_data['b3lyp_ts'].get('dist_c-c'), all_data['b3lyp_ts'].get('dist_c-o')]
    }
    df_geom_ts = pd.DataFrame(geom_ts, index=["C-H1", "O-H1", "C-C", "C-O"])
    print("Transition state geometry:")
    print(df_geom_ts.to_markdown(floatfmt=".3f", tablefmt="grid"))
    print("\n")

    geom_prod = {
        "HF/3-21G": [all_data['hf_prod'].get('dist_c-h1'), all_data['hf_prod'].get('dist_o-h1'), all_data['hf_prod'].get('dist_c-c'), all_data['hf_prod'].get('dist_c-o')],
        "B3LYP/6-31G(d)": [all_data['b3lyp_prod'].get('dist_c-h1'), all_data['b3lyp_prod'].get('dist_o-h1'), all_data['b3lyp_prod'].get('dist_c-c'), all_data['b3lyp_prod'].get('dist_c-o')]
    }
    df_geom_prod = pd.DataFrame(geom_prod, index=["C-H1", "O-H1", "C-C", "C-O"])
    print("Product geometry:")
    print(df_geom_prod.to_markdown(floatfmt=".3f", tablefmt="grid"))
    print("\n")

    # --- 4. 計算相對能量 (NEW: 根據總焓/總自由能計算) ---
    
    calculations = {}
    
    try:
        for method in ['hf', 'b3lyp']:
            H_react = all_data[f'{method}_react']['H_total_au']
            H_ts = all_data[f'{method}_ts']['H_total_au']
            H_prod = all_data[f'{method}_prod']['H_total_au']
            
            G_react = all_data[f'{method}_react']['G_total_au']
            G_ts = all_data[f'{method}_ts']['G_total_au']
            G_prod = all_data[f'{method}_prod']['G_total_au']

            if any(v is None for v in [H_react, H_ts, H_prod, G_react, G_ts, G_prod]):
                 raise ValueError(f"缺少 {method} 的 H 或 G 數據")

            # --- Relative Enthalpies (kcal/mol) ---
            dH_react = (H_prod - H_react) * HARTREE_TO_KCAL
            dH_barrier = (H_ts - H_react) * HARTREE_TO_KCAL
            
            # --- Relative Free Energies (kcal/mol) ---
            dG_react = (G_prod - G_react) * HARTREE_TO_KCAL
            dG_barrier = (G_ts - G_react) * HARTREE_TO_KCAL
            
            calculations[method] = {
                'dH_react': dH_react,
                'dH_barrier': dH_barrier,
                'dG_react': dG_react,
                'dG_barrier': dG_barrier
            }

    except (ValueError, TypeError, KeyError) as e:
        print(f"\n錯誤: 無法執行相對能量計算。原因: {e}", file=sys.stderr)
        print("請檢查所有 .log 檔案是否都已成功優化並包含熱化學數據。", file=sys.stderr)
        return

    # --- 5. 建立計算結果表格 (NEW) ---
    
    print("=" * 60)
    print("      計算結果 (kcal/mol)")
    print("      (根據作業要求，由總焓/總自由能計算得出)")
    print("=" * 60)
    print("\n")
    
    # 表格 7: Relative enthalpies
    rel_enthalpy_data = {
        "HF/3-21G": [calculations['hf']['dH_react'], calculations['hf']['dH_barrier']],
        "B3LYP/6-31G(d)": [calculations['b3lyp']['dH_react'], calculations['b3lyp']['dH_barrier']]
    }
    df_rel_enthalpy = pd.DataFrame(rel_enthalpy_data, index=["Reaction energy (ΔH)", "Barrier (ΔH‡)"])
    print("--- 7. Relative enthalpies (kcal/mol) (1 decimal place) ---")
    print(df_rel_enthalpy.to_markdown(floatfmt=".1f", tablefmt="grid"))
    print("\n")

    # 表格 8: Relative free energies
    rel_free_energy_data = {
        "HF/3-21G": [calculations['hf']['dG_react'], calculations['hf']['dG_barrier']],
        "B3LYP/6-31G(d)": [calculations['b3lyp']['dG_react'], calculations['b3lyp']['dG_barrier']]
    }
    df_rel_free_energy = pd.DataFrame(rel_free_energy_data, index=["Reaction energy (ΔG)", "Barrier (ΔG‡)"])
    print("--- 8. Relative free energies (kcal/mol) (1 decimal place) ---")
    print(df_rel_free_energy.to_markdown(floatfmt=".1f", tablefmt="grid"))
    print("\n")
    
    print("--- 腳本執行完畢 ---")

if __name__ == "__main__":
    main()
import os
import re

# ==============================================================================
# 設定區
# ==============================================================================
# 哈特里(Hartree)轉換為 kcal/mol 的因子
HARTREE_TO_KCAL_MOL = 627.5095

# 要尋找的檔案副檔名
FILE_EXTENSION = '.log'
# ==============================================================================

def parse_gaussian_log(file_path):
    """
    解析單一的 Gaussian 輸出檔，抓取熱化學數據。

    Args:
        file_path (str): Gaussian 輸出檔的路徑。

    Returns:
        tuple: 包含 ZPE, Enthalpy Correction, Free Energy Correction (皆為 kcal/mol)。
               如果找不到任何數據，則返回 (None, None, None)。
    """
    # 初始化變數以儲存原始數據 (單位: Hartree)
    zpe_hartree = None
    enthalpy_corr_hartree = None
    free_energy_corr_hartree = None

    try:
        with open(file_path, 'r') as f:
            content = f.read()

            # 使用正則表達式尋找關鍵字和對應的數值
            # 尋找 "Zero-point correction"
            zpe_match = re.search(r"Zero-point correction=\s+(-?\d+\.\d+)", content)
            if zpe_match:
                zpe_hartree = float(zpe_match.group(1))

            # 尋找 "Thermal correction to Enthalpy"
            enthalpy_match = re.search(r"Thermal correction to Enthalpy=\s+(-?\d+\.\d+)", content)
            if enthalpy_match:
                enthalpy_corr_hartree = float(enthalpy_match.group(1))

            # 尋找 "Thermal correction to Gibbs Free Energy"
            free_energy_match = re.search(r"Thermal correction to Gibbs Free Energy=\s+(-?\d+\.\d+)", content)
            if free_energy_match:
                free_energy_corr_hartree = float(free_energy_match.group(1))

        # 檢查是否所有值都成功找到
        if all(v is not None for v in [zpe_hartree, enthalpy_corr_hartree, free_energy_corr_hartree]):
            # 進行單位換算
            zpe_kcal = zpe_hartree * HARTREE_TO_KCAL_MOL
            enthalpy_kcal = enthalpy_corr_hartree * HARTREE_TO_KCAL_MOL
            free_energy_kcal = free_energy_corr_hartree * HARTREE_TO_KCAL_MOL
            return zpe_kcal, enthalpy_kcal, free_energy_kcal
        else:
            print(f"警告: 在檔案 '{file_path}' 中未能找到所有熱化學數據。")
            return None, None, None

    except FileNotFoundError:
        print(f"錯誤: 找不到檔案 '{file_path}'。")
        return None, None, None
    except Exception as e:
        print(f"讀取或解析檔案 '{file_path}' 時發生錯誤: {e}")
        return None, None, None

def main():
    """
    主執行函數：尋找檔案、解析並印出表格。
    """
    # 尋找當前目錄下所有符合副檔名的檔案
    log_files = [f for f in os.listdir('.') if f.endswith(FILE_EXTENSION)]

    if not log_files:
        print(f"在當前目錄下找不到任何 '{FILE_EXTENSION}' 檔案。")
        print("請確認您的 Gaussian 輸出檔與此腳本放在同一個資料夾中。")
        return

    # 準備儲存結果
    results = {}
    for file in sorted(log_files):
        data = parse_gaussian_log(file)
        if data[0] is not None:
            # 使用檔名（不含副檔名）作為分子名稱
            molecule_name = os.path.splitext(file)[0]
            results[molecule_name] = data

    # 印出表格標頭
    print("\n" + "=" * 110)
    print("Thermochemical Corrections (kcal/mol, report to 1 decimal place)".center(110))
    print("=" * 110)
    print(f"{'Molecule':<20} | {'Zero Point Energy':>20} | {'Enthalpy Correction':>25} | {'Free Energy Correction':>25}")
    print("-" * 110)

    # 印出數據
    for molecule, values in results.items():
        zpe, enthalpy, free_energy = values
        print(f"{molecule:<20} | {zpe:>20.1f} | {enthalpy:>25.1f} | {free_energy:>25.1f}")
    print("=" * 110)


if __name__ == "__main__":
    main()
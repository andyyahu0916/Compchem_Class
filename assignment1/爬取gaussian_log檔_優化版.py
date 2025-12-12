#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
一個用於解析 Gaussian 計算化學軟體輸出檔 (.log) 的 Python 腳本。

功能:
- 提取計算任務的最終結果，特別適用於幾何優化後的數據。
- 擷取 SCF 能量、零點能、Mulliken 電荷、偶極矩和頻率。
- 驗證計算是否 "Normal termination" (正常終止)。
- 程式結構清晰，易於擴展以提取更多類型的數據。

如何使用:
1. 將此腳本與您的 Gaussian log 檔案放在同一個資料夾。
2. 修改下面 `main` 函數中的 `LOG_FILE_PATH` 變數為您的檔案名稱。
3. 執行腳本: python parse_gaussian.py

   或者，從命令列傳遞檔案路徑 (更推薦):
   python parse_gaussian.py your_file_name.log
"""

import sys
import os
from pprint import pprint

def parse_gaussian_log(file_path: str) -> dict:
    """
    解析指定的 Gaussian .log 檔案並提取關鍵數據。

    Args:
        file_path (str): log 檔案的路徑。

    Returns:
        dict: 一個包含所有提取數據的字典。如果檔案無法讀取，則回傳 None。
    """
    # 初始化一個字典來儲存所有我們想要的結果
    results = {
        'normal_termination': False,
        'scf_energy': None,
        'zero_point_energy': None,
        'mulliken_charges': [],
        'dipole_moment': [],
        'frequencies': []
    }

    # 狀態旗標，用於標記是否正在讀取特定多行區塊
    in_mulliken_section = False
    in_dipole_section = False

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"錯誤：找不到檔案 '{file_path}'")
        return None
    except Exception as e:
        print(f"讀取檔案時發生錯誤：{e}")
        return None

    # --- 單一迴圈遍歷檔案所有行 ---
    for line in lines:
        # --- 檢查是否正常終止 ---
        # 因為這句話只在檔案末尾出現一次，所以找到即可
        if "Normal termination of Gaussian" in line:
            results['normal_termination'] = True

        # --- 提取最終的 SCF 能量 ---
        # 格式: SCF Done:  E(RB3LYP) =  -696.096332152     A.U.
        if "SCF Done:" in line:
            parts = line.split()
            # 我們不斷覆蓋舊值，迴圈結束時儲存的自然是最後一個
            results['scf_energy'] = f"{parts[4]} A.U."

        # --- 提取零點能 ---
        # 格式: Zero-point correction=                          0.113303 (Hartree/Particle)
        if "Zero-point correction=" in line:
            parts = line.split()
            results['zero_point_energy'] = f"{parts[2]} Hartree/Particle"

        # --- 處理 Mulliken 電荷區塊 ---
        if "Mulliken charges:" in line:
            in_mulliken_section = True
            results['mulliken_charges'] = []  # 找到新區塊時，清空舊的數據
            continue # 這一行是標題，直接跳到下一行
        
        if "Sum of Mulliken charges" in line:
            in_mulliken_section = False

        if in_mulliken_section:
            results['mulliken_charges'].append(line.strip())

        # --- 處理偶極矩區塊 ---
        if "Dipole moment (field-independent basis, Debye):" in line:
            in_dipole_section = True
            results['dipole_moment'] = [] # 找到新區塊時，清空舊的數據
            continue

        if "Quadrupole moment" in line: # 偶極矩區塊的結束標記
            in_dipole_section = False
        
        if in_dipole_section:
            results['dipole_moment'].append(line.strip())

        # --- 提取頻率 ---
        # 格式: Frequencies --   -22.1933                14.8388               119.2941
        if "Frequencies --" in line:
            # 簡單地將整行加入，更複雜的解析可以再拆分
            results['frequencies'].append(line.strip())
            
    return results


def main():
    """
    主執行函數
    """
    # --- 設定檔案路徑 ---
    # 如果使用者從命令列提供了檔案路徑，則使用它
    # 否則，使用下面預設的檔案名稱
    if len(sys.argv) > 1:
        LOG_FILE_PATH = sys.argv[1]
    else:
        LOG_FILE_PATH = "nitroform.log" # <--- 在這裡修改您的預設檔案名稱

    if not os.path.exists(LOG_FILE_PATH):
        print(f"錯誤：指定的檔案 '{LOG_FILE_PATH}' 不存在。")
        print("用法: python parse_gaussian.py [your_log_file.log]")
        return # 結束程式

    # --- 呼叫解析函式 ---
    final_data = parse_gaussian_log(LOG_FILE_PATH)

    # --- 呈現結果 ---
    if final_data:
        print("="*50)
        print(f"檔案 '{LOG_FILE_PATH}' 解析結果")
        print("="*50)

        # 首先報告計算狀態，這是最重要的
        if final_data['normal_termination']:
            print("✅ 狀態: 計算已正常終止 (Normal Termination)。\n")
        else:
            print("⚠️ 警告: 計算未正常終止，結果可能不可靠！\n")
        
        # 使用 pprint 美觀地印出整個字典
        pprint(final_data)
        print("="*50)


if __name__ == "__main__":
    main()
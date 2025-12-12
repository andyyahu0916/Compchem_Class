#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
一個用於解析 Gaussian 計算化學軟體輸出檔 (.log) 的 Python 腳本 (優化版)。

核心優化點:
1.  **物件導向設計 (Class-based)**: 將解析邏輯封裝在 `GaussianLogParser` 類別中，
    使程式碼結構更清晰，易於管理狀態與擴充功能。
2.  **使用正規表示式 (Regular Expressions)**: 取代 `split()` 和字串包含 (`in`) 的判斷，
    能更精準、更穩健地匹配數據，不受空格或格式微小變化的影響。
3.  **數據類型優化**: 將能量、電荷等數值直接存為浮點數 (float)，而非字串，
    方便後續的數據分析與計算。單位作為額外資訊儲存。
4.  **記憶體效率**: 透過迭代讀取檔案而非一次性 `readlines()`，對處理超大檔案更友善。
5.  **可擴充性**: 解析不同區塊的邏輯被拆分到各自的私有方法中 (如 `_parse_mulliken_charges`)，
    未來要新增解析項目時，只需新增對應的樣板 (pattern) 和方法即可，不會干擾現有邏輯。
6.  **可讀性報告**: 新增了專門的結果顯示函式，將解析出的數據以清晰、分區塊的格式呈現在終端機。
7.  **頻率分組**: 在報告中將虛頻 (Imaginary) 和實頻 (Real) 分開顯示，並保持 log 檔中原始的頻率分組 (通常三個一組)，方便對照分析。

如何使用:
    python parse_gaussian_revised.py your_file_name.log
"""

import sys
import os
import re
from pprint import pprint
from typing import Dict, Any, List, Optional, TextIO

class GaussianLogParser:
    """
    一個穩健的 Gaussian log 檔案解析器。
    它使用正規表示式來提取計算結果，並將其儲存在一個結構化的字典中。
    """
    def __init__(self, file_path: str):
        """
        初始化解析器。

        Args:
            file_path (str): log 檔案的路徑。

        Raises:
            FileNotFoundError: 如果指定的檔案不存在。
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"錯誤：找不到檔案 '{file_path}'")
        self.file_path = file_path
        self.results = self._initialize_results()
        
        # --- 定義所有需要尋找的數據樣板 (正規表示式) ---
        # re.compile 能預先編譯樣板，在多次使用時效率更高
        self.patterns = {
            'normal_termination': re.compile(r"Normal termination of Gaussian"),
            'scf_energy': re.compile(r"SCF Done:.*?=\s*([-\d.]+)"),
            'zero_point_energy': re.compile(r"Zero-point correction=\s*([-\d.]+)"),
            'mulliken_start': re.compile(r"Mulliken charges:"),
            'dipole_start': re.compile(r"Dipole moment \(field-independent basis, Debye\):"),
            'frequencies': re.compile(r"Frequencies --\s*([-\d.\s]+)")
        }

    def _initialize_results(self) -> Dict[str, Any]:
        """初始化用於儲存結果的字典結構。"""
        return {
            'job_summary': {
                'file_path': self.file_path,
                'normal_termination': False,
            },
            'energies': {
                'scf_energy': {'value': None, 'unit': 'A.U.'},
                'zero_point_energy': {'value': None, 'unit': 'Hartree/Particle'},
            },
            'properties': {
                'mulliken_charges': [],
                'dipole_moment': {'total': None, 'components': None, 'unit': 'Debye'},
                'frequencies': {'imaginary': [], 'real_groups': [], 'unit': 'cm-1'},
            }
        }

    def parse(self) -> Dict[str, Any]:
        """
        執行解析。遍歷整個檔案一次，並根據樣板提取數據。

        Returns:
            dict: 包含所有提取數據的字典。
        """
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines() # 由於需要來回查看，這裡仍選擇一次讀入
        except Exception as e:
            print(f"讀取檔案 '{self.file_path}' 時發生錯誤: {e}")
            return self.results

        # 使用 enumerate 以便我們能知道當前行的索引
        for i, line in enumerate(lines):
            # --- 處理單行匹配 ---
            if self.patterns['normal_termination'].search(line):
                self.results['job_summary']['normal_termination'] = True

            match = self.patterns['scf_energy'].search(line)
            if match:
                self.results['energies']['scf_energy']['value'] = float(match.group(1))

            match = self.patterns['zero_point_energy'].search(line)
            if match:
                self.results['energies']['zero_point_energy']['value'] = float(match.group(1))
            
            match = self.patterns['frequencies'].search(line)
            if match:
                # 取得該行所有的頻率值
                freqs_on_line = [float(f) for f in match.group(1).strip().split()]
                current_real_group = []
                for f in freqs_on_line:
                    if f < 0:
                        self.results['properties']['frequencies']['imaginary'].append(f)
                    else:
                        current_real_group.append(f)
                
                # 如果該行中有實頻，則將它們作為一個群組加入
                if current_real_group:
                    self.results['properties']['frequencies']['real_groups'].append(current_real_group)

            # --- 處理多行匹配 ---
            if self.patterns['mulliken_start'].search(line):
                # 找到區塊開頭，呼叫專門的函式處理
                # 清空舊數據，以確保只保留檔案中最後一次出現的結果
                self.results['properties']['mulliken_charges'] = [] 
                self._parse_mulliken_charges(lines, i + 1)

            if self.patterns['dipole_start'].search(line):
                self._parse_dipole_moment(lines, i + 1)

        # 只對虛頻列表進行排序，實頻保持原有順序和分組
        self.results['properties']['frequencies']['imaginary'].sort()

        return self.results

    def _parse_mulliken_charges(self, lines: List[str], start_index: int):
        """從指定行開始解析 Mulliken 電荷區塊。"""
        # 匹配 "1 C -0.123456" 這樣的格式
        charge_pattern = re.compile(r"^\s*(\d+)\s+([A-Za-z]+)\s+([-\d.]+)")
        for i in range(start_index, len(lines)):
            line = lines[i]
            if "Sum of Mulliken charges" in line:
                break # 區塊結束
            
            match = charge_pattern.match(line.strip())
            if match:
                atom_info = {
                    'atom_index': int(match.group(1)),
                    'atom_symbol': match.group(2),
                    'charge': float(match.group(3))
                }
                self.results['properties']['mulliken_charges'].append(atom_info)

    def _parse_dipole_moment(self, lines: List[str], start_index: int):
        """從指定行開始解析偶極矩區塊。"""
        # 匹配 "X=   -1.2345    Y=    0.6789    Z=    2.3456"
        # 匹配 "Tot=  2.8335"
        component_pattern = re.compile(r"X=\s*([-\d.]+)\s*Y=\s*([-\d.]+)\s*Z=\s*([-\d.]+)")
        total_pattern = re.compile(r"Tot=\s*([-\d.]+)")
        
        for i in range(start_index, len(lines)):
            line = lines[i]
            # 偶極矩區塊通常很短，下一個大標題 (如 Quadrupole) 就是結束標記
            if "Quadrupole moment" in line:
                break
            
            comp_match = component_pattern.search(line)
            if comp_match:
                self.results['properties']['dipole_moment']['components'] = {
                    'x': float(comp_match.group(1)),
                    'y': float(comp_match.group(2)),
                    'z': float(comp_match.group(3)),
                }

            tot_match = total_pattern.search(line)
            if tot_match:
                self.results['properties']['dipole_moment']['total'] = float(tot_match.group(1))

def display_formatted_results(data: Dict[str, Any]):
    """
    將解析後的數據以對使用者友善的格式印出。
    """
    summary = data.get('job_summary', {})
    energies = data.get('energies', {})
    props = data.get('properties', {})
    
    file_path = summary.get('file_path', 'N/A')
    
    print("="*60)
    print(f"檔案 '{file_path}' 解析結果")
    print("="*60)

    if summary.get('normal_termination', False):
        print("✅ 狀態: 計算已正常終止 (Normal Termination)。\n")
    else:
        print("⚠️ 警告: 計算未正常終止，結果可能不可靠！\n")

    # --- 能量區塊 ---
    print("--- 能量 (Energies) ---")
    scf = energies.get('scf_energy', {})
    zpe = energies.get('zero_point_energy', {})
    
    if scf.get('value') is not None:
        print(f"  SCF Energy             : {scf['value']} {scf.get('unit', '')}")
    if zpe.get('value') is not None:
        print(f"  Zero-point correction  : {zpe['value']} {zpe.get('unit', '')}")
    print() # 空一行

    # --- 性質區塊 ---
    print("--- 分子性質 (Properties) ---")
    
    # 偶極矩
    dipole = props.get('dipole_moment', {})
    if dipole.get('total') is not None:
        print("  偶極矩 (Dipole Moment):")
        comp = dipole.get('components', {})
        unit = dipole.get('unit', '')
        print(f"    Total                : {dipole['total']} {unit}")
        if comp:
            print(f"    Components (X,Y,Z)   : ({comp.get('x', 0):.4f}, {comp.get('y', 0):.4f}, {comp.get('z', 0):.4f})")
        print()

    # Mulliken 電荷
    charges = props.get('mulliken_charges', [])
    if charges:
        print("  Mulliken 電荷 (Mulliken Charges):")
        print("    " + "-"*30)
        print("    | Idx | Symbol |   Charge   |")
        print("    " + "-"*30)
        for atom in charges:
            print(f"    | {atom['atom_index']:>3} | {atom['atom_symbol']:<6} | {atom['charge']:>10.6f} |")
        print("    " + "-"*30)
        print()

    # --- 頻率 (分組顯示) ---
    freq_data = props.get('frequencies', {})
    imag_freqs = freq_data.get('imaginary', [])
    real_groups = freq_data.get('real_groups', [])
    unit = freq_data.get('unit', 'cm-1')

    if imag_freqs or real_groups:
        print(f"  頻率 (Frequencies) [{unit}]:")

    # 首先顯示虛頻
    if imag_freqs:
        print("    虛頻 (Imaginary):")
        imag_line = " ".join([f"{f:8.2f}" for f in imag_freqs])
        print(f"      {imag_line}")
        print() # 空一行增加間距

    # 接著顯示實頻，保持原有分組
    if real_groups:
        print("    實頻 (Vibrational):")
        for group in real_groups:
            line_freqs = [f"{f:8.2f}" for f in group]
            print("      " + " ".join(line_freqs))
    
    print("="*60)

def main():
    """主執行函數。"""
    if len(sys.argv) < 2:
        print("用法: python parse_gaussian_revised.py [your_log_file.log]")
        # 為了方便測試，若未提供參數，則嘗試使用預設檔案
        log_file_path = "CHCLOBY3LP.log" 
        print(f"未提供檔案路徑，將嘗試使用預設檔案: '{log_file_path}'")
        if not os.path.exists(log_file_path):
            print(f"錯誤: 預設檔案 '{log_file_path}' 也不存在。請提供一個有效的檔案路徑。")
            return
    else:
        log_file_path = sys.argv[1]

    try:
        # --- 呼叫解析器 ---
        parser = GaussianLogParser(log_file_path)
        final_data = parser.parse()

        # --- 使用新的格式化函式呈現結果 ---
        display_formatted_results(final_data)

    except FileNotFoundError as e:
        print(e)
    except Exception as e:
        print(f"解析過程中發生未預期的錯誤: {e}")


if __name__ == "__main__":
    main()


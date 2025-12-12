import os

file_path = "nitroform.log"

def whatever_after_normal_termination(file_path):
    with open(file_path) as file:
        lines = file.readlines()  # 讀取整個文件並將每一行存入lines

    normal_termination_index = -1

    for v, line in enumerate(lines):
        if "Normal termination" in line:
            normal_termination_index = v
            break  # 找到後立即退出循環

    if normal_termination_index == -1:
        return  # 如果沒有找到 "Normal termination"，則返回

    # 初始化其他變數
    frequencies_index = 0
    scf_done_index = 0
    mulliken_index = 0
    dipole_moment_index = 0
    mulliken_charges = []
    mulliken_section = False
    dipole_moment = []
    dipole_moment_section = False

    # 這裡可以繼續處理 normal_termination_index 之後的邏輯

    for w in range(normal_termination_index+1, len(lines)):
        if "SCF Done" in lines[w]:
            scf_done_index = w
            print(w)
            print(lines[scf_done_index])
            break
    if scf_done_index == 0:
        print("未找到SCF Done")

    for x in range(normal_termination_index+1, len(lines)):
        if "Frequencies" in lines[x]:
            frequencies_index = x
            print(x)
            print(lines[frequencies_index])
            break
    if frequencies_index == 0:
        print("未找到Frequencies")
  
    for y in range(normal_termination_index+1, len(lines)):
        if "Mulliken charges:" in lines[y]:
            mulliken_index = y
            mulliken_section = True
            continue
        elif mulliken_section:
            if "Sum of Mulliken charges" in lines[y]:
                mulliken_section = False
                break
            else:
                mulliken_charges.append(lines[y].strip())

    for z in range(normal_termination_index+1, len(lines)):
        if "Dipole moment" in lines[z]:
            dipole_moment_index = z
            dipole_moment_section = True
            continue
        elif dipole_moment_section:
            if "Quadrupole moment" in lines[z]:
                dipole_moment_section = False
                break
            else:
                dipole_moment.append(lines[z].strip())

    print(mulliken_index,"\nMulliken charges:")
    if mulliken_charges:
        for charges in mulliken_charges:
            print(charges)
    else:
        print("未找到 Mulliken charges")

    print(" ")

    print(dipole_moment_index,"\nDipole moment:")
    if dipole_moment:
        for moments in dipole_moment:
            print(moments)
    else:
        print("未找到 Dipole moment")

whatever_after_normal_termination(file_path)
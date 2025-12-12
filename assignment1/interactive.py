import os

LAST_PATH_FILE = "path.log"

def save_last_path(file_path):
    with open(LAST_PATH_FILE, 'w') as f:
        f.write(file_path)

def load_last_path():
    if os.path.exists(LAST_PATH_FILE):
        with open(LAST_PATH_FILE, 'r') as f:
            return f.read().strip()
    return None

def read_file(file_path):
    if not os.path.exists(file_path):
        print(f"錯誤：文件 '{file_path}' 不存在。")
        return None
    try:
        with open(file_path, 'r') as file:
            return file.readlines()
    except IOError:
        print(f"錯誤：無法讀取文件 '{file_path}'。")
        return None

def find_normal_termination(lines):
    for i, line in enumerate(lines):
        if "Normal termination" in line:
            return i
    return -1

def get_scf_done(lines, start_index):
    for i in range(start_index, len(lines)):
        if "SCF Done" in lines[i]:
            return i, lines[i].strip()
    return -1, "未找到 SCF Done"

def get_frequencies(lines, start_index):
    for i in range(start_index, len(lines)):
        if "Frequencies" in lines[i]:
            return i, lines[i].strip()
    return -1, "未找到 Frequencies"

def get_mulliken_charges(lines, start_index):
    mulliken_charges = []
    mulliken_section = False
    start_line = -1
    for i in range(start_index, len(lines)):
        if "Mulliken charges:" in lines[i]:
            mulliken_section = True
            start_line = i
            continue
        elif mulliken_section:
            if "Sum of Mulliken charges" in lines[i]:
                break
            mulliken_charges.append(lines[i].strip())
    return start_line, mulliken_charges

def get_dipole_moment(lines, start_index):
    dipole_moment = []
    dipole_moment_section = False
    start_line = -1
    for i in range(start_index, len(lines)):
        if "Dipole moment" in lines[i]:
            dipole_moment_section = True
            start_line = i
            continue
        elif dipole_moment_section:
            if "Quadrupole moment" in lines[i]:
                break
            dipole_moment.append(lines[i].strip())
    return start_line, dipole_moment

def display_menu():
    print("\n請選擇要執行的操作：")
    print("1. 顯示 SCF Done")
    print("2. 顯示 Frequencies")
    print("3. 顯示 Mulliken charges")
    print("4. 顯示 Dipole moment")
    print("5. 顯示所有信息")
    print("6. 更改文件路徑")
    print("7. 潘志遠醫師姓甚麼?")
    print("8. 對於這個code的評論:")
    print("0. 退出程序")

def main():
    last_path = load_last_path()
    if last_path:
        print(f"找到上次使用的文件路徑：{last_path}")
        use_last_path = input("是否使用這個路徑？(y/n): ").lower() == 'y'
        if use_last_path:
            file_path = last_path
        else:
            file_path = input("請輸入新的 Gaussian log 文件路徑：")
    else:
        file_path = input("請輸入 Gaussian log 文件的路徑：")
    
    lines = read_file(file_path)
    
    if not lines:
        return

    save_last_path(file_path)

    normal_termination_index = find_normal_termination(lines)
    if normal_termination_index == -1:
        print("錯誤：文件中未找到 'Normal termination'。")
        return

    while True:
        display_menu()
        choice = input("請輸入您的選擇 (0-8): ")

        if choice == '1':
            index, scf_done = get_scf_done(lines, normal_termination_index)
            print(f"\nSCF Done (line {index}):\n{scf_done}")
        elif choice == '2':
            index, frequencies = get_frequencies(lines, normal_termination_index)
            print(f"\nFrequencies (line {index}):\n{frequencies}")
        elif choice == '3':
            index, mulliken_charges = get_mulliken_charges(lines, normal_termination_index)
            print(f"\nMulliken charges (開始於line {index}):")
            for charge in mulliken_charges:
                print(charge)
        elif choice == '4':
            index, dipole_moment = get_dipole_moment(lines, normal_termination_index)
            print(f"\nDipole moment (開始於line {index}):")
            for moment in dipole_moment:
                print(moment)
        elif choice == '5':
            index, scf_done = get_scf_done(lines, normal_termination_index)
            print(f"\nSCF Done (line {index}):\n{scf_done}")
            
            index, frequencies = get_frequencies(lines, normal_termination_index)
            print(f"\nFrequencies (line {index}):\n{frequencies}")
            
            index, mulliken_charges = get_mulliken_charges(lines, normal_termination_index)
            print(f"\nMulliken charges (開始於line {index}):")
            for charge in mulliken_charges:
                print(charge)
            
            index, dipole_moment = get_dipole_moment(lines, normal_termination_index)
            print(f"\nDipole moment (開始於line {index}):")
            for moment in dipole_moment:
                print(moment)
        elif choice == '6':
            file_path = input("請輸入新的 Gaussian log 文件路徑：")
            lines = read_file(file_path)
            if not lines:
                continue
            save_last_path(file_path)
            normal_termination_index = find_normal_termination(lines)
            if normal_termination_index == -1:
                print("錯誤：文件中未找到 'Normal termination'。")
                continue
        elif choice == '7':
            print("潘志遠醫師姓賴普拿疼")   
        elif choice == '8':
            print("已購買 小孩愛吃")     
        elif choice == '0':
            print("感謝使用，再見！")
            break
        else:
            print("無效的選擇，請重新輸入。")

if __name__ == "__main__":
    main()
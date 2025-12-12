import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

# ==============================================================================
# 數據已根據您提供的 Assignment2.doc 文件更新
# 包含了 CH2O, ClCHO, 和 CCl2O 的全部18個數據點
# ==============================================================================

# [cite_start]HF/3-21G 計算的頻率 (單位: cm⁻¹) [cite: 4, 5]
hf_calculated = [
    # CH2O
    1337.3, 1378.4, 1692.6, 1915.5, 3162.3, 3233.4,
    # CHClO
    414.1, 670.4, 1031.3, 1408.2, 1965.5, 3346.6,
    # CCl2O
    285.3, 431.8, 505.9, 586.5, 790.0, 2021.8
]

# [cite_start]B3LYP/6-31G(d) 計算的頻率 (單位: cm⁻¹) [cite: 4, 5]
b3lyp_calculated = [
    # CH2O
    1198.7, 1279.7, 1563.0, 1849.2, 2915.8, 2966.9,
    # CHClO
    448.71, 730.46, 944.77, 1357.39, 1878.11, 3091.61,
    # CCl2O
    301.9, 435.8, 559.9, 580.8, 829.3, 1903.6
]

# [cite_start]實驗得到的頻率 (單位: cm⁻¹) [cite: 4, 5]
experimental = [
    # CH2O
    1167.3, 1249.1, 1500.1, 1746.1, 2782.5, 2843.1,
    # CHClO
    457.0, 738.8, 932.2, 1307.2, 1784.1, 2929.2,
    # CCl2O
    285.0, 440.0, 567.0, 580.0, 849.0, 1827.0
]
# ==============================================================================
# 底下的程式碼不需要修改
# ==============================================================================

# 設定整體繪圖樣式與字型比例
sns.set_theme(style='ticks', context='paper', font_scale=1.4)
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial', 'Helvetica']
plt.rcParams['mathtext.fontset'] = 'dejavusans'
plt.rcParams['axes.linewidth'] = 1.2

# 讓散佈點和回歸線有一致的色盤
palette = sns.color_palette('deep')

def line(x, a):
    return a * x

def calculate_r_squared(y_true, y_pred):
    """計算 R² 值"""
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    return 1 - (ss_res / ss_tot)

# (a) 繪製 HF/3-21G vs. 實驗頻率圖
fig, ax = plt.subplots(figsize=(9, 7))

# 繪製數據點（增加視覺層次）
ax.scatter(
    hf_calculated,
    experimental,
    s=120,
    c=palette[0],
    alpha=0.8,
    edgecolors='white',
    linewidths=2,
    zorder=3,
    label='Data Points'
)
ax.scatter(
    hf_calculated,
    experimental,
    s=120,
    facecolors='none',
    edgecolors='black',
    linewidths=1.2,
    zorder=4
)
    
params_hf, _ = curve_fit(line, hf_calculated, experimental)
slope_hf = params_hf[0]

x_fit_hf = np.array(sorted(hf_calculated))
y_fit_hf = line(x_fit_hf, slope_hf)

# 計算 R²
r2_hf = calculate_r_squared(np.array(experimental), line(np.array(hf_calculated), slope_hf))

# 繪製理想對比線 (y=x)
max_val = max(max(hf_calculated), max(experimental))
ax.plot(
    [0, max_val],
    [0, max_val],
    color='gray',
    linewidth=2,
    linestyle='--',
    alpha=0.6,
    zorder=1,
    label='Ideal (y = x)'
)

ax.plot(
    x_fit_hf,
    y_fit_hf,
    color=palette[3],
    linewidth=2.5,
    linestyle='-',
    alpha=0.85,
    zorder=2,
    label=f'Linear Fit: $y = {slope_hf:.4f}x$\n$R^2 = {r2_hf:.4f}$'
)

ax.set_xlabel('HF/3-21G Calculated Frequencies (cm$^{-1}$)', fontsize=14, fontweight='bold')
ax.set_ylabel('Experimental Frequencies (cm$^{-1}$)', fontsize=14, fontweight='bold')
ax.set_title('HF/3-21G vs. Experimental Frequencies', fontsize=16, fontweight='bold', pad=20)

# 設定軸範圍從0開始
ax.set_xlim(left=0)
ax.set_ylim(bottom=0)

# 美化網格
ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.8, color='gray', zorder=1)
ax.set_axisbelow(True)

# 改進圖例
legend = ax.legend(
    loc='upper left',
    frameon=True,
    fancybox=True,
    shadow=True,
    framealpha=0.95,
    edgecolor='black',
    fontsize=11
)
legend.get_frame().set_linewidth(1.2)

# 優化刻度
ax.tick_params(axis='both', which='major', labelsize=11, width=1.2, length=6)
ax.tick_params(axis='both', which='minor', width=0.8, length=3)

sns.despine(trim=True)
plt.tight_layout()
# 儲存圖檔
plt.savefig('hf_plot.png', dpi=600, bbox_inches='tight', facecolor='white')
#plt.savefig('hf_plot.pdf', bbox_inches='tight', facecolor='white')
plt.clf()

# (b) 繪製 B3LYP/6-31G(d) vs. 實驗頻率圖
fig, ax = plt.subplots(figsize=(9, 7))

# 繪製數據點（增加視覺層次）
ax.scatter(
    b3lyp_calculated,
    experimental,
    s=120,
    c=palette[1],
    alpha=0.8,
    edgecolors='white',
    linewidths=2,
    zorder=3,
    label='Data Points'
)
ax.scatter(
    b3lyp_calculated,
    experimental,
    s=120,
    facecolors='none',
    edgecolors='black',
    linewidths=1.2,
    zorder=4
)

params_b3lyp, _ = curve_fit(line, b3lyp_calculated, experimental)
slope_b3lyp = params_b3lyp[0]

x_fit_b3lyp = np.array(sorted(b3lyp_calculated))
y_fit_b3lyp = line(x_fit_b3lyp, slope_b3lyp)

# 計算 R²
r2_b3lyp = calculate_r_squared(np.array(experimental), line(np.array(b3lyp_calculated), slope_b3lyp))

# 繪製理想對比線 (y=x)
max_val = max(max(b3lyp_calculated), max(experimental))
ax.plot(
    [0, max_val],
    [0, max_val],
    color='gray',
    linewidth=2,
    linestyle='--',
    alpha=0.6,
    zorder=1,
    label='Ideal (y = x)'
)

ax.plot(
    x_fit_b3lyp,
    y_fit_b3lyp,
    color=palette[2],
    linewidth=2.5,
    linestyle='-',
    alpha=0.85,
    zorder=2,
    label=f'Linear Fit: $y = {slope_b3lyp:.4f}x$\n$R^2 = {r2_b3lyp:.4f}$'
)

ax.set_xlabel('B3LYP/6-31G(d) Calculated Frequencies (cm$^{-1}$)', fontsize=14, fontweight='bold')
ax.set_ylabel('Experimental Frequencies (cm$^{-1}$)', fontsize=14, fontweight='bold')
ax.set_title('B3LYP/6-31G(d) vs. Experimental Frequencies', fontsize=16, fontweight='bold', pad=20)

# 設定軸範圍從0開始
ax.set_xlim(left=0)
ax.set_ylim(bottom=0)

# 美化網格
ax.grid(True, alpha=0.3, linestyle='--', linewidth=0.8, color='gray', zorder=1)
ax.set_axisbelow(True)

# 改進圖例
legend = ax.legend(
    loc='upper left',
    frameon=True,
    fancybox=True,
    shadow=True,
    framealpha=0.95,
    edgecolor='black',
    fontsize=11
)
legend.get_frame().set_linewidth(1.2)

# 優化刻度
ax.tick_params(axis='both', which='major', labelsize=11, width=1.2, length=6)
ax.tick_params(axis='both', which='minor', width=0.8, length=3)

sns.despine(trim=True)
plt.tight_layout()
# 儲存圖檔
plt.savefig('b3lyp_plot.png', dpi=600, bbox_inches='tight', facecolor='white')
#plt.savefig('b3lyp_plot.pdf', bbox_inches='tight', facecolor='white')

# 印出計算出的斜率 (頻率校正因子)
print("計算完成！")
print(f"HF/3-21G 的頻率校正因子 (斜率): {slope_hf:.4f}")
print(f"B3LYP/6-31G(d) 的頻率校正因子 (斜率): {slope_b3lyp:.4f}")
print(f"HF/3-21G 的 R² 值: {r2_hf:.4f}")
print(f"B3LYP/6-31G(d) 的 R² 值: {r2_b3lyp:.4f}") 

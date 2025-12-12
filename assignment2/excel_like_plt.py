import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit

# 您的資料保持不變
hf_calculated = [1337.3, 1378.4, 1692.6, 1915.5, 3162.3, 3233.4,
                 414.1, 670.4, 1031.3, 1408.2, 1965.5, 3346.6,
                 285.3, 431.8, 505.9, 586.5, 790.0, 2021.8]

b3lyp_calculated = [1198.7, 1279.7, 1563.0, 1849.2, 2915.8, 2966.9,
                    448.71, 730.46, 944.77, 1357.39, 1878.11, 3091.61,
                    301.9, 435.8, 559.9, 580.8, 829.3, 1903.6]

experimental = [1167.3, 1249.1, 1500.1, 1746.1, 2782.5, 2843.1,
                457.0, 738.8, 932.2, 1307.2, 1784.1, 2929.2,
                285.0, 440.0, 567.0, 580.0, 849.0, 1827.0]

# Excel 風格設定
plt.rcParams['font.family'] = 'sans-serif'
plt.rcParams['font.sans-serif'] = ['Calibri', 'Arial', 'DejaVu Sans']
plt.rcParams['font.size'] = 10
plt.rcParams['axes.titlesize'] = 11
plt.rcParams['axes.labelsize'] = 10
plt.rcParams['axes.linewidth'] = 0.75
plt.rcParams['xtick.labelsize'] = 9
plt.rcParams['ytick.labelsize'] = 9
plt.rcParams['legend.fontsize'] = 9

# Excel 配色
excel_colors = ['#4472C4', '#ED7D31', '#A5A5A5', '#FFC000']

def line(x, a):
    return a * x

def calculate_r_squared(y_true, y_pred):
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    return 1 - (ss_res / ss_tot)

# (a) HF/3-21G 圖
fig, ax = plt.subplots(figsize=(8, 6))

# 繪製數據點（單層即可）
ax.scatter(
    hf_calculated,
    experimental,
    s=60,
    c=excel_colors[0],
    alpha=1.0,
    edgecolors='none',
    zorder=3,
    label='Data Points'
)

# 回歸計算
params_hf, _ = curve_fit(line, hf_calculated, experimental)
slope_hf = params_hf[0]
x_fit_hf = np.array(sorted(hf_calculated))
y_fit_hf = line(x_fit_hf, slope_hf)
r2_hf = calculate_r_squared(np.array(experimental), line(np.array(hf_calculated), slope_hf))

# 理想線
max_val = max(max(hf_calculated), max(experimental))
ax.plot(
    [0, max_val],
    [0, max_val],
    color='#A5A5A5',
    linewidth=1.5,
    linestyle='--',
    alpha=0.7,
    zorder=1,
    label='Ideal (y = x)'
)

# 回歸線
ax.plot(
    x_fit_hf,
    y_fit_hf,
    color=excel_colors[1],
    linewidth=2,
    linestyle='-',
    zorder=2,
    label=f'Linear Fit: y = {slope_hf:.4f}x\nR² = {r2_hf:.4f}'
)

# 標籤（移除粗體）
ax.set_xlabel('HF/3-21G Calculated Frequencies (cm⁻¹)', fontsize=10)
ax.set_ylabel('Experimental Frequencies (cm⁻¹)', fontsize=10)
ax.set_title('HF/3-21G vs. Experimental Frequencies', fontsize=11, pad=15)

# 軸範圍
ax.set_xlim(left=0)
ax.set_ylim(bottom=0)

# Excel 風格網格
ax.grid(True, alpha=0.25, linestyle='-', linewidth=0.5, color='#D0D0D0', zorder=0)
ax.set_axisbelow(True)

# 完整邊框
for spine in ax.spines.values():
    spine.set_visible(True)
    spine.set_linewidth(0.75)
    spine.set_color('#595959')

# 簡化圖例
legend = ax.legend(
    loc='upper left',
    frameon=True,
    fancybox=False,
    shadow=False,
    framealpha=1.0,
    edgecolor='#D0D0D0',
    fontsize=9
)
legend.get_frame().set_linewidth(0.75)

# 刻度設定
ax.tick_params(axis='both', which='major', labelsize=9, width=0.75, length=4, color='#595959')

plt.tight_layout()
plt.savefig('hf_plot_excel_style.png', dpi=300, bbox_inches='tight', facecolor='white')
plt.show()

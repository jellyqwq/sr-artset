"""SR Inventory Analyst - 数据分析与可视化模块"""

from __future__ import annotations

import io
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import curve_fit


# 配置中文字体
def _configure_font() -> None:
    import platform
    import matplotlib.font_manager as fm

    if matplotlib.get_backend().lower() == 'Agg':
        return

    # 优先尝试系统字体
    if platform.system() == 'Darwin':
        # macOS: PingFang SC (华文细黑)
        available = [f.name for f in fm.fontManager.ttflist]
        pingfang_candidates = ['PingFang SC', 'PingFang TC', 'PingFang HK', 'Hiragino Sans']
        for name in pingfang_candidates:
            if name in available:
                matplotlib.rcParams['font.sans-serif'] = [name]
                break
        else:
            matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS']
    elif Path("/sys").is_dir():
        matplotlib.rcParams['font.sans-serif'] = ['SimHei']
    else:
        matplotlib.rcParams['font.sans-serif'] = ['Arial Unicode MS']

    matplotlib.rcParams['axes.unicode_minus'] = False


# 指数拟合模型
def _exponential(x: np.ndarray, a: float, b: float, c: float) -> np.ndarray:
    return a * np.exp(b * x) + c


def load_data(csv_path: str | Path = "data/merged.csv") -> pd.DataFrame:
    """加载并预处理数据，自动补全时间间隙"""
    df = pd.read_csv(csv_path)
    df = df.sort_values('timestamp').reset_index(drop=True)

    # 标记超过1小时的时间间隙
    df['time_diff'] = df['timestamp'].diff()
    gap_threshold = 3600  # 1小时

    # 找出需要补全的间隙
    gaps = df[df['time_diff'] > gap_threshold]
    if gaps.empty:
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s').dt.tz_localize('UTC').dt.tz_convert('Asia/Shanghai')
        return df

    # 为每个间隙生成补全点
    filled_rows = []
    for idx, row in gaps.iterrows():
        prev_idx = idx - 1
        prev_ts = df.loc[prev_idx, 'timestamp']
        prev_val = df.loc[prev_idx, 'first_stage_left']
        curr_ts = row['timestamp']
        curr_val = row['first_stage_left']

        # 根据间隙大小生成补全点（每小时2个点）
        n_points = max(2, int(row['time_diff'] / 1800))
        new_ts = np.linspace(prev_ts + 1, curr_ts - 1, n_points)
        new_val = np.linspace(prev_val, curr_val, n_points)

        for ts, val in zip(new_ts, new_val):
            filled_rows.append({
                'timestamp': int(ts),
                'first_stage_left': int(round(val)),
                'second_stage_left': prev_val,  # 占位
                'second_stage_extra_left': 0,
                'share_draw_left': 0,
            })

    # 合并补全数据
    if filled_rows:
        filled_df = pd.DataFrame(filled_rows)
        df = pd.concat([df, filled_df], ignore_index=True)
        df = df.sort_values('timestamp').reset_index(drop=True)

    # 去重（保留原始点，补全点覆盖空隙）
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s').dt.tz_localize('UTC').dt.tz_convert('Asia/Shanghai')
    return df


def compute_time_diffs(df: pd.DataFrame) -> pd.DataFrame:
    """计算时间差和first_stage变化"""
    df = df.copy()
    df['time_diff'] = df['timestamp'].diff().dt.total_seconds()
    df['first_stage_diff'] = df['first_stage_left'].diff()

    grouped = df.groupby('first_stage_left')['timestamp'].max().reset_index()
    grouped['time_diff'] = grouped['timestamp'].diff().dt.total_seconds()
    grouped = grouped.iloc[::-1]  # reverse
    grouped['time_diff_reverse'] = grouped['time_diff'] * -1 / 3600
    return grouped


def fit_exponential(timestamps: np.ndarray, values: np.ndarray) -> tuple:
    """指数拟合，返回参数（添加边界约束防止数值溢出）"""
    X = timestamps.astype('datetime64[s]').astype(np.int64)
    X_norm = X - X.min()
    v_min, v_max = values.min(), values.max()
    p0 = [v_max - v_min, -1e-7, v_min]
    bounds = ([0, -1e-5, v_min - 10], [v_max * 2, 1e-5, v_max + 10])
    return curve_fit(_exponential, X_norm, values, p0=p0, bounds=bounds, maxfev=10000)


def plot_artset(df: pd.DataFrame, output_path: str | Path | None = None) -> bytes:
    """绘制纪念册数据图表，返回PNG二进制数据"""
    _configure_font()

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 12))

    # 图1: 时间序列 + 指数拟合
    ax1.plot(df['timestamp'], df['first_stage_left'], '-o', color='g', markersize=2, label='纪念册数量')
    ax1.set_xlabel('时间')
    ax1.set_ylabel('纪念册数量（万）')
    ax1.set_title('纪念册随时间变化（指数拟合）')
    ax1.set_ylim(bottom=0)
    ax1.grid(True)

    # 指数拟合
    X = df['timestamp'].values.astype('datetime64[s]').astype(np.int64)
    X_norm = X - X.min()
    y = df['first_stage_left'].values

    popt, _ = fit_exponential(df['timestamp'].values, y)
    a_fit, b_fit, c_fit = popt

    x_fit = np.linspace(X_norm.min(), X_norm.max(), 500)
    y_fit = _exponential(x_fit, *popt)
    ts_fit = pd.to_datetime(x_fit + X.min(), unit='s')

    ax1.plot(ts_fit, y_fit, color='r', linewidth=2,
             label=f'指数拟合\n$y={a_fit:.2f}\\,e^{{{b_fit:.2e}x}}+{c_fit:.2f}$')

    # 预测延伸线
    pred_end_ts = 1745611199
    x_pred_end = pred_end_ts - X.min()
    if x_pred_end > X_norm.max():
        x_ext = np.linspace(X_norm.max(), x_pred_end, 100)
        y_ext = _exponential(x_ext, *popt)
        ts_ext = pd.to_datetime(x_ext + X.min(), unit='s')
        ax1.plot(ts_ext, y_ext, linestyle='--', color='blue', linewidth=2,
                 label="预测延伸线 (至2025-04-26)")
        y_pred = _exponential(x_pred_end, *popt)
        ax1.annotate(f'y={y_pred:.2f}',
                     xy=(pd.to_datetime(pred_end_ts, unit='s'), y_pred),
                     xytext=(pd.to_datetime(pred_end_ts, unit='s'), y_pred + 0.5),
                     arrowprops=dict(facecolor='blue', arrowstyle='->'),
                     fontsize=10, color='blue')

    ax1.legend()

    # 图2: 消耗时间差
    grouped = compute_time_diffs(df)

    ax2.plot(grouped['first_stage_left'], grouped['time_diff_reverse'],
             marker='o', color='b', label='时间差 (小时)')
    ax2.invert_xaxis()
    ax2.set_xlabel('纪念册数量（万）')
    ax2.set_ylabel('时间差(小时)')
    ax2.set_title('纪念册消耗时间差')
    ax2.grid(True)

    y_mean = grouped['time_diff_reverse'].mean()
    ax2.axhline(y=y_mean, color='r', linestyle='--', label=f'平均时间差: {y_mean:.2f} 小时')

    ma_window = 3
    ma = grouped['time_diff_reverse'].rolling(window=ma_window, min_periods=1).mean()
    ax2.plot(grouped['first_stage_left'], ma, linestyle='-', color='magenta', linewidth=2,
             label=f'MA({ma_window})')

    ax2.legend()
    plt.tight_layout(pad=3)

    if output_path:
        plt.savefig(output_path)

    buffer = io.BytesIO()
    plt.savefig(buffer, format="png")
    binary = buffer.getvalue()
    buffer.close()
    plt.close()

    return binary


def get_artset() -> bytes:
    """主入口函数"""
    df = load_data()
    return plot_artset(df)


if __name__ == "__main__":
    get_artset()
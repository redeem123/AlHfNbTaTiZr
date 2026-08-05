#!/usr/bin/env python3
"""Style + helpers dùng chung cho toàn bộ hình của bài báo UVNS.

Mục tiêu: hình đạt chuẩn tạp chí (Wear / IJMS / Appl. Surf. Sci. / Tribol. Int.)
— cỡ cột cố định, font 7–8 pt đồng nhất, nhãn panel ngoài trục, xuất vector.

Cách dùng:

    from paperstyle import (apply_style, figure, panel_label, smooth,
                            phase_bands, scalebar, crop_white, COLORS)

    apply_style()
    fig, axs = figure(ncols=2, nrows=1, width="double", height=2.8)
    ...
    panel_label(axs[0], "a")
    fig.savefig("fig03.pdf")
"""
from __future__ import annotations

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np

# ---------------------------------------------------------------------------
# Bảng màu mù-màu-an toàn (Wong / seaborn colorblind). Tối đa 4 màu / panel.
# ---------------------------------------------------------------------------
COLORS = {
    "blue":   "#0173B2",
    "orange": "#DE8F05",
    "green":  "#029E73",
    "purple": "#CC78BC",
    "red":    "#D55E00",
    "grey":   "#949494",
    "black":  "#111111",
}

# Màu CNA chuẩn OVITO — dùng cho legend của panel nguyên tử
CNA_COLORS = {
    "Other": "#FFFFFF",
    "FCC":   "#40C040",
    "HCP":   "#F03030",
    "BCC":   "#3050F0",
    "ICO":   "#F0F040",
}

# Chiều rộng cột chuẩn (inch)
WIDTH = {"single": 3.50, "onehalf": 5.20, "double": 7.20}


def apply_style() -> None:
    """Áp style cho toàn bộ phiên matplotlib. Gọi 1 lần ở đầu script."""
    plt.rcParams.update({
        # --- font -----------------------------------------------------
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 8,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "mathtext.fontset": "dejavusans",
        # --- trục -----------------------------------------------------
        "axes.linewidth": 0.7,
        "axes.spines.top": True,
        "axes.spines.right": True,
        "axes.grid": False,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.top": True,
        "ytick.right": True,
        "xtick.major.width": 0.7,
        "ytick.major.width": 0.7,
        "xtick.minor.width": 0.5,
        "ytick.minor.width": 0.5,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "xtick.minor.size": 1.6,
        "ytick.minor.size": 1.6,
        "xtick.minor.visible": True,
        "ytick.minor.visible": True,
        # --- đường ----------------------------------------------------
        "lines.linewidth": 1.2,
        "lines.markersize": 3.0,
        # --- legend ---------------------------------------------------
        "legend.frameon": False,
        "legend.handlelength": 1.6,
        "legend.labelspacing": 0.3,
        "legend.borderaxespad": 0.4,
        # --- xuất file ------------------------------------------------
        "figure.dpi": 150,
        "savefig.dpi": 600,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        "savefig.transparent": False,
        "pdf.fonttype": 42,     # font nhúng dạng TrueType -> editable trong AI
        "ps.fonttype": 42,
    })


def figure(nrows: int = 1, ncols: int = 1, width: str | float = "single",
           height: float | None = None, **kwargs):
    """Tạo figure với chiều rộng cột chuẩn và constrained_layout."""
    w = WIDTH.get(width, width) if isinstance(width, str) else float(width)
    h = height if height is not None else 0.75 * w * nrows
    return plt.subplots(nrows, ncols, figsize=(w, h),
                        layout="constrained", **kwargs)


def panel_label(ax, letter: str, dx: float = -0.16, dy: float = 1.04,
                size: float = 9.0) -> None:
    """Nhãn panel (a)/(b)/... đặt NGOÀI góc trên-trái của trục."""
    ax.text(dx, dy, f"({letter})", transform=ax.transAxes,
            fontsize=size, fontweight="bold", va="bottom", ha="left")


# ---------------------------------------------------------------------------
# Làm mượt tín hiệu lực / nhiệt độ
# ---------------------------------------------------------------------------
def smooth(y: np.ndarray, window: int = 51, poly: int = 3) -> np.ndarray:
    """Savitzky-Golay; tự thu nhỏ cửa sổ nếu chuỗi ngắn."""
    from scipy.signal import savgol_filter
    n = len(y)
    if n < 5:
        return np.asarray(y, dtype=float)
    w = min(window, n if n % 2 else n - 1)
    if w % 2 == 0:
        w -= 1
    if w <= poly:
        return np.asarray(y, dtype=float)
    return savgol_filter(np.asarray(y, dtype=float), w, poly)


def raw_and_smooth(ax, x, y, color: str, label: str | None = None,
                   window: int = 51, alpha_raw: float = 0.25, lw: float = 1.3):
    """Chuẩn de-facto cho hình lực: raw mờ + đường mượt đè lên."""
    ax.plot(x, y, color=color, lw=0.6, alpha=alpha_raw, zorder=1)
    ax.plot(x, smooth(y, window), color=color, lw=lw, label=label, zorder=3)


def phase_bands(ax, phases: dict[str, tuple[float, float]],
                colors=("#F2F2F2", "#FFFFFF", "#F2F2F2"), label_y: float = 0.96):
    """Tô nền phân pha indent / scratch / unload + nhãn ở trên."""
    for (name, (t0, t1)), c in zip(phases.items(), colors):
        ax.axvspan(t0, t1, color=c, lw=0, zorder=0)
        ax.text(0.5 * (t0 + t1), label_y, name, transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=6.5, color="#555555")


# ---------------------------------------------------------------------------
# Panel nguyên tử (ảnh OVITO)
# ---------------------------------------------------------------------------
def crop_white(path: Path, tol: int = 250) -> np.ndarray:
    """Cắt viền trắng của ảnh render OVITO trước khi imshow.

    Ảnh Tachyon thường có 40–60% diện tích là nền trắng; không cắt thì panel
    nguyên tử trông nhỏ xíu và lệch tâm (lỗi của figure hiện tại).
    """
    img = plt.imread(path)
    if img.ndim == 3:
        lum = img[..., :3].mean(axis=2)
    else:
        lum = img
    if lum.max() <= 1.0:
        lum = lum * 255.0
    mask = lum < tol
    if not mask.any():
        return img
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    pad = 4
    r0, r1 = max(rows[0] - pad, 0), min(rows[-1] + pad + 1, img.shape[0])
    c0, c1 = max(cols[0] - pad, 0), min(cols[-1] + pad + 1, img.shape[1])
    return img[r0:r1, c0:c1]


def show_render(ax, path: Path, crop: bool = True):
    """Đặt ảnh OVITO vào một axes: tắt trục, giữ tỉ lệ, cắt viền trắng."""
    img = crop_white(Path(path)) if crop else plt.imread(path)
    ax.imshow(img, interpolation="none", aspect="equal")
    ax.set_axis_off()
    return img


def scalebar(ax, img_shape, length_px: float, label: str,
             loc=(0.06, 0.08), color: str = "black", lw: float = 2.2):
    """Thanh tỉ lệ cho panel nguyên tử. `length_px` = số pixel ứng với `label`."""
    h, w = img_shape[0], img_shape[1]
    x0 = loc[0] * w
    y0 = (1 - loc[1]) * h
    ax.plot([x0, x0 + length_px], [y0, y0], color=color, lw=lw,
            solid_capstyle="butt", clip_on=False)
    ax.text(x0 + length_px / 2, y0 - 0.018 * h, label, color=color,
            ha="center", va="bottom", fontsize=7)


def scratch_arrow(ax, img_shape, loc=(0.70, 0.90), length=0.20,
                  label="scratch", color="black"):
    """Mũi tên chỉ chiều cào."""
    h, w = img_shape[0], img_shape[1]
    x0, y0 = loc[0] * w, (1 - loc[1]) * h
    ax.annotate("", xy=(x0 + length * w, y0), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", color=color, lw=1.4))
    ax.text(x0 + 0.5 * length * w, y0 - 0.02 * h, label, color=color,
            ha="center", va="bottom", fontsize=7)


# ---------------------------------------------------------------------------
# Colorbar gọn, nằm trong panel
# ---------------------------------------------------------------------------
def inset_colorbar(ax, mappable, label: str,
                   rect=(0.03, 0.06, 0.30, 0.035), orientation="horizontal"):
    cax = ax.inset_axes(rect)
    cb = ax.figure.colorbar(mappable, cax=cax, orientation=orientation)
    cb.set_label(label, fontsize=6.5, labelpad=1.5)
    cb.ax.tick_params(labelsize=6, length=2, width=0.6)
    cb.outline.set_linewidth(0.5)
    return cb


# ---------------------------------------------------------------------------
# Ký hiệu đơn vị — dùng Å trực tiếp (Arial/DejaVu đều có glyph này).
# KHÔNG dùng r"\AA" khi usetex=False: nó in ra literal "\AA".
# ---------------------------------------------------------------------------
ANG = "Å"
LBL = {
    "x":     f"$x$ ({ANG})",
    "y":     f"$y$ ({ANG})",
    "z":     f"$z$ ({ANG})",
    "t":     "Time (ps)",
    "Ft":    r"$F_{\mathrm{t}}$ (nN)",
    "Fn":    r"$F_{\mathrm{n}}$ (nN)",
    "mu":    r"$\mu_{\mathrm{app}}$",
    "T":     "Temperature (K)",
    "dz":    f"$\\Delta z$ ({ANG})",
    "rho":   r"$\rho_{\mathrm{disl}}$ ($10^{16}\,\mathrm{m^{-2}}$)",
    "dE":    r"$\Delta E_{\mathrm{pot}}$ (meV/atom)",
}

EV_A_TO_NN = 1.602176634   # 1 eV/Å = 1.602176634 nN


if __name__ == "__main__":
    apply_style()
    fig, ax = figure(width="single", height=2.4)
    t = np.linspace(0, 100, 2000)
    y = 30 + 8 * np.sin(t / 4) + np.random.default_rng(0).normal(0, 3, t.size)
    phase_bands(ax, {"indent": (0, 20), "scratch": (20, 80), "unload": (80, 100)})
    raw_and_smooth(ax, t, y, COLORS["blue"], label=LBL["Fn"], window=101)
    ax.set_xlabel(LBL["t"])
    ax.set_ylabel(LBL["Fn"])
    ax.set_xlim(0, 100)
    ax.legend(loc="lower right")
    panel_label(ax, "a")
    out = Path(__file__).with_name("paperstyle_demo.pdf")
    fig.savefig(out)
    print(f"demo -> {out}")

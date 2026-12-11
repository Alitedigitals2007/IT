import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.widgets import Slider, RadioButtons, TextBox, Button


class LaymanRayTracer:
    def __init__(self, element_type="lens", focal_length=5.0, d_o=9.0, h_o=2.0):
        self.element_type = element_type
        self.f = float(focal_length)
        self.d_o = float(d_o)
        self.h_o = float(h_o)
        self.report_visible = True
        self.user_note = "Type your own observation here, then press Enter..."

    def solve(self):
        x_o = -abs(self.d_o)
        if np.isclose(self.d_o, self.f, atol=0.05):
            return {
                "x_o": x_o,
                "x_i": np.inf,
                "d_i": np.inf,
                "h_i": np.inf,
                "M": np.inf,
                "is_real": None,
                "is_upright": None,
                "headline": "NO IMAGE — Rays exit parallel (at infinity)",
                "short_note": "Object sits right on the focus point (F), so rays stay parallel.",
                "real_world": "Flashlights, spotlights, and car headlights.",
            }

        d_i = (self.f * self.d_o) / (self.d_o - self.f)
        M = -d_i / self.d_o
        h_i = M * self.h_o
        x_i = d_i if self.element_type == "lens" else -d_i

        is_real = d_i > 0
        is_upright = M > 0
        size_word = (
            "LARGER"
            if abs(M) > 1.05
            else ("SMALLER" if abs(M) < 0.95 else "SAME SIZE")
        )

        if self.element_type == "lens":
            if self.f > 0:
                real_world = (
                    "Magnifying glass or reading glasses."
                    if not is_real
                    else "Projector, camera lens, or human eye."
                )
            else:
                real_world = "Glasses for nearsightedness or a door peephole."
        else:
            if self.f > 0:
                real_world = (
                    "Makeup or shaving mirror."
                    if not is_real
                    else "Satellite dish or focusing mirror."
                )
            else:
                real_world = "Car side-view mirror or store corner mirror."

        headline = (
            f"{'REAL' if is_real else 'VIRTUAL'}  •  "
            f"{'UPRIGHT' if is_upright else 'UPSIDE DOWN'}  •  "
            f"{size_word} ({abs(M):.2f}x)"
        )
        short_note = (
            f"Image at {abs(d_i):.1f} cm "
            f"({'right' if x_i > 0 else 'left'}), height {abs(h_i):.1f} cm."
        )

        return {
            "x_o": x_o,
            "x_i": x_i,
            "d_i": d_i,
            "h_i": h_i,
            "M": M,
            "is_real": is_real,
            "is_upright": is_upright,
            "headline": headline,
            "short_note": short_note,
            "real_world": real_world,
        }

    def build_full_report(self):
        res = self.solve()
        if self.element_type == "lens":
            elem_name = "Converging Lens (Convex)" if self.f > 0 else "Diverging Lens (Concave)"
        else:
            elem_name = "Concave Mirror" if self.f > 0 else "Convex Mirror"

        lines = [
            "OPTICAL REPORT",
            "──────────────────────────────",
            f"Element : {elem_name}",
            f"Inputs  : f = {self.f:.2f} cm | d_o = {self.d_o:.2f} cm | h_o = {self.h_o:.2f} cm",
            "",
        ]

        if not np.isfinite(res["d_i"]):
            lines.extend(
                [
                    "Outcome : No focused image (parallel rays)",
                    "Why     : Object is right at the focal distance.",
                    f"Example : {res['real_world']}",
                ]
            )
            return "\n".join(lines)

        side_txt = (
            "far side (right)"
            if (self.element_type == "lens" and res["is_real"])
            else (
                "same side (left)"
                if self.element_type == "lens"
                else ("in front (left)" if res["is_real"] else "behind mirror (right)")
            )
        )
        type_why = (
            "Real: light rays truly meet here (can hit a screen)."
            if res["is_real"]
            else "Virtual: rays spread; dashed lines show apparent spot."
        )
        orient_why = (
            "Upright: points the same way as the object."
            if res["is_upright"]
            else "Upside down: flipped vertically relative to object."
        )

        lines.extend(
            [
                f"Summary : {res['headline']}",
                f"Image   : d_i = {res['d_i']:.2f} cm ({side_txt})",
                f"Size    : h_i = {res['h_i']:.2f} cm | M = {res['M']:.2f}x",
                "",
                "Plain-English Breakdown",
                "──────────────────────────────",
                f"• {type_why}",
                f"• {orient_why}",
                f"• Real life: {res['real_world']}",
            ]
        )
        return "\n".join(lines)

    def build_export_text(self):
        report_part = (
            self.build_full_report()
            if self.report_visible
            else "(Report was removed/hidden when saved.)"
        )
        return f"{report_part}\n\nMY NOTES\n──────────────────────────────\n{self.user_note}\n"

    @staticmethod
    def _draw_ray(ax, x0, y0, x1, y1, color, ls="-", lw=1.9, arrow=True):
        line, = ax.plot([x0, x1], [y0, y1], color=color, ls=ls, lw=lw)
        if arrow and not (np.isclose(x0, x1) and np.isclose(y0, y1)):
            mx, my = 0.56 * (x0 + x1), 0.56 * (y0 + y1)
            dx, dy = (x1 - x0) * 0.02, (y1 - y0) * 0.02
            ax.annotate(
                "",
                xy=(mx + dx, my + dy),
                xytext=(mx - dx, my - dy),
                arrowprops=dict(arrowstyle="->", color=color, lw=lw, mutation_scale=13),
            )
        return line

    def draw(self, ax, quick_note_text):
        ax.clear()
        res = self.solve()
        x_o, x_i, d_i, h_i = res["x_o"], res["x_i"], res["d_i"], res["h_i"]

        finite_xi = abs(x_i) if np.isfinite(x_i) else 12.0
        max_x = max(abs(x_o), min(finite_xi, 24.0), abs(self.f) * 2.4, 10.0) * 1.18
        finite_hi = abs(h_i) if np.isfinite(h_i) else abs(self.h_o) * 2.0
        max_h = max(abs(self.h_o), min(finite_hi, 10.0), 3.5) * 1.30

        ax.set_facecolor("#fcfcfd")
        ax.axhline(0, color="#1f2937", lw=1.15, zorder=1)
        ax.axvline(0, color="#9ca3af", lw=0.9, ls=":", zorder=1)

        H = max_h * 0.70
        if self.element_type == "lens":
            if self.f >= 0:
                ax.add_patch(
                    patches.Ellipse(
                        (0, 0),
                        width=0.65,
                        height=2 * H,
                        facecolor="#bfdbfe",
                        edgecolor="#1e3a8a",
                        alpha=0.72,
                        lw=2.2,
                        zorder=2,
                    )
                )
                elem_tag = "Converging Lens (Focuses inward)"
            else:
                y = np.linspace(-H, H, 100)
                xr = 0.14 + 0.26 * (y / H) ** 2
                ax.fill_betweenx(
                    y, -xr, xr, facecolor="#bfdbfe", edgecolor="#1e3a8a", alpha=0.72, lw=2.2, zorder=2
                )
                elem_tag = "Diverging Lens (Spreads outward)"
            focal_markers = [(-self.f, "F"), (self.f, "F'")]
        else:
            y = np.linspace(-H, H, 150)
            sag = (y ** 2) / (4 * self.f)
            ax.plot(-sag, y, color="#1e3a8a", lw=3.2, zorder=3)
            for yh in np.linspace(-H * 0.9, H * 0.9, 14):
                xh = -(yh ** 2) / (4 * self.f)
                ax.plot([xh, xh + 0.28], [yh, yh + 0.22], color="#64748b", lw=1.1, zorder=2)
            elem_tag = "Concave Mirror (Curves inward)" if self.f >= 0 else "Convex Mirror (Curves outward)"
            focal_markers = [(-self.f, "F"), (-2 * self.f, "2F")]

        ax.text(
            0,
            H + max_h * 0.04,
            elem_tag,
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
            color="#1e3a8a",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#eff6ff", edgecolor="#93c5fd"),
        )

        for fx, lbl in focal_markers:
            ax.plot(fx, 0, "ko", markersize=5.5, zorder=4)
            ax.text(
                fx,
                -max_h * 0.065,
                f"{lbl}\n({fx:.1f})",
                ha="center",
                va="top",
                fontsize=8.2,
                fontweight="bold",
                color="#111827",
            )

        # Object arrow
        ax.annotate(
            "",
            xy=(x_o, self.h_o),
            xytext=(x_o, 0),
            arrowprops=dict(arrowstyle="->", color="#dc2626", lw=2.8),
            zorder=5,
        )
        ax.text(
            x_o,
            self.h_o + (max_h * 0.04 if self.h_o >= 0 else -max_h * 0.11),
            f"Object\n({self.d_o:.1f} cm)",
            color="#dc2626",
            ha="center",
            fontweight="bold",
            fontsize=8.8,
        )

        legend_handles = []
        if np.isfinite(x_i):
            is_virtual = d_i < 0
            img_color = "#0284c7" if is_virtual else "#059669"
            ax.annotate(
                "",
                xy=(x_i, h_i),
                xytext=(x_i, 0),
                arrowprops=dict(
                    arrowstyle="->", color=img_color, lw=2.8, ls="--" if is_virtual else "-"
                ),
                zorder=5,
            )
            ax.text(
                x_i,
                h_i + (max_h * 0.04 if h_i >= 0 else -max_h * 0.11),
                f"{'Virtual' if is_virtual else 'Real'} Image\n({abs(d_i):.1f} cm)",
                color=img_color,
                ha="center",
                fontweight="bold",
                fontsize=8.8,
            )

            out_dir = 1.0 if self.element_type == "lens" else -1.0
            x_end = out_dir * max_x

            # 1. Level ray
            self._draw_ray(ax, x_o, self.h_o, 0, self.h_o, "#ef4444", ls="-", arrow=True)
            slope1 = (h_i - self.h_o) / (x_i - 0)
            h1 = self._draw_ray(
                ax, 0, self.h_o, x_end, self.h_o + slope1 * x_end, "#ef4444", ls="-", arrow=True
            )
            legend_handles.append((h1, "1. Level Ray (straight across, bends)"))
            if is_virtual:
                self._draw_ray(ax, 0, self.h_o, x_i, h_i, "#ef4444", ls="--", lw=1.35, arrow=False)

            # 2. Center ray
            self._draw_ray(ax, x_o, self.h_o, 0, 0, "#16a34a", ls="-", arrow=True)
            slope2 = h_i / x_i
            h2 = self._draw_ray(ax, 0, 0, x_end, slope2 * x_end, "#16a34a", ls="-", arrow=True)
            legend_handles.append((h2, "2. Center Ray (through center)"))
            if is_virtual:
                self._draw_ray(ax, 0, 0, x_i, h_i, "#16a34a", ls="--", lw=1.35, arrow=False)

            # 3. Focus ray
            self._draw_ray(ax, x_o, self.h_o, 0, h_i, "#7c3aed", ls="-", arrow=True)
            h3 = self._draw_ray(ax, 0, h_i, x_end, h_i, "#7c3aed", ls="-", arrow=True)
            legend_handles.append((h3, "3. Focus Ray (via focus, then level)"))
            if is_virtual:
                self._draw_ray(ax, 0, h_i, x_i, h_i, "#7c3aed", ls="--", lw=1.35, arrow=False)
                dash_proxy, = ax.plot([], [], color="#374151", ls="--", lw=1.5)
                legend_handles.append((dash_proxy, "Dashed = Virtual backward line"))

        if legend_handles:
            ax.legend(
                [h for h, _ in legend_handles],
                [lbl for _, lbl in legend_handles],
                loc="upper left",
                fontsize=8.0,
                framealpha=0.94,
                edgecolor="#d1d5db",
            )

        ax.set_xlim(-max_x, max_x)
        ax.set_ylim(-max_h, max_h)
        ax.grid(True, linestyle=":", alpha=0.5, color="#cbd5e1")
        ax.set_xlabel("Distance along light path (cm)", fontsize=9)
        ax.set_ylabel("Height (cm)", fontsize=9)
        ax.set_title(res["headline"], fontsize=10.5, fontweight="bold", pad=10, color="#111827")

        quick_note_text.set_text(f"QUICK SUMMARY:  {res['short_note']}   •   Real-world use: {res['real_world']}")
        ax.figure.canvas.draw_idle()


if __name__ == "__main__":
    tracer = LaymanRayTracer(element_type="lens", focal_length=5.0, d_o=9.0, h_o=2.0)

    fig = plt.figure(figsize=(15, 8.6), facecolor="#f8fafc")
    fig.canvas.manager.set_window_title("Lens & Mirror Ray-Tracing Simulator")

    # Main diagram
    ax = fig.add_axes([0.17, 0.29, 0.46, 0.62])

    # Quick summary strip under diagram
    quick_note = fig.text(
        0.17,
        0.215,
        "",
        fontsize=8.6,
        color="#0f172a",
        bbox=dict(boxstyle="round,pad=0.45", facecolor="#e0f2fe", edgecolor="#7dd3fc"),
    )

    # Right column: Report card + User Notes box + Action buttons
    report_ax = fig.add_axes([0.66, 0.43, 0.315, 0.48])
    report_ax.set_xticks([])
    report_ax.set_yticks([])
    report_ax.set_facecolor("#ffffff")
    for spine in report_ax.spines.values():
        spine.set_edgecolor("#cbd5e1")
        spine.set_linewidth(1.4)

    report_text = report_ax.text(
        0.04,
        0.95,
        tracer.build_full_report(),
        va="top",
        ha="left",
        fontsize=8.7,
        color="#1e293b",
        linespacing=1.35,
    )

    fig.text(0.66, 0.395, "Your Notes (click & type, press Enter):", fontsize=8.5, fontweight="bold", color="#334155")
    ax_note_box = fig.add_axes([0.66, 0.30, 0.315, 0.085])
    txt_note = TextBox(ax_note_box, "", initial=tracer.user_note, color="#fffbeb", hovercolor="#fef3c7")
    txt_note.label.set_visible(False)

    ax_btn_gen = fig.add_axes([0.66, 0.225, 0.10, 0.055])
    ax_btn_rem = fig.add_axes([0.7675, 0.225, 0.10, 0.055])
    ax_btn_sav = fig.add_axes([0.875, 0.225, 0.10, 0.055])

    btn_generate = Button(ax_btn_gen, "Generate\nReport", color="#dcfce7", hovercolor="#bbf7d0")
    btn_remove = Button(ax_btn_rem, "Remove\nReport", color="#fee2e2", hovercolor="#fecaca")
    btn_save = Button(ax_btn_sav, "Save\n.txt", color="#e0e7ff", hovercolor="#c7d2fe")

    # Left panel: Mode + Direct numeric inputs
    fig.text(0.02, 0.885, "Optical Type", fontsize=8.8, fontweight="bold", color="#1e293b")
    ax_mode = fig.add_axes([0.02, 0.73, 0.115, 0.14])
    r_mode = RadioButtons(ax_mode, ("lens", "mirror"))

    fig.text(0.02, 0.68, "Direct Input\n(Press Enter)", fontsize=8.8, fontweight="bold", color="#1e293b")

    fig.text(0.02, 0.625, "Object d_o (cm)", fontsize=8.0, color="#475569")
    ax_txt_do = fig.add_axes([0.02, 0.575, 0.115, 0.042])
    txt_do = TextBox(ax_txt_do, "", initial=f"{tracer.d_o:.1f}", color="#ffffff", hovercolor="#f1f5f9")
    txt_do.label.set_visible(False)

    fig.text(0.02, 0.525, "Focal f (cm)", fontsize=8.0, color="#475569")
    ax_txt_f = fig.add_axes([0.02, 0.475, 0.115, 0.042])
    txt_f = TextBox(ax_txt_f, "", initial=f"{tracer.f:.1f}", color="#ffffff", hovercolor="#f1f5f9")
    txt_f.label.set_visible(False)

    fig.text(0.02, 0.425, "Height h_o (cm)", fontsize=8.0, color="#475569")
    ax_txt_ho = fig.add_axes([0.02, 0.375, 0.115, 0.042])
    txt_ho = TextBox(ax_txt_ho, "", initial=f"{tracer.h_o:.1f}", color="#ffffff", hovercolor="#f1f5f9")
    txt_ho.label.set_visible(False)

    # Bottom sliders
    ax_s_do = fig.add_axes([0.23, 0.11, 0.40, 0.032])
    ax_s_f = fig.add_axes([0.23, 0.055, 0.40, 0.032])

    s_do = Slider(ax_s_do, "Object d_o (cm)  ", 1.0, 25.0, valinit=tracer.d_o, color="#60a5fa")
    s_f = Slider(ax_s_f, "Focal f (cm)     ", -15.0, 15.0, valinit=tracer.f, color="#34d399")

    _syncing = False

    def refresh_all():
        tracer.draw(ax, quick_note)
        if tracer.report_visible:
            report_text.set_text(tracer.build_full_report())
        fig.canvas.draw_idle()

    def on_slider_change(_=None):
        global _syncing
        if _syncing:
            return
        _syncing = True
        tracer.d_o = s_do.val
        tracer.f = s_f.val if not np.isclose(s_f.val, 0.0, atol=0.15) else 0.2
        txt_do.set_val(f"{tracer.d_o:.2f}")
        txt_f.set_val(f"{tracer.f:.2f}")
        _syncing = False
        refresh_all()

    def on_text_submit(_=None):
        global _syncing
        if _syncing:
            return
        _syncing = True
        try:
            new_do = max(0.5, float(txt_do.text))
            new_f = float(txt_f.text)
            if np.isclose(new_f, 0.0, atol=0.1):
                new_f = 0.2
            new_ho = float(txt_ho.text)
            if np.isclose(new_ho, 0.0, atol=0.05):
                new_ho = 1.0

            tracer.d_o = new_do
            tracer.f = new_f
            tracer.h_o = new_ho

            s_do.set_val(np.clip(new_do, s_do.valmin, s_do.valmax))
            s_f.set_val(np.clip(new_f, s_f.valmin, s_f.valmax))
        except ValueError:
            txt_do.set_val(f"{tracer.d_o:.2f}")
            txt_f.set_val(f"{tracer.f:.2f}")
            txt_ho.set_val(f"{tracer.h_o:.2f}")
        _syncing = False
        refresh_all()

    def on_note_submit(text):
        tracer.user_note = text
        fig.canvas.draw_idle()

    def on_mode_change(_=None):
        tracer.element_type = r_mode.value_selected
        refresh_all()

    def on_generate(_):
        tracer.report_visible = True
        report_text.set_text(tracer.build_full_report())
        fig.canvas.draw_idle()

    def on_remove(_):
        tracer.report_visible = False
        report_text.set_text(
            "REPORT REMOVED\n──────────────────────────────\n"
            "Click 'Generate Report' to show the\n"
            "full breakdown again."
        )
        fig.canvas.draw_idle()

    def on_save(_):
        tracer.user_note = txt_note.text
        full_txt = tracer.build_export_text()
        with open("optical_report.txt", "w", encoding="utf-8") as f_out:
            f_out.write(full_txt)
        if tracer.report_visible:
            report_text.set_text(tracer.build_full_report() + "\n\n[Saved report + notes to optical_report.txt]")
        else:
            report_text.set_text("Saved your notes to optical_report.txt.")
        fig.canvas.draw_idle()

    s_do.on_changed(on_slider_change)
    s_f.on_changed(on_slider_change)
    txt_do.on_submit(on_text_submit)
    txt_f.on_submit(on_text_submit)
    txt_ho.on_submit(on_text_submit)
    txt_note.on_submit(on_note_submit)
    r_mode.on_clicked(on_mode_change)
    btn_generate.on_clicked(on_generate)
    btn_remove.on_clicked(on_remove)
    btn_save.on_clicked(on_save)

    refresh_all()
    plt.show()
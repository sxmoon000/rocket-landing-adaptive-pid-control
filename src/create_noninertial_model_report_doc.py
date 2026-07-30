from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
PREFIX = "rocket_landing_drymass30000_dryden_fueldown1500_noninertial"
OUT_DOCX = ROOT / "rocket_landing_fueldown1500_noninertial_model_report.docx"
DOC_FONT = "Songti SC"


CASE_LABELS = {
    1: "原始标准工况：300 kg燃料、300 kN推力、无风、执行机构旁路、自适应PID",
    2: "原始复杂工况：300 kg燃料、300 kN推力、有风、执行机构动态、自适应PID",
    3: "传统PID无风工况：15000 kg燃料、900 kN推力、执行机构动态",
    4: "传统PID有风工况：15000 kg燃料、900 kN推力、执行机构动态",
    5: "自适应PID无风工况：15300 kg燃料、900 kN推力、执行机构动态",
    6: "自适应PID有风工况：15300 kg燃料、950 kN推力、执行机构动态",
}

CASE_FIG_TITLES = {
    1: "Original nominal, 300 kg fuel, no wind",
    2: "Original disturbed, 300 kg fuel, wind",
    3: "Fixed PID, no wind",
    4: "Fixed PID, wind disturbance",
    5: "Adaptive PID, no wind",
    6: "Adaptive PID, wind disturbance",
}


def case_label(case_id):
    return CASE_LABELS.get(int(case_id), f"Case {case_id}")


def case_fig_title(case_id):
    return CASE_FIG_TITLES.get(int(case_id), f"Case {case_id}")


def font_path(bold=False):
    candidates = [
        "/System/Library/Fonts/Supplemental/Songti.ttc",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold else "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    return None


def pil_font(size, bold=False):
    path = font_path(bold)
    if path:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


FONT_TITLE = pil_font(28, True)
FONT_SUB = pil_font(17, True)
FONT = pil_font(13)
FONT_SMALL = pil_font(11)


def read_csv(name):
    return np.loadtxt(ROOT / name, delimiter=",")


def line_points(x, y, box, xlim, ylim):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    finite = np.isfinite(x) & np.isfinite(y)
    x, y = x[finite], y[finite]
    if len(x) > 1300:
        idx = np.linspace(0, len(x) - 1, 1300).astype(int)
        x, y = x[idx], y[idx]
    x0, y0, x1, y1 = box
    px = x0 + (x - xlim[0]) / max(xlim[1] - xlim[0], 1e-9) * (x1 - x0)
    py = y1 - (y - ylim[0]) / max(ylim[1] - ylim[0], 1e-9) * (y1 - y0)
    return [tuple(p) for p in np.column_stack([px, py])]


def nice(values, pad=0.08, floor=None):
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        return (-1, 1)
    lo, hi = float(arr.min()), float(arr.max())
    if floor is not None:
        lo = min(lo, floor)
    if abs(hi - lo) < 1e-9:
        d = max(abs(hi), 1) * 0.1
        return lo - d, hi + d
    d = (hi - lo) * pad
    return lo - d, hi + d


def draw_panel(draw, box, title):
    x0, y0, x1, y1 = box
    draw.rectangle(box, outline=(90, 90, 90), width=1)
    for i in range(1, 4):
        gx = int(x0 + (x1 - x0) * i / 4)
        gy = int(y0 + (y1 - y0) * i / 4)
        draw.line([(gx, y0), (gx, y1)], fill=(226, 226, 226), width=1)
        draw.line([(x0, gy), (x1, gy)], fill=(226, 226, 226), width=1)
    draw.text((x0, y0 - 24), title, font=FONT_SUB, fill=(20, 20, 20))


def draw_series(draw, box, x, y, color, xlim, ylim, width=2):
    pts = line_points(x, y, box, xlim, ylim)
    if len(pts) > 1:
        draw.line(pts, fill=color, width=width)


def panel_grid():
    W, H = 1600, 1040
    left, top = 70, 120
    gapx, gapy = 42, 62
    pw = (W - 2 * left - 2 * gapx) // 3
    ph = (H - top - 70 - gapy) // 2
    boxes = []
    for r in range(2):
        for c in range(3):
            x0 = left + c * (pw + gapx)
            y0 = top + r * (ph + gapy)
            boxes.append((x0, y0, x0 + pw, y0 + ph))
    return W, H, boxes


def legend(draw, box, items):
    x, y = box[0] + 8, box[1] + 8
    for label, color in items:
        draw.line([(x, y + 7), (x + 28, y + 7)], fill=color, width=3)
        draw.text((x + 34, y), label, font=FONT_SMALL, fill=(30, 30, 30))
        y += 18


def make_case_figure(case_id, row):
    state = read_csv(f"{PREFIX}_case{case_id}_state.csv")
    ctrl = read_csv(f"{PREFIX}_case{case_id}_ctrl.csv")
    prop = read_csv(f"{PREFIX}_case{case_id}_propulsion.csv")
    t = state[:, 0]
    x, y, h = state[:, 1], state[:, 2], state[:, 3]
    vx, vy, vz = state[:, 4], state[:, 5], state[:, 6]
    pitch = state[:, 8] * 180 / np.pi
    href = np.interp(t, ctrl[:, 0], ctrl[:, 1])
    pitch_ref = np.interp(t, ctrl[:, 0], ctrl[:, 5] * 180 / np.pi)
    xy_err = np.hypot(x, y)
    pitch_err = pitch - pitch_ref

    W, H, boxes = panel_grid()
    img = Image.new("RGB", (W, H), "white")
    draw = ImageDraw.Draw(img)
    draw.text((70, 32), f"Case {case_id}: {case_fig_title(case_id)}", font=FONT_TITLE, fill=(15, 15, 15))
    draw.text(
        (70, 70),
        f"final vz={row.final_vz_mps:.2f} m/s, xy={row.xy_error_m:.2f} m, "
        f"overshoot={row.pitch_tracking_overshoot_pct:.2f}%, settle={row.pitch_tracking_settle_time_s:.2f}s, "
        f"fuel left={row.fuel_remaining_kg:.1f} kg, pass_all={bool(row.pass_all)}",
        font=FONT,
        fill=(80, 80, 80),
    )

    xlim = (0, max(t))

    box = boxes[0]
    draw_panel(draw, box, "3D trajectory projection")
    xp = x / 1000 + 0.25 * y / 1000
    hp = h / 1000 - 0.12 * y / 1000
    draw_series(draw, box, xp, hp, (35, 105, 180), nice(xp), nice(hp, floor=0), 3)
    legend(draw, box, [("projected trajectory", (35, 105, 180))])

    box = boxes[1]
    draw_panel(draw, box, "Altitude tracking")
    ylim = nice(np.r_[h, href], floor=0)
    draw_series(draw, box, t, h, (35, 105, 180), xlim, ylim, 2)
    draw_series(draw, box, t, href, (225, 125, 35), xlim, ylim, 2)
    legend(draw, box, [("h", (35, 105, 180)), ("h ref", (225, 125, 35))])

    box = boxes[2]
    draw_panel(draw, box, "Velocity response")
    ylim = nice(np.r_[vx, vy, vz])
    draw_series(draw, box, t, vx, (35, 105, 180), xlim, ylim, 2)
    draw_series(draw, box, t, vy, (40, 150, 80), xlim, ylim, 2)
    draw_series(draw, box, t, vz, (205, 70, 55), xlim, ylim, 2)
    legend(draw, box, [("vx", (35, 105, 180)), ("vy", (40, 150, 80)), ("vz", (205, 70, 55))])

    box = boxes[3]
    draw_panel(draw, box, "Attitude tracking")
    ylim = nice(np.r_[pitch, pitch_ref])
    draw_series(draw, box, t, pitch, (35, 105, 180), xlim, ylim, 2)
    draw_series(draw, box, t, pitch_ref, (225, 125, 35), xlim, ylim, 2)
    legend(draw, box, [("pitch", (35, 105, 180)), ("pitch ref", (225, 125, 35))])

    box = boxes[4]
    draw_panel(draw, box, "Engine and propellant")
    tt = prop[:, 0]
    thrust_norm = prop[:, 3] / max(row.Tmax_kN * 1000, 1)
    fuel_norm = prop[:, 5] / max(row.fuel_initial_kg, 1)
    draw_series(draw, box, tt, thrust_norm, (35, 105, 180), (0, max(tt)), (-0.05, 1.1), 2)
    draw_series(draw, box, tt, fuel_norm, (225, 125, 35), (0, max(tt)), (-0.05, 1.1), 2)
    legend(draw, box, [("T actual / Tmax", (35, 105, 180)), ("fuel / fuel0", (225, 125, 35))])

    box = boxes[5]
    draw_panel(draw, box, "Errors and landing metrics")
    xy_norm = xy_err / max(max(xy_err), 1)
    vz_norm = np.abs(vz) / max(max(np.abs(vz)), 1)
    pitch_norm = np.abs(pitch_err) / max(max(np.abs(pitch_err)), 1)
    draw_series(draw, box, t, xy_norm, (35, 105, 180), xlim, (-0.05, 1.05), 2)
    draw_series(draw, box, t, vz_norm, (205, 70, 55), xlim, (-0.05, 1.05), 2)
    draw_series(draw, box, t, pitch_norm, (40, 150, 80), xlim, (-0.05, 1.05), 2)
    legend(draw, box, [("xy norm", (35, 105, 180)), ("|vz| norm", (205, 70, 55)), ("pitch err norm", (40, 150, 80))])

    out = ROOT / f"{PREFIX}_case{case_id}_report.png"
    img.save(out)
    return out


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(str(text))
    run.font.name = DOC_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
    run.font.size = Pt(9.5)
    run.font.bold = bold
    p.paragraph_format.line_spacing = 1.15


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, bold=True)
        set_cell_shading(table.rows[0].cells[i], "D9EAF7")
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value)
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    if widths:
        for row in table.rows:
            for idx, width in enumerate(widths):
                row.cells[idx].width = Cm(width)
    doc.add_paragraph()
    return table


def set_doc_styles(doc):
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Cm(29.7)
    section.page_height = Cm(21.0)
    section.top_margin = Cm(1.5)
    section.bottom_margin = Cm(1.5)
    section.left_margin = Cm(1.5)
    section.right_margin = Cm(1.5)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = DOC_FONT
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(0, 0, 0)

    for style_name, size in [("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
        style = styles[style_name]
        style.font.name = DOC_FONT
        style._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)


def add_para(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(21)
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(6)
    run = p.add_run(text)
    run.font.name = DOC_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
    run.font.size = Pt(10.5)
    return p


def pass_text(row):
    passed = []
    failed = []
    metrics = [
        ("垂直速度", abs(row.final_vz_mps) < 2),
        ("位置误差", row.xy_error_m < 10),
        ("姿态超调", row.pitch_tracking_overshoot_pct < 15),
        ("稳定时间", row.pitch_tracking_settle_time_s < 30),
    ]
    for name, ok in metrics:
        (passed if ok else failed).append(name)
    return "通过：" + "、".join(passed) + "；未通过：" + ("、".join(failed) if failed else "无")


def build_doc():
    summary = pd.read_csv(ROOT / f"{PREFIX}_all_cases_summary.csv")
    figs = {int(row.case_id): make_case_figure(int(row.case_id), row) for row in summary.itertuples()}

    doc = Document()
    set_doc_styles(doc)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title.add_run("rocket_landing_fueldown1500_noninertial 模型说明与仿真结果分析")
    run.font.name = DOC_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
    run.font.size = Pt(18)
    run.font.bold = True

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("基于 dry mass = 30000 kg、TVC 最大摆角 30° 与旋转非惯性力修正的六自由度着陆仿真")
    r.font.name = DOC_FONT
    r._element.rPr.rFonts.set(qn("w:eastAsia"), DOC_FONT)
    r.font.size = Pt(10.5)

    doc.add_heading("1 模型概述", level=1)
    add_para(doc, "本模型以 rocket_landing_drymass30000_dryden_fueldown1500.slx 为基础重新建立短名可运行版本 rocket_landing_fueldown1500_noninertial.slx。模型保持原有六个功能模块：Data Input、Flight Controller、Propulsion System、Environment、Vehicle Dynamics 和 Visualization，同时在 Vehicle Dynamics 中加入地球自转引起的旋转非惯性力项。")
    add_para(doc, "模型主要用于比较原始燃料约束、传统 PID 与自适应 PID 在无风/有风、执行机构旁路/动态条件下的着陆性能。需要说明的是，本版本为了减少结果震荡，采用简化单轴 TVC/俯仰通道控制结构，因此姿态和垂直速度曲线较平稳，但横向/侧向落点精度受到结构限制。")

    doc.add_heading("2 初始条件与参数设置", level=1)
    add_para(doc, "全局初始状态与物理参数如下。坐标采用局部发射坐标系，水平 x 方向指向着陆目标方向，h 为高度正向向上。")
    add_table(doc, ["项目", "数值", "说明"], [
        ["干质量 dry_mass", "30000 kg", "作为猎鹰9一级干重的等效工程口径"],
        ["初始高度 h0", "10000 m", "末端返回段交接高度"],
        ["初始水平位置 x0", "15000 m", "相对目标点水平偏移"],
        ["初始横向位置 y0", "0 m", "初始无侧向偏移"],
        ["初始水平速度 vx0", "-300 m/s", "朝目标方向飞行"],
        ["初始侧向速度 vy0", "0 m/s", "初始无侧滑速度"],
        ["初始垂直速度 vz0", "-250 m/s", "高度向上为正，因此下降速度为负"],
        ["初始俯仰角", "45°", "大角度姿态恢复初始条件"],
        ["比冲 Isp", "280 s", "用于真实推进剂质量流率计算"],
        ["TVC 最大摆角", "30°", "本次按老师意见固定为 30°"],
        ["TVC 自然频率/阻尼比", "18 rad/s / 0.85", "二阶伺服等效参数"],
        ["TVC 速率限制", "70 °/s", "执行机构速率限幅"],
        ["仿真停止时间", "100 s", "完整着陆段仿真时长"],
        ["保存模型求解器", "ode15s, MaxStep=0.01 s", "模型文件中保存的刚性系统求解器设置"],
        ["批量结果求解方式", "fast: ode4, FixedStep=0.01 s", "用于快速生成六工况对比结果"],
    ], widths=[4.5, 4.0, 8.0])

    add_para(doc, "非惯性力采用局部旋转坐标系下的科氏加速度和离心加速度差分项，表达为 a_non = -2Ω×v - Ω×(Ω×r)。模型中地球自转角速度取 7.2921159×10^-5 rad/s，等效纬度取 28.5°，用于表征猎鹰9发射/返回纬度附近的工程近似。")

    doc.add_heading("3 六种仿真工况设置", level=1)
    rows = []
    for row in summary.itertuples():
        rows.append([
            int(row.case_id),
            case_label(row.case_id),
            f"{row.fuel_initial_kg:.0f}",
            f"{row.Tmax_kN:.0f}",
            "有" if row.wind_enable else "无",
            "旁路" if row.actuator_bypass else "动态",
            "自适应 PID" if row.controller_mode else "传统 PID",
        ])
    add_table(doc, ["工况", "名称", "初始燃料/kg", "最大推力/kN", "风扰", "执行机构", "控制器"], rows, widths=[1.3, 10.0, 2.2, 2.2, 1.4, 1.8, 2.5])

    doc.add_heading("4 结果指标汇总", level=1)
    rows = []
    for row in summary.itertuples():
        rows.append([
            int(row.case_id),
            f"{row.final_vz_mps:.3f}",
            f"{row.xy_error_m:.3f}",
            f"{row.pitch_tracking_overshoot_pct:.2f}",
            f"{row.pitch_tracking_settle_time_s:.2f}",
            f"{row.fuel_remaining_kg:.2f}",
            "是" if row.pass_all else "否",
        ])
    add_table(doc, ["工况", "最终垂直速度/(m/s)", "位置误差/m", "俯仰超调/%", "稳定时间/s", "剩余燃料/kg", "四项全通过"], rows, widths=[1.4, 3.0, 2.3, 2.3, 2.3, 2.5, 2.0])
    add_para(doc, "四项评价指标为：最终着陆垂直速度小于 2 m/s，最终水平位置误差小于 10 m，俯仰角跟踪超调量小于 15%，姿态稳定时间小于 30 s。从结果看，本简化非惯性力模型下没有工况四项全部通过；case5 和 case6 实现了低垂直速度与姿态稳定，但落点误差仍超过 10 m。")

    doc.add_heading("5 六组结果图与解释", level=1)
    for row in summary.itertuples():
        cid = int(row.case_id)
        doc.add_heading(f"5.{cid} Case {cid}: {case_label(cid)}", level=2)
        doc.add_picture(str(figs[cid]), width=Cm(24.0))
        cap = doc.add_paragraph(f"图 5-{cid}  Case {cid} 仿真结果曲线")
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if cid in (1, 2):
            add_para(doc, f"case{cid} 属于原始 300 kg 推进剂约束工况。仿真中推进剂很快耗尽，最终垂直速度约 {row.final_vz_mps:.2f} m/s，水平误差约 {row.xy_error_m:.1f} m。失败根本原因是能量账本不足：30 t 干质量、10 km 高度和较大初始速度条件下，300 kg 推进剂无法提供足够 Δv 与悬停/制动时间。")
        elif cid in (3, 4):
            add_para(doc, f"case{cid} 使用传统定常 PID，燃料和推力已经提升到工程可用范围，但最终高度仍约 {row.final_h_m:.1f} m，水平误差约 {row.xy_error_m:.1f} m，最终垂直速度约 {row.final_vz_mps:.2f} m/s。该工况说明固定 PID 能较快压住姿态误差，但对大偏差轨迹、执行机构动态和风扰耦合的适应能力不足。")
        else:
            add_para(doc, f"case{cid} 使用自适应 PID，最终垂直速度约 {row.final_vz_mps:.2f} m/s，俯仰超调约 {row.pitch_tracking_overshoot_pct:.2f}%，稳定时间约 {row.pitch_tracking_settle_time_s:.2f} s，说明垂直软着陆和姿态稳定效果较好。但水平误差为 {row.xy_error_m:.1f} m，仍未满足 10 m 指标。其主要原因是当前模型为简化单轴 TVC/俯仰控制结构，缺少侧向 y 通道和偏航闭环，尤其有风工况下侧向漂移无法被充分修正。")
        add_para(doc, pass_text(row))

    doc.add_heading("6 成功/失败原因综合分析", level=1)
    add_para(doc, "case1 与 case2 的失败属于推进剂和推力能力不足导致的能量失败。由于初始燃料只有 300 kg，即使控制算法能够给出合理指令，发动机可持续工作的时间也很短，无法完成 10 km 高度和高速下降状态下的制动。")
    add_para(doc, "case3 与 case4 的失败主要来自传统 PID 的轨迹收敛能力不足。该类工况燃料和推力已显著提高，剩余燃料仍有约 258 kg 和 289 kg，但高度、水平误差和垂直速度均未完全满足指标，说明问题不再是单纯燃料不足，而是控制律对大偏差轨迹和扰动的适应能力不足。")
    add_para(doc, "case5 与 case6 可视为部分成功工况：垂直速度、俯仰超调和姿态稳定时间均满足要求，曲线也比增强 MIMO 模型更平稳；但落点误差仍超过 10 m。该结果说明简化控制结构适合展示非惯性力修正与稳定着陆过程，但若要严格满足落点精度，应进一步加入双轴 TVC、偏航/侧向闭环或更完整的横侧向控制分配。")
    add_para(doc, "因此，本模型适合作为论文中“在原模型基础上考虑旋转非惯性力并改善曲线震荡”的版本；若论文最终必须强调四项指标全部满足，则建议在该版本基础上增加 y 向控制和偏航通道，而不是继续增加复杂的自适应律。")

    doc.save(OUT_DOCX)
    return OUT_DOCX


if __name__ == "__main__":
    out = build_doc()
    print(out)

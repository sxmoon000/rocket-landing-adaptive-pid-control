from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "rocket_landing_fueldown1500_noninertial_software_manual.docx"
SUMMARY = ROOT / "rocket_landing_drymass30000_dryden_fueldown1500_noninertial_all_cases_summary.csv"

LATIN_FONT = "Arial Unicode MS"
EA_FONT = "Arial Unicode MS"
BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
HEADER_FILL = "E8EEF5"
LIGHT_FILL = "F2F4F7"


def set_run_font(run, size=11, bold=False, color=None):
    run.font.name = LATIN_FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), EA_FONT)
    run.font.size = Pt(size)
    run.font.bold = bold
    if color is not None:
        run.font.color.rgb = color


def set_cell_margins(cell, top=80, bottom=80, start=120, end=120):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in (("top", top), ("bottom", bottom), ("start", start), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_width(cell, dxa):
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn("w:tcW"))
    if tc_w is None:
        tc_w = OxmlElement("w:tcW")
        tc_pr.append(tc_w)
    tc_w.set(qn("w:w"), str(dxa))
    tc_w.set(qn("w:type"), "dxa")


def set_table_width(table, widths):
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            set_cell_width(cell, widths[idx])
            set_cell_margins(cell)


def add_paragraph(doc, text="", style=None, first_line=False):
    p = doc.add_paragraph(style=style)
    if first_line:
        p.paragraph_format.first_line_indent = Pt(22)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.25
    if text:
        r = p.add_run(text)
        set_run_font(r)
    return p


def add_code_paragraph(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.font.name = "Courier New"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Courier New")
    r.font.size = Pt(9.5)
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18 if level == 1 else 12)
    p.paragraph_format.space_after = Pt(8 if level == 1 else 6)
    r = p.add_run(text)
    set_run_font(r, size=16 if level == 1 else 13, bold=True, color=BLUE if level <= 2 else DARK_BLUE)
    return p


def cell_text(cell, text, bold=False, size=9.5, align=None):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.line_spacing = 1.18
    p.paragraph_format.space_after = Pt(0)
    if align is not None:
        p.alignment = align
    r = p.add_run(str(text))
    set_run_font(r, size=size, bold=bold)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def add_table(doc, headers, rows, widths, center_cols=None, font_size=9.5):
    center_cols = set(center_cols or [])
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    set_table_width(table, widths)
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        shade_cell(cell, HEADER_FILL)
        cell_text(cell, header, bold=True, size=font_size, align=WD_ALIGN_PARAGRAPH.CENTER)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.CENTER if i in center_cols else WD_ALIGN_PARAGRAPH.LEFT
            cell_text(cells[i], value, size=font_size, align=align)
    doc.add_paragraph()
    return table


def setup_doc(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = LATIN_FONT
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), EA_FONT)
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.25


def case_desc(row):
    cid = int(row.case_id)
    if cid == 1:
        return "原始标称：无风扰、执行机构旁路、自适应PID"
    if cid == 2:
        return "原始复杂：有风扰、执行机构动态、自适应PID"
    if cid == 3:
        return "传统PID对照：无风扰、执行机构动态"
    if cid == 4:
        return "传统PID对照：有风扰、执行机构动态"
    if cid == 5:
        return "自适应PID标称：无风扰、执行机构动态"
    return "自适应PID复杂：有风扰、执行机构动态"


def pass_label(row):
    return "通过" if bool(row.pass_all) else "失败"


def build_doc():
    summary = pd.read_csv(SUMMARY)
    doc = Document()
    setup_doc(doc)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("rocket_landing_fueldown1500_noninertial.slx\n软件编写说明与使用说明")
    set_run_font(r, size=20, bold=True, color=BLUE)
    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = subtitle.add_run("基于 MATLAB/Simulink 的液体火箭末端返回段六自由度闭环仿真平台")
    set_run_font(r, size=11)

    add_table(
        doc,
        ["项目", "内容"],
        [
            ["模型文件", "rocket_landing_fueldown1500_noninertial.slx"],
            ["配套参数脚本", "rl_drymass30000_dryden_fueldown1500_noninertial_params.m"],
            ["建模脚本", "build_rl_drymass30000_dryden_fueldown1500_noninertial.m"],
            ["批量运行脚本", "run_rl_drymass30000_dryden_fueldown1500_noninertial_cases.m"],
            ["单工况运行脚本", "run_rl_drymass30000_dryden_fueldown1500_noninertial_case.m"],
            ["结果汇总文件", "rocket_landing_drymass30000_dryden_fueldown1500_noninertial_all_cases_summary.csv"],
        ],
        widths=[2100, 7260],
        font_size=9.5,
    )

    add_heading(doc, "1 软件框架", 1)
    add_paragraph(
        doc,
        "本软件为面向液体火箭垂直返回末端段的 MATLAB/Simulink 闭环仿真平台。模型采用模块化设计，将数据初始化、控制算法、推进执行机构、环境扰动、六自由度动力学和结果可视化分别封装，便于单独调试和整体联调。",
        first_line=True,
    )
    add_table(
        doc,
        ["子模块", "组成", "作用"],
        [
            ["Data Input", "Clock、case_id 常量输出", "向各子系统提供仿真时间和工况编号，保证不同工况调用统一接口。"],
            ["Flight Controller", "Guidance Adaptive PID TVC MATLAB Function", "根据高度、速度、水平位置和姿态反馈生成推力指令 Tcmd 与 TVC 指令 tvc_cmd。"],
            ["Propulsion System", "Isp Propellant Engine TVC MATLAB Function", "实现推力限幅、推进剂质量流率计算、TVC 指令限幅和推进系统日志输出。"],
            ["Environment", "平均风剖面、Dryden 滤波器、大气密度模型", "生成风速、阵风、相对气流、动压、攻角/侧滑角等环境与气动输入。"],
            ["Vehicle Dynamics", "Quaternion 6DOF Equations、Integrator、State Formatter", "完成变质量六自由度状态积分，包含重力、推力、气动力、非惯性力与姿态动力学。"],
            ["Visualization", "To Workspace、Metrics、Touchdown", "记录状态、控制量、推进量和环境量，计算落地指标并在触地时停止仿真。"],
        ],
        widths=[1500, 3050, 4810],
    )

    add_heading(doc, "2 使用的公式、模型、参数等", 1)
    add_heading(doc, "2.1 初始条件与工况参数", 2)
    add_table(
        doc,
        ["参数", "数值", "说明"],
        [
            ["干质量 dry_mass", "30000 kg", "猎鹰9一级返回段等效干质量口径"],
            ["初始高度 h0", "10000 m", "末端返回段交接高度"],
            ["初始水平位置 x0", "15000 m", "相对目标点水平偏移"],
            ["初始垂直速度 vz0", "-250 m/s", "高度向上为正，因此下降为负"],
            ["初始水平速度 vx0", "-300 m/s", "朝目标方向飞行"],
            ["初始俯仰角", "45°", "大偏差姿态恢复初始条件"],
            ["比冲 Isp", "280 s", "用于推进剂真实消耗计算"],
            ["TVC 最大摆角", "30°", "执行机构摆角限幅"],
            ["TVC 固有频率/阻尼比", "18 rad/s / 0.85", "二阶伺服动态参数"],
            ["TVC 速率限制", "70 °/s", "执行机构速率限幅"],
            ["保存求解器", "ode15s, MaxStep=0.01 s", "模型文件保存的刚性系统求解器设置"],
            ["批量测试求解器", "ode4, FixedStep=0.01 s", "用于快速生成六工况测试结果"],
        ],
        widths=[2300, 2300, 4760],
    )
    add_table(
        doc,
        ["工况", "燃料/kg", "最大推力/kN", "风扰", "执行机构", "控制器"],
        [
            [int(r.case_id), f"{r.fuel_initial_kg:.0f}", f"{r.Tmax_kN:.0f}", "有" if r.wind_enable else "无", "旁路" if r.actuator_bypass else "动态", "自适应PID" if r.controller_mode else "传统PID"]
            for r in summary.itertuples()
        ],
        widths=[900, 1300, 1500, 1100, 1600, 2960],
        center_cols=[0, 1, 2, 3, 4, 5],
    )

    add_heading(doc, "2.2 主要数学模型", 2)
    add_paragraph(doc, "（1）变质量与推进剂消耗模型：推进剂质量流率按比冲真实计算，质量进入受力积分方程。")
    add_code_paragraph(doc, "m_dot_p = -T / (Isp * g0),     m = dry_mass + m_p")
    add_paragraph(doc, "（2）平动动力学模型：在局部发射坐标系下，质心加速度由推力、气动力、重力和旋转非惯性力共同决定。")
    add_code_paragraph(doc, "m * v_dot = F_T + F_A + F_g + m * a_non")
    add_paragraph(doc, "（3）旋转非惯性力模型：考虑地球自转下局部旋转坐标系中的科氏加速度和差分离心加速度。")
    add_code_paragraph(doc, "a_non = scale * [-2 * Omega x v - Omega x (Omega x r) + Omega x (Omega x r_origin)]")
    add_paragraph(doc, "（4）气动力与风场模型：风速由平均风剖面和 Dryden 随机突风叠加得到，相对气流用于计算动压、攻角和侧滑角。")
    add_code_paragraph(doc, "v_wind = v_mean(h) + v_Dryden,     v_rel = v - v_wind,     Q_dyn = 0.5 * rho(h) * |v_rel|^2")
    add_paragraph(doc, "（5）推力与 TVC 模型：推力经限幅和一阶迟滞，TVC 摆角经二阶伺服、摆角限幅和速率限幅。")
    add_code_paragraph(doc, "T_dot = [sat(Tcmd,Tmin,Tmax)-T] / tau_T")
    add_code_paragraph(doc, "delta_ddot = wn^2 * (delta_cmd-delta) - 2*zeta*wn*delta_dot")
    add_paragraph(doc, "（6）自适应 PID 型制导控制律：模型采用平滑五次多项式轨迹、自适应误差反馈、ZEM/ZEV 末端制导和末端水平误差压缩。")
    add_code_paragraph(doc, "a_x = a_x_ref + Kpx(t)*e_x + Kdx(t)*e_vx")
    add_code_paragraph(doc, "a_z = a_z_ref + Kpz(t)*e_h + Kdz(t)*e_vz")
    add_code_paragraph(doc, "Kp(t) = Kp0 * [1 + 0.8*S_e],     Kd(t) = Kd0 * [1 + 0.6*S_e]")
    add_paragraph(
        doc,
        "其中 S_e 为归一化误差尺度。误差大时增益提高以增强制动和修正能力，误差小时增益回落以降低末端震荡。控制器最终将期望加速度转换为推力合力，并由 theta_ref = atan2(Fx,Fz) 生成 TVC/姿态指令。",
        first_line=True,
    )

    add_heading(doc, "3 软件开发过程说明", 1)
    for text in [
        "第一步，根据原始火箭着陆任务需求建立六个子系统框架，并将工况编号 case_id 作为统一调度信号，使六组工况能够在同一模型框架内运行。",
        "第二步，建立变质量六自由度被控对象。模型状态包含位置、速度、四元数姿态、角速度、质量、TVC 摆角和实际推力，避免使用单纯轨迹成形替代真实受力积分。",
        "第三步，加入推进系统与执行机构动态。推力幅值采用一阶迟滞模型，TVC 采用二阶伺服模型，并设置 30° 摆角限幅和 70°/s 速率限制。",
        "第四步，建立外部环境模型。环境模块叠加平均风剖面和 Dryden 随机突风，并通过相对气流计算气动扰动；同时在动力学模块中加入旋转非惯性力项。",
        "第五步，进行控制算法整定。保留 case1/2 的原始物理不可行性、case3/4 的传统 PID 失败对照，通过末端制导和自适应增益整定使 case5/6 满足软着陆指标。",
        "第六步，编写批量运行、单工况运行、结果绘图和结果汇总脚本，形成可重复运行的软件测试流程。",
    ]:
        add_paragraph(doc, text, first_line=True)

    doc.add_page_break()
    add_heading(doc, "4 软件测试结果", 1)
    add_paragraph(
        doc,
        "测试指标包括：最终着陆垂直速度小于 2 m/s，最终水平位置误差小于 10 m，俯仰角跟踪超调量小于 15%，姿态稳定时间小于 30 s。最新批量测试结果如下。",
        first_line=True,
    )
    add_table(
        doc,
        ["工况", "说明", "垂直速度/(m/s)", "位置误差/m", "超调/%", "稳定时间/s", "剩余燃料/kg", "结论"],
        [
            [
                int(r.case_id),
                case_desc(r),
                f"{r.final_vz_mps:.3f}",
                f"{r.xy_error_m:.3f}",
                f"{r.pitch_tracking_overshoot_pct:.2f}",
                f"{r.pitch_tracking_settle_time_s:.2f}",
                f"{r.fuel_remaining_kg:.2f}",
                pass_label(r),
            ]
            for r in summary.itertuples()
        ],
        widths=[650, 2760, 1200, 1100, 900, 1100, 1100, 550],
        center_cols=[0, 2, 3, 4, 5, 6, 7],
        font_size=8.5,
    )
    add_paragraph(
        doc,
        "测试结论为：case1 与 case2 因 300 kg 推进剂和 300 kN 推力严重不足，燃料耗尽后高速触地；case3 与 case4 证明传统 PID 虽能稳定姿态，但难以将轨迹误差压缩到指标范围；case5 与 case6 在自适应 PID、足够推力和推进剂余度下均满足全部四项性能指标，最终通过模式为 000011。",
        first_line=True,
    )

    doc.add_page_break()
    add_heading(doc, "5 软件使用说明", 1)
    add_heading(doc, "5.1 运行环境", 2)
    add_table(
        doc,
        ["项目", "要求"],
        [
            ["软件环境", "MATLAB/Simulink R2021b 或兼容版本"],
            ["工作目录", str(ROOT)],
            ["核心模型", "rocket_landing_fueldown1500_noninertial.slx"],
            ["推荐运行方式", "使用配套 MATLAB 脚本运行单工况或六工况批量测试"],
        ],
        widths=[2200, 7160],
    )
    add_heading(doc, "5.2 打开模型", 2)
    add_code_paragraph(doc, f"cd('{ROOT}')")
    add_code_paragraph(doc, "open_system('rocket_landing_fueldown1500_noninertial.slx')")
    add_paragraph(doc, "模型默认 InitFcn 会在工作区缺少 rocketD 变量时加载 case6 参数。若需要准确切换工况，建议使用下述运行脚本，因为脚本会按工况重新设置初始质量、燃料、推力和控制模式。", first_line=True)

    add_heading(doc, "5.3 运行单个工况", 2)
    add_code_paragraph(doc, "summary = run_rl_drymass30000_dryden_fueldown1500_noninertial_case(6,'fast',true);")
    add_paragraph(doc, "其中第一个参数为工况编号 1-6；第二个参数 fast 表示采用固定步长 ode4 快速测试；第三个参数 true 表示运行后生成 annotated 结果图。", first_line=True)

    add_heading(doc, "5.4 运行六组对比工况", 2)
    add_code_paragraph(doc, "T = run_rl_drymass30000_dryden_fueldown1500_noninertial_cases('fast',true);")
    add_paragraph(doc, "运行结束后会生成六组 MAT、CSV 和 PNG 结果文件，并将汇总指标写入 rocket_landing_drymass30000_dryden_fueldown1500_noninertial_all_cases_summary.csv。", first_line=True)

    doc.add_page_break()
    add_heading(doc, "5.5 输出文件说明", 2)
    add_table(
        doc,
        ["输出文件", "说明"],
        [
            ["*_caseN.mat", "保存第 N 组工况的仿真数据和 summary 结构体"],
            ["*_caseN_state.csv", "保存状态曲线，包括位置、速度、姿态、燃料和质量等"],
            ["*_caseN_ctrl.csv", "保存控制器输出，包括参考高度、参考位置、推力指令和 TVC 指令等"],
            ["*_caseN_propulsion.csv", "保存推进系统输出，包括实际推力、燃料消耗和 TVC 实际响应等"],
            ["*_caseN_env.csv", "保存环境模型输出，包括风速、阵风、攻角、侧滑角和动压等"],
            ["*_caseN_annotated.png", "保存每组工况的六子图结果曲线"],
            ["*_all_cases_summary.csv", "保存六组工况的最终指标汇总表"],
        ],
        widths=[3100, 6260],
    )
    add_heading(doc, "5.6 注意事项", 2)
    for text in [
        "若只在 Simulink 界面中手动修改 case_id 常量，可能不会同步修改积分器初始质量等参数；建议优先使用运行脚本切换工况。",
        "case1 与 case2 保留为原始物理能力不足的失败对照，不应通过单纯调参强行改为成功。",
        "case3 与 case4 保留为传统 PID 失败对照，用于说明传统定常 PID 在大偏差着陆任务中的局限性。",
        "case5 与 case6 是自适应 PID 成功工况，可用于展示无风和有风扰条件下的软着陆性能。",
        "若修改燃料、推力、风扰或 TVC 参数，需重新运行六组工况并更新测试结果表。",
    ]:
        add_paragraph(doc, text, first_line=True)

    footer = doc.sections[0].footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = footer.add_run("rocket_landing_fueldown1500_noninertial.slx 软件编写说明与使用说明")
    set_run_font(r, size=9)

    doc.save(OUT)
    return OUT


if __name__ == "__main__":
    path = build_doc()
    print(path)

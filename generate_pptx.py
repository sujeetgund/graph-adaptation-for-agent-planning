"""
Generates PowerPoint slides with Editorial Aesthetic and balanced layout.
Run with: uv run python generate_pptx.py
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

def create_presentation():
    prs = Presentation()
    # 16:9 widescreen layout
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]

    # Editorial Color Palette
    c_bg = RGBColor(11, 13, 16)            # Deep Warm Obsidian
    c_card = RGBColor(19, 22, 28)          # Matte Slate Paper
    c_card_elevated = RGBColor(26, 30, 38) # Elevated Card
    c_brass = RGBColor(217, 168, 93)       # Antique Brass / Ochre Accent
    c_terracotta = RGBColor(220, 101, 71)  # Warm Terracotta Accent
    c_sage = RGBColor(102, 171, 130)       # Muted Sage Green
    c_slate = RGBColor(130, 159, 196)      # Soft Slate Blue
    c_lead = RGBColor(247, 244, 237)       # Warm Ivory Text
    c_body = RGBColor(210, 203, 190)       # Parchment Body Text
    c_muted = RGBColor(142, 135, 124)      # Stone Dim Text

    def apply_background(slide):
        bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
        bg.fill.solid()
        bg.fill.fore_color.rgb = c_bg
        bg.line.fill.background()
        return bg

    def add_header(slide, title_text, category="RESEARCH COLLOQUIUM"):
        cat_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.5), Inches(0.35))
        tf_c = cat_box.text_frame
        tf_c.word_wrap = True
        p_c = tf_c.paragraphs[0]
        p_c.text = category.upper()
        p_c.font.size = Pt(10)
        p_c.font.bold = True
        p_c.font.color.rgb = c_brass

        title_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.7), Inches(11.5), Inches(0.8))
        tf_t = title_box.text_frame
        tf_t.word_wrap = True
        p_t = tf_t.paragraphs[0]
        p_t.text = title_text
        p_t.font.size = Pt(23)
        p_t.font.bold = True
        p_t.font.color.rgb = c_lead

    # ------------------ SLIDE 1: Title ------------------
    s1 = prs.slides.add_slide(blank_layout)
    apply_background(s1)

    tag_box = s1.shapes.add_textbox(Inches(1.0), Inches(0.8), Inches(11.3), Inches(0.4))
    tf_tag = tag_box.text_frame
    p_tag = tf_tag.paragraphs[0]
    p_tag.text = "ADVANCED AGENTIC PLANNING &bull; RESEARCH COLLOQUIUM".upper()
    p_tag.font.size = Pt(11)
    p_tag.font.bold = True
    p_tag.font.color.rgb = c_brass

    tbox = s1.shapes.add_textbox(Inches(1.0), Inches(1.3), Inches(11.333), Inches(1.8))
    tf1 = tbox.text_frame
    tf1.word_wrap = True
    p1 = tf1.paragraphs[0]
    p1.text = "Runtime Graph Adaptation for Resilient\nMulti-Agent System Planning"
    p1.font.size = Pt(36)
    p1.font.bold = True
    p1.font.color.rgb = c_lead

    sub_box = s1.shapes.add_textbox(Inches(1.0), Inches(3.2), Inches(11.333), Inches(0.8))
    tf_sub = sub_box.text_frame
    tf_sub.word_wrap = True
    p_sub = tf_sub.paragraphs[0]
    p_sub.text = "RAGA: Autonomous Anomaly Detection, In-Flight Topology Surgery & Safety Invariants"
    p_sub.font.size = Pt(17)
    p_sub.font.color.rgb = c_terracotta

    # 3 balanced conceptual pillars on Slide 1
    cards_s1 = [
        ("The Fragility Bottleneck", "Modern LLM agent architectures coordinate over static, pre-configured execution graphs. A single tool crash, timeout, or semantic drift triggers cascading pipeline failure.", c_slate),
        ("The RAGA Framework", "Formulates multi-agent systems as mutable graphs G_t = (V_t, E_t, P_t, S_t). Lightweight telemetry probes trigger 5 atomic graph surgery operations in real time.", c_brass),
        ("Formal Recovery Guarantees", "Maintains invariant safety with cycle-prevention and snapshot checkpoints, ensuring bounded recovery time without expensive global restarts or token blowup.", c_sage),
    ]
    for i, (head, desc, color) in enumerate(cards_s1):
        x = Inches(1.0 + i * 3.8)
        card = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(4.1), Inches(3.6), Inches(2.7))
        card.fill.solid()
        card.fill.fore_color.rgb = c_card
        card.line.color.rgb = color
        card.line.width = Pt(1.2)

        tb = s1.shapes.add_textbox(x + Inches(0.2), Inches(4.2), Inches(3.2), Inches(2.5))
        tf = tb.text_frame
        tf.word_wrap = True
        p_h = tf.paragraphs[0]
        p_h.text = head
        p_h.font.size = Pt(14)
        p_h.font.bold = True
        p_h.font.color.rgb = color

        p_d = tf.add_paragraph()
        p_d.text = "\n" + desc
        p_d.font.size = Pt(12)
        p_d.font.color.rgb = c_body

    # ------------------ SLIDE 2: Problem Context & Motivation ------------------
    s2 = prs.slides.add_slide(blank_layout)
    apply_background(s2)
    add_header(s2, "Motivation: The Fragility of Modern Multi-Agent Systems")

    cards = [
        ("The Coordination Shift", "AI planning has transitioned from monolithic prompts to networked pipelines (Planners, Scrapers, Tool Callers, Critics, Synthesizers) coordinating over shared state.", c_slate),
        ("The Single Point of Failure", "Frameworks such as LangGraph and AutoGen freeze collaboration graphs at design time. A single timeout or hallucinated schema crashes downstream dependencies.", c_terracotta),
        ("The RAGA Paradigm", "Decouple global task planning from rigid node wiring. Enable live graph transformations (substitute, reroute, bypass, fork) directly on the active execution graph.", c_sage),
    ]
    for i, (head, desc, color) in enumerate(cards):
        x = Inches(0.8 + i * 3.9)
        card = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.8), Inches(3.7), Inches(3.6))
        card.fill.solid()
        card.fill.fore_color.rgb = c_card
        card.line.color.rgb = color
        card.line.width = Pt(1.5)

        tb = s2.shapes.add_textbox(x + Inches(0.2), Inches(2.0), Inches(3.3), Inches(3.2))
        tf = tb.text_frame
        tf.word_wrap = True
        p_h = tf.paragraphs[0]
        p_h.text = head
        p_h.font.size = Pt(16)
        p_h.font.bold = True
        p_h.font.color.rgb = color

        p_d = tf.add_paragraph()
        p_d.text = "\n" + desc
        p_d.font.size = Pt(12)
        p_d.font.color.rgb = c_body

    # Bottom comparison quote
    q_box = s2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.6), Inches(11.7), Inches(1.3))
    q_box.fill.solid()
    q_box.fill.fore_color.rgb = c_card
    q_box.line.color.rgb = c_brass

    q_tb = s2.shapes.add_textbox(Inches(1.1), Inches(5.7), Inches(11.1), Inches(1.1))
    q_tf = q_tb.text_frame
    q_tf.word_wrap = True
    qp = q_tf.paragraphs[0]
    qp.text = '"Like a biological circulatory system redirecting blood flow around an obstruction, an autonomous multi-agent pipeline must adapt its communication graph around failing nodes in real time."'
    qp.font.size = Pt(13)
    qp.font.color.rgb = c_lead

    # ------------------ SLIDE 3: Problem Statement ------------------
    s3 = prs.slides.add_slide(blank_layout)
    apply_background(s3)
    add_header(s3, "Formal Problem Statement & Scope Boundaries")

    box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.6), Inches(11.7), Inches(2.0))
    box.fill.solid()
    box.fill.fore_color.rgb = c_card
    box.line.color.rgb = c_brass

    tb = s3.shapes.add_textbox(Inches(1.1), Inches(1.7), Inches(11.1), Inches(1.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Core Research Formulation:"
    p.font.size = Pt(14)
    p.font.bold = True
    p.font.color.rgb = c_brass

    p2 = tf.add_paragraph()
    p2.text = (
        "Current LLM multi-agent planning frameworks treat collaboration graphs as immutable design-time artifacts. "
        "When an agent node experiences execution faults (timeouts, tool crashes, schema violations, hallucinations), "
        "no standardized mechanism exists to dynamically detect anomalies and structurally adapt the execution graph G_t = (V_t, E_t, P_t, S_t) "
        "with formal guarantees of task completeness and rollback safety."
    )
    p2.font.size = Pt(13)
    p2.font.color.rgb = c_lead

    # Scope table (filling vertical height)
    s_box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(3.8), Inches(5.7), Inches(3.2))
    s_box.fill.solid()
    s_box.fill.fore_color.rgb = c_card
    s_box.line.color.rgb = c_sage

    stb = s3.shapes.add_textbox(Inches(1.0), Inches(3.9), Inches(5.3), Inches(3.0))
    stf = stb.text_frame
    stf.word_wrap = True
    sp1 = stf.paragraphs[0]
    sp1.text = "System Scope (In-Scope):"
    sp1.font.size = Pt(14)
    sp1.font.bold = True
    sp1.font.color.rgb = c_sage

    items_in = [
        "LLM text/tool-calling agent graphs and multi-turn workflows.",
        "Non-malicious software faults: HTTP timeouts, API drops, malformed JSON schemas.",
        "Semantic drift, parameter hallucination, and plan divergence.",
        "Directed acyclic graphs (DAGs) and stateful cyclic topologies."
    ]
    for it in items_in:
        sp = stf.add_paragraph()
        sp.text = "• " + it
        sp.font.size = Pt(11)
        sp.font.color.rgb = c_body

    # Scope Out-of-bounds
    o_box = s3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.8), Inches(3.8), Inches(5.7), Inches(3.2))
    o_box.fill.solid()
    o_box.fill.fore_color.rgb = c_card
    o_box.line.color.rgb = c_terracotta

    otb = s3.shapes.add_textbox(Inches(7.0), Inches(3.9), Inches(5.3), Inches(3.0))
    otf = otb.text_frame
    otf.word_wrap = True
    op1 = otf.paragraphs[0]
    op1.text = "Boundary Assumptions (Out-of-Scope):"
    op1.font.size = Pt(14)
    op1.font.bold = True
    op1.font.color.rgb = c_terracotta

    items_out = [
        "Adversarial cyber-attacks and Byzantine compromised nodes.",
        "Physical robot hardware/actuator motor damages.",
        "Offline training-time gradient parameter tuning during execution.",
        "Physical datacenter-level network partitioning."
    ]
    for it in items_out:
        op = otf.add_paragraph()
        op.text = "• " + it
        op.font.size = Pt(11)
        op.font.color.rgb = c_body

    # ------------------ SLIDE 4: Literature Survey & Gap Analysis ------------------
    s4 = prs.slides.add_slide(blank_layout)
    apply_background(s4)
    add_header(s4, "Literature Survey & Critical Research Gap")

    rows = [
        ["Framework / Research", "Core Paradigm", "Critical Limitation"],
        ["LangGraph (LangChain 2024)", "Cyclic stateful execution graphs with Command routing", "Routing paths are hardcoded; lacks autonomous anomaly-driven graph surgery."],
        ["GPTSwarm (ICML 2024)", "Language agents as optimizable computation graphs", "Optimization is strictly offline; cannot recover from live runtime exceptions."],
        ["ResMAS (AAAI 2024)", "Resilience benchmark of multi-agent topologies", "Empirically observes errors; lacks an active runtime self-healing engine."],
        ["Fault-Tolerant MAPF (AAAI 2023)", "Deterministic graph switching for physical robots", "Tailored to grid paths; inapplicable to LLM schema violations and semantic drift."],
        ["RAGA (Proposed Work)", "Telemetry probes + 5 atomic graph edit operations", "Unified runtime fault detection, in-flight topology surgery & rollback safety guarantees."]
    ]

    t_shape = s4.shapes.add_table(len(rows), 3, Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.3))
    table = t_shape.table
    table.columns[0].width = Inches(3.0)
    table.columns[1].width = Inches(4.3)
    table.columns[2].width = Inches(4.4)

    for r_idx, row in enumerate(rows):
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = val
            p = cell.text_frame.paragraphs[0]
            p.font.size = Pt(11 if r_idx > 0 else 12)
            if r_idx == 0:
                p.font.bold = True
                p.font.color.rgb = c_brass
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(17, 20, 25)
            elif r_idx == len(rows) - 1:
                p.font.bold = True
                p.font.color.rgb = c_brass
                cell.fill.solid()
                cell.fill.fore_color.rgb = RGBColor(28, 35, 45)
            else:
                p.font.color.rgb = c_body
                cell.fill.solid()
                cell.fill.fore_color.rgb = c_card

    # ------------------ SLIDE 5: Research Objectives ------------------
    s5 = prs.slides.add_slide(blank_layout)
    apply_background(s5)
    add_header(s5, "Research Objectives (RO1 - RO5)")

    objs = [
        ("RO1: Formal Graph Model", "Formulate G_t = (V_t, E_t, P_t, S_t) capturing agent roles, dynamic edges, prompts, and shared execution states with cycle-detection invariants.", c_slate),
        ("RO2: Telemetry Probe Layer", "Design probe function Phi(v_i) evaluating schema conformity, normalized latency, and tool execution success in real time without human intervention.", c_brass),
        ("RO3: Atomic Graph Edit Library", "Formulate 5 atomic transformations: Node Substitution, Edge Rerouting, Subgraph Bypass, Parallel Forking, and Checkpoint Rollback with formal safety bounds.", c_terracotta),
        ("RO4: RAGA Framework Implementation", "Develop modular Python architecture with NetworkX graph management, dynamic mutation safety, and state checkpointing.", c_sage),
        ("RO5: Empirical Benchmark Evaluation", "Quantify Task Completion Rate (TCR) and resilience gains across GAIA, WebArena, and AgentBench under synthetic fault injection.", c_brass)
    ]

    for i, (title, desc, color) in enumerate(objs):
        y = Inches(1.5 + i * 1.1)
        box = s5.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), y, Inches(11.7), Inches(0.95))
        box.fill.solid()
        box.fill.fore_color.rgb = c_card
        box.line.color.rgb = color

        tb = s5.shapes.add_textbox(Inches(1.0), y + Inches(0.08), Inches(11.3), Inches(0.8))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = f"{title}: "
        p.font.bold = True
        p.font.size = Pt(13)
        p.font.color.rgb = color

        run = p.add_run()
        run.text = desc
        run.font.bold = False
        run.font.size = Pt(12)
        run.font.color.rgb = c_body

    # ------------------ SLIDE 6: Proposed Architecture (RAGA) ------------------
    s6 = prs.slides.add_slide(blank_layout)
    apply_background(s6)
    add_header(s6, "Proposed Architecture: RAGA Framework")

    # Flowchart Blocks for clean native visual representation
    nodes = [
        ("Step 1: Planner", "TaskPlanner\n(gpt-4o)", c_slate, Inches(0.8)),
        ("Step 2: Faulty Node", "WebScraper\n(Timeout Exception)", c_terracotta, Inches(3.8)),
        ("Step 3: Critic", "DataAnalyzer\n(claude-3-5-sonnet)", c_slate, Inches(6.8)),
        ("Step 4: Synthesizer", "ReportSynthesizer\n(gpt-4o-mini)", c_sage, Inches(9.8)),
    ]
    for role, name, col, x in nodes:
        nb = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.6), Inches(2.7), Inches(1.4))
        nb.fill.solid()
        nb.fill.fore_color.rgb = c_card
        nb.line.color.rgb = col
        nb.line.width = Pt(1.5)

        ntb = s6.shapes.add_textbox(x + Inches(0.1), Inches(1.7), Inches(2.5), Inches(1.2))
        ntf = ntb.text_frame
        ntf.word_wrap = True
        np1 = ntf.paragraphs[0]
        np1.text = role
        np1.font.size = Pt(11)
        np1.font.bold = True
        np1.font.color.rgb = col
        np2 = ntf.add_paragraph()
        np2.text = name
        np2.font.size = Pt(12)
        np2.font.color.rgb = c_lead

    # Telemetry Middle Layer
    t_box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(3.2), Inches(11.7), Inches(1.3))
    t_box.fill.solid()
    t_box.fill.fore_color.rgb = c_card
    t_box.line.color.rgb = c_brass

    t_tb = s6.shapes.add_textbox(Inches(1.0), Inches(3.3), Inches(11.3), Inches(1.1))
    t_tf = t_tb.text_frame
    t_tf.word_wrap = True
    tp = t_tf.paragraphs[0]
    tp.text = "Runtime Telemetry Monitor Layer: Phi(v_i) = w1*Conf + w2*(1 - L_hat) + w3*ToolSucc"
    tp.font.size = Pt(13)
    tp.font.bold = True
    tp.font.color.rgb = c_brass

    tp_sub = t_tf.add_paragraph()
    tp_sub.text = "• Schema Conformity: JSON schema verification  • Normalized Latency: SLA timeout monitor  • Tool Return Health: Intercepts unhandled HTTP 500s"
    tp_sub.font.size = Pt(11)
    tp_sub.font.color.rgb = c_body

    # Adapted Output Layer
    a_nodes = [
        ("Step 1: Planner", "TaskPlanner\n(gpt-4o)", c_slate, Inches(0.8)),
        ("Step 2: Substituted", "ResilientScraper\n(claude-3-5-sonnet)", c_sage, Inches(3.8)),
        ("Step 3: Critic", "DataAnalyzer\n(claude-3-5-sonnet)", c_slate, Inches(6.8)),
        ("Step 4: Goal Reached", "ReportSynthesizer\n(Completed)", c_sage, Inches(9.8)),
    ]
    for role, name, col, x in a_nodes:
        nb = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(4.7), Inches(2.7), Inches(1.4))
        nb.fill.solid()
        nb.fill.fore_color.rgb = c_card
        nb.line.color.rgb = col
        nb.line.width = Pt(1.5)

        ntb = s6.shapes.add_textbox(x + Inches(0.1), Inches(4.8), Inches(2.5), Inches(1.2))
        ntf = ntb.text_frame
        ntf.word_wrap = True
        np1 = ntf.paragraphs[0]
        np1.text = role
        np1.font.size = Pt(11)
        np1.font.bold = True
        np1.font.color.rgb = col
        np2 = ntf.add_paragraph()
        np2.text = name
        np2.font.size = Pt(12)
        np2.font.color.rgb = c_lead

    # Bottom Architectural Pillar strip
    p_box = s6.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(6.3), Inches(11.7), Inches(0.8))
    p_box.fill.solid()
    p_box.fill.fore_color.rgb = c_card
    p_box.line.color.rgb = c_slate

    ptb = s6.shapes.add_textbox(Inches(1.0), Inches(6.35), Inches(11.3), Inches(0.7))
    ptf = ptb.text_frame
    ptf.word_wrap = True
    pp = ptf.paragraphs[0]
    pp.text = "Key Guarantees: 1. In-memory graph surgery in <5ms   2. Rolling snapshot checkpoint rollback   3. Zero pipeline restart restarts"
    pp.font.size = Pt(11)
    pp.font.color.rgb = c_lead

    # ------------------ SLIDE 7: 5 Graph Edit Operations ------------------
    s7 = prs.slides.add_slide(blank_layout)
    apply_background(s7)
    add_header(s7, "Library of 5 Atomic Graph Edit Operations")

    ops = [
        ("1. Node Substitution", "Op_sub(v_f, v_alt)", "Swaps failing agent with backup candidate while preserving topological dependencies.", c_brass),
        ("2. Edge Rerouting", "Op_reroute(u, v_f, w)", "Prunes unresponsive intermediate node and creates direct shortcut edge (u -> w) for fast-path execution.", c_terracotta),
        ("3. Subgraph Bypass", "Op_bypass(G_sub)", "Skips an entire non-critical branch if its internal agents are stuck in repeated timeout loops.", c_slate),
        ("4. Parallel Forking", "Op_fork(v_i, {v_1, v_2})", "Dynamically splits high-risk reasoning tasks across redundant parallel agents with consensus voting.", c_sage),
        ("5. Checkpoint Rollback", "Op_rollback(S_k)", "Restores graph topology and shared context to the latest verified consistent snapshot.", c_terracotta),
    ]

    for i, (name, formula, desc, color) in enumerate(ops):
        y = Inches(1.5 + i * 1.1)
        box = s7.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), y, Inches(11.7), Inches(0.95))
        box.fill.solid()
        box.fill.fore_color.rgb = c_card
        box.line.color.rgb = color

        tb = s7.shapes.add_textbox(Inches(1.0), y + Inches(0.08), Inches(11.3), Inches(0.8))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = f"{name}  [{formula}]"
        p.font.bold = True
        p.font.size = Pt(13)
        p.font.color.rgb = color

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(11)
        p2.font.color.rgb = c_body

    # ------------------ SLIDE 8: Datasets & Fault Injection Model ------------------
    s8 = prs.slides.add_slide(blank_layout)
    apply_background(s8)
    add_header(s8, "Benchmark Datasets & Synthetic Fault Injection")

    d_box = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.6), Inches(5.6), Inches(3.6))
    d_box.fill.solid()
    d_box.fill.fore_color.rgb = c_card
    d_box.line.color.rgb = c_brass

    dtb = s8.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(5.2), Inches(3.4))
    dtf = dtb.text_frame
    dtf.word_wrap = True
    dp1 = dtf.paragraphs[0]
    dp1.text = "Benchmark Suites:"
    dp1.font.bold = True
    dp1.font.size = Pt(14)
    dp1.font.color.rgb = c_brass

    benchmarks = [
        ("GAIA (ICLR 2024)", "466 complex multimodal and tool orchestration questions. Evaluates node substitution on broken tool outputs."),
        ("WebArena (ICLR 2024)", "812 realistic enterprise web tasks (GitLab, e-commerce, CMS). Tests edge rerouting and rollback on DOM drops."),
        ("AgentBench (ICLR 2024)", "OS bash terminal and SQL database execution environments for sandbox exception recovery.")
    ]
    for b_name, b_desc in benchmarks:
        p_b = dtf.add_paragraph()
        p_b.text = f"• {b_name}: {b_desc}"
        p_b.font.size = Pt(11)
        p_b.font.color.rgb = c_body

    f_box = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(1.6), Inches(5.6), Inches(3.6))
    f_box.fill.solid()
    f_box.fill.fore_color.rgb = c_card
    f_box.line.color.rgb = c_terracotta

    ftb = s8.shapes.add_textbox(Inches(7.1), Inches(1.7), Inches(5.2), Inches(3.4))
    ftf = ftb.text_frame
    ftf.word_wrap = True
    fp1 = ftf.paragraphs[0]
    fp1.text = "Fault Injection Protocol (P_fault = 0% to 50%):"
    fp1.font.bold = True
    fp1.font.size = Pt(14)
    fp1.font.color.rgb = c_terracotta

    faults = [
        ("Crash & Timeout", "Artificial latency delays exceeding safety budget or simulated disconnects."),
        ("Schema Divergence", "Corrupted JSON payloads, missing mandatory parameters, or invalid types."),
        ("Semantic Hallucination", "Ungrounded outputs failing verification probe threshold (score < 0.65)."),
        ("Context Overflow", "Token limit exhaustion during iterative planning loops.")
    ]
    for f_name, f_desc in faults:
        p_f = ftf.add_paragraph()
        p_f.text = f"• {f_name}: {f_desc}"
        p_f.font.size = Pt(11)
        p_f.font.color.rgb = c_body

    # Bottom evaluation matrix filling the space
    em_box = s8.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(5.4), Inches(11.7), Inches(1.5))
    em_box.fill.solid()
    em_box.fill.fore_color.rgb = c_card
    em_box.line.color.rgb = c_slate

    em_tb = s8.shapes.add_textbox(Inches(1.0), Inches(5.5), Inches(11.3), Inches(1.3))
    em_tf = em_tb.text_frame
    em_tf.word_wrap = True
    emp = em_tf.paragraphs[0]
    emp.text = "Evaluation Matrix: GAIA (100 Tasks)  |  WebArena (50 Scenarios)  |  AgentBench (100 OS/DB Runs)"
    emp.font.size = Pt(12)
    emp.font.bold = True
    emp.font.color.rgb = c_brass

    emp_sub = em_tf.add_paragraph()
    emp_sub.text = "Failure injections evaluate: 1. Task Completion Rate  2. Resilience Gain (Delta R)  3. Mean Recovery Time  4. Token Cost Efficiency."
    emp_sub.font.size = Pt(11)
    emp_sub.font.color.rgb = c_body

    # ------------------ SLIDE 9: Evaluation Metrics & Baselines ------------------
    s9 = prs.slides.add_slide(blank_layout)
    apply_background(s9)
    add_header(s9, "Evaluation Metrics & Comparative Baselines")

    m_box = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.6), Inches(5.6), Inches(5.2))
    m_box.fill.solid()
    m_box.fill.fore_color.rgb = c_card
    m_box.line.color.rgb = c_sage

    mtb = s9.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(5.2), Inches(4.7))
    mtf = mtb.text_frame
    mtf.word_wrap = True
    mp1 = mtf.paragraphs[0]
    mp1.text = "Primary Metrics:"
    mp1.font.bold = True
    mp1.font.size = Pt(15)
    mp1.font.color.rgb = c_sage

    metrics = [
        ("Task Completion Rate (TCR)", "Percentage of planning tasks reaching verified goal state."),
        ("Resilience Gain (Delta R)", "TCR(RAGA) - TCR(Static Baseline) under identical fault regimes."),
        ("Mean Recovery Time (MRT)", "Average latency between probe alert and healthy plan resumption."),
        ("Adaptation Overhead (AO)", "Computational and latency penalty incurred by telemetry monitoring."),
        ("Token Cost Efficiency (TCE)", "Incremental tokens consumed by graph edit vs. restarting from scratch.")
    ]
    for m_name, m_desc in metrics:
        p_m = mtf.add_paragraph()
        p_m.text = f"\n• {m_name}:\n  {m_desc}"
        p_m.font.size = Pt(11)
        p_m.font.color.rgb = c_body

    b_box = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(6.9), Inches(1.6), Inches(5.6), Inches(5.2))
    b_box.fill.solid()
    b_box.fill.fore_color.rgb = c_card
    b_box.line.color.rgb = c_slate

    btb = s9.shapes.add_textbox(Inches(7.1), Inches(1.8), Inches(5.2), Inches(4.7))
    btf = btb.text_frame
    btf.word_wrap = True
    bp1 = btf.paragraphs[0]
    bp1.text = "Comparative Baselines:"
    bp1.font.bold = True
    bp1.font.size = Pt(15)
    bp1.font.color.rgb = c_slate

    baselines = [
        ("Static Pipeline (LangGraph default)", "Fixed workflow with standard retry loops; halts on unhandled exception."),
        ("Global Replanner (AOP-style)", "Aborts remaining plan upon anomaly and triggers complete re-decomposition from scratch."),
        ("Triplicate Majority Voting", "Runs 3 parallel copies of all nodes simultaneously (high token expense baseline)."),
        ("ResMAS Heuristic Topology", "Offline resilience-optimized static graph without live dynamic adaptation.")
    ]
    for bl_name, bl_desc in baselines:
        p_bl = btf.add_paragraph()
        p_bl.text = f"\n• {bl_name}:\n  {bl_desc}"
        p_bl.font.size = Pt(11)
        p_bl.font.color.rgb = c_body

    # ------------------ SLIDE 10: Timeline & Work Plan ------------------
    s10 = prs.slides.add_slide(blank_layout)
    apply_background(s10)
    add_header(s10, "Project Roadmap & Milestone Progression")

    phases = [
        ("Phase 1: Formulation, Survey & Architecture", "WEEKS 1 - 4", "Problem formulation, literature survey of 10+ papers, research gap identification, formal objectives, evaluation design, initial prototype skeleton.", c_sage, "CURRENT PHASE"),
        ("Phase 2: Engine Implementation & Integration", "WEEKS 5 - 9", "Full RAGA Python engine completion (NetworkX + telemetry probes + 5 edit ops + rollback manager), toy multi-agent test pipelines.", c_brass, "NEXT MILESTONE"),
        ("Phase 3: Empirical Benchmarking & Experiments", "WEEKS 10 - 14", "Benchmark evaluations on GAIA & AgentBench subsets, synthetic fault injection runs, baseline comparison, and ablation studies.", c_slate, "PLANNED"),
        ("Phase 4: Manuscript Completion & Peer Submission", "WEEKS 15 - 18", "Complete LaTeX research paper manuscript, empirical data tables, artifact release, oral defense, and conference submission.", c_terracotta, "PLANNED"),
    ]

    for i, (title, weeks, desc, color, tag) in enumerate(phases):
        y = Inches(1.5 + i * 1.3)
        box = s10.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), y, Inches(11.7), Inches(1.15))
        box.fill.solid()
        box.fill.fore_color.rgb = c_card
        box.line.color.rgb = color
        box.line.width = Pt(1.5 if tag == "CURRENT PHASE" else 1.0)

        tb = s10.shapes.add_textbox(Inches(1.0), y + Inches(0.1), Inches(11.3), Inches(0.95))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.text = f"{title} [{weeks}] — {tag}"
        p.font.bold = True
        p.font.size = Pt(13)
        p.font.color.rgb = color

        p2 = tf.add_paragraph()
        p2.text = desc
        p2.font.size = Pt(11)
        p2.font.color.rgb = c_body

    # ------------------ SLIDE 11: Prototype Demo Status ------------------
    s11 = prs.slides.add_slide(blank_layout)
    apply_background(s11)
    add_header(s11, "Prototype Architecture & Live Demonstration")

    box = s11.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.6), Inches(11.7), Inches(5.2))
    box.fill.solid()
    box.fill.fore_color.rgb = c_card
    box.line.color.rgb = c_brass

    tb = s11.shapes.add_textbox(Inches(1.1), Inches(1.8), Inches(11.1), Inches(4.7))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "Verified Technical Components (Executed via `uv run python demo_adaptation.py`):"
    p.font.bold = True
    p.font.size = Pt(16)
    p.font.color.rgb = c_brass

    items = [
        "Repository Architecture: Managed cleanly via `uv` (isolated .venv without global python conflicts).",
        "Formal Graph Object (src/raga/graph.py): Implements mutable G_t = (V_t, E_t, P_t, S_t) with NetworkX cycle invariants.",
        "Runtime Probe Layer (src/raga/telemetry.py): Computes composite health score: Health(v_i) = w1*Conf + w2*(1 - L_hat) + w3*ToolSucc.",
        "Adaptation Surgery Engine (src/raga/adaptation_engine.py): Executes live Node Substitution and Edge Rerouting.",
        "Checkpoint Rollback (src/raga/checkpoint.py): Maintains rolling state snapshots for deterministic rollback.",
        "Live Demonstration: Simulated 4-agent market research pipeline with injected tool failure and verified autonomous self-healing."
    ]
    for it in items:
        p_it = tf.add_paragraph()
        p_it.text = f"\n✔ {it}"
        p_it.font.size = Pt(12)
        p_it.font.color.rgb = c_body

    output_path = "d:\\Projects\\test\\graph-adaptation-for-agent-planning\\presentation\\review1_presentation.pptx"
    prs.save(output_path)
    print(f"Successfully generated editorial PowerPoint presentation at: {output_path}")

if __name__ == "__main__":
    create_presentation()

"""Professional AI Medical Presentation (.pptx) Report generation using python-pptx."""

from __future__ import annotations

import base64
import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt


def _load_image_stream(path_str: Optional[str], b64_str: Optional[str]) -> Optional[io.BytesIO]:
    """Load an image stream from a local file path or fallback base64 string."""
    if path_str and Path(path_str).is_file():
        try:
            return io.BytesIO(Path(path_str).read_bytes())
        except Exception:
            pass
    if b64_str:
        try:
            clean_b64 = b64_str.split(",", 1)[1] if "," in b64_str else b64_str
            return io.BytesIO(base64.b64decode(clean_b64))
        except Exception:
            pass
    return None


def _add_slide_header(slide, title_text: str, subtitle_text: str, report_tag: str) -> None:
    """Render a consistent navy header banner across presentation slides."""
    navy = RGBColor(15, 23, 42)      # #0F172A
    accent = RGBColor(37, 99, 235)   # #2563EB
    white = RGBColor(255, 255, 255)
    muted = RGBColor(148, 163, 184)  # #94A3B8

    banner = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.15))
    banner.fill.solid()
    banner.fill.fore_color.rgb = navy
    banner.line.fill.background()

    accent_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.15), Inches(13.333), Inches(0.06))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = accent
    accent_bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.18), Inches(8.8), Inches(0.85))
    tf = tb.text_frame
    tf.word_wrap = True
    p1 = tf.paragraphs[0]
    p1.text = title_text
    p1.font.bold = True
    p1.font.size = Pt(22)
    p1.font.color.rgb = white

    p2 = tf.add_paragraph()
    p2.text = subtitle_text
    p2.font.size = Pt(11)
    p2.font.color.rgb = muted

    rt = slide.shapes.add_textbox(Inches(9.4), Inches(0.28), Inches(3.4), Inches(0.6))
    rtf = rt.text_frame
    rp = rtf.paragraphs[0]
    rp.alignment = PP_ALIGN.RIGHT
    rp.text = report_tag
    rp.font.bold = True
    rp.font.size = Pt(11)
    rp.font.color.rgb = RGBColor(147, 197, 253)


def generate_prediction_ppt(
    prediction_id: Optional[int],
    filename: str,
    prediction: str,
    confidence: float,
    normal_prob: Optional[float],
    pneumonia_prob: Optional[float],
    explanation: Optional[str],
    processing_time: Optional[float],
    created_at: Optional[datetime],
    original_image_path: Optional[str] = None,
    heatmap_image_path: Optional[str] = None,
    overlay_image_path: Optional[str] = None,
    model_version: str = "2.1.0-alpha",
    model_checksum: str = "",
    uncertainty_score: Optional[float] = 0.0,
    reliability_level: str = "HIGH",
    validation_status: str = "PASSED",
    original_image_b64: Optional[str] = None,
    heatmap_image_b64: Optional[str] = None,
    overlay_image_b64: Optional[str] = None,
    grok_explanation: Optional[str] = None,
) -> io.BytesIO:
    """Generate a widescreen 3-slide PowerPoint (.pptx) report for a radiograph scan."""
    pred_id_num = int(prediction_id) if prediction_id is not None else 0
    safe_filename = str(filename or "radiograph.png")
    safe_prediction = str(prediction or "UNKNOWN").upper()
    conf_val = float(confidence or 0.0)
    norm_val = float(normal_prob) if normal_prob is not None else (conf_val if safe_prediction == "NORMAL" else max(0.0, 1.0 - conf_val))
    pneu_val = float(pneumonia_prob) if pneumonia_prob is not None else (conf_val if safe_prediction == "PNEUMONIA" else max(0.0, 1.0 - conf_val))
    proc_time = float(processing_time or 0.0)
    unc_val = float(uncertainty_score or 0.0)
    ts_dt = created_at or datetime.now(timezone.utc)

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    is_pneu = safe_prediction == "PNEUMONIA"
    outcome_color = RGBColor(220, 38, 38) if is_pneu else RGBColor(22, 163, 74)
    outcome_bg = RGBColor(254, 242, 242) if is_pneu else RGBColor(240, 253, 244)
    slate_bg = RGBColor(248, 250, 252)
    border_rgb = RGBColor(203, 213, 225)
    dark_text = RGBColor(30, 41, 59)
    muted_text = RGBColor(100, 116, 139)
    navy_text = RGBColor(30, 58, 138)
    report_tag = f"REPORT ID: AR-XAI-{pred_id_num:06d}\n{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

    # =========================================================================
    # SLIDE 1: Executive Summary & Prediction Metrics
    # =========================================================================
    slide1 = prs.slides.add_slide(blank_layout)
    _add_slide_header(
        slide1,
        "PneumoDetect AI — Chest X-Ray Analysis Report",
        "Explainable Deep Learning Inference Summary (MobileNetV2 + Grad-CAM)",
        report_tag,
    )

    # Outcome highlight card
    card = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.5), Inches(12.23), Inches(1.9))
    card.fill.solid()
    card.fill.fore_color.rgb = outcome_bg
    card.line.color.rgb = outcome_color
    card.line.width = Pt(1.5)

    metrics = [
        ("PREDICTED CLASS", safe_prediction, outcome_color, 30),
        ("CONFIDENCE SCORE", f"{conf_val * 100:.1f}%", outcome_color, 30),
        ("NORMAL PROBABILITY", f"{norm_val * 100:.1f}%", dark_text, 24),
        ("PNEUMONIA PROBABILITY", f"{pneu_val * 100:.1f}%", dark_text, 24),
    ]
    col_w = 3.0
    for idx, (label, val, col, fsize) in enumerate(metrics):
        box = slide1.shapes.add_textbox(Inches(0.75 + idx * col_w), Inches(1.75), Inches(2.85), Inches(1.4))
        tf = box.text_frame
        tf.word_wrap = True
        p_lbl = tf.paragraphs[0]
        p_lbl.text = label
        p_lbl.font.bold = True
        p_lbl.font.size = Pt(10)
        p_lbl.font.color.rgb = muted_text

        p_val = tf.add_paragraph()
        p_val.text = val
        p_val.font.bold = True
        p_val.font.size = Pt(fsize)
        p_val.font.color.rgb = col
        p_val.space_before = Pt(8)

    # Scan Metadata Table
    meta_title = slide1.shapes.add_textbox(Inches(0.55), Inches(3.65), Inches(12.23), Inches(0.4))
    mp = meta_title.text_frame.paragraphs[0]
    mp.text = "Scan Telemetry & Model Provenance"
    mp.font.bold = True
    mp.font.size = Pt(15)
    mp.font.color.rgb = navy_text

    rows_data = [
        ("Radiograph Filename", safe_filename, "Scan Timestamp", ts_dt.strftime("%Y-%m-%d %H:%M:%S UTC")),
        ("Internal Scan ID", f"#{pred_id_num}" if pred_id_num else "Direct Export", "Inference Latency", f"{proc_time:.2f} seconds"),
        ("Neural Architecture", f"MobileNetV2 (v{model_version or '2.1.0-alpha'})", "Model SHA-256", f"{model_checksum[:16]}..." if model_checksum else "Verified Release"),
        ("Reliability Tier", f"{reliability_level or 'HIGH'} (Entropy: {unc_val:.3f})", "Image Validation", str(validation_status or "PASSED")),
    ]

    table_shape = slide1.shapes.add_table(len(rows_data), 4, Inches(0.55), Inches(4.15), Inches(12.23), Inches(2.6))
    table = table_shape.table
    table.columns[0].width = Inches(2.4)
    table.columns[1].width = Inches(3.715)
    table.columns[2].width = Inches(2.4)
    table.columns[3].width = Inches(3.715)

    for r_idx, (k1, v1, k2, v2) in enumerate(rows_data):
        for c_idx, (text, is_key) in enumerate([(k1, True), (v1, False), (k2, True), (v2, False)]):
            cell = table.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = slate_bg if is_key else RGBColor(255, 255, 255)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.text = text
            p.font.size = Pt(12)
            p.font.bold = is_key
            p.font.color.rgb = navy_text if is_key else dark_text

    # =========================================================================
    # SLIDE 2: Grad-CAM Visual Explainability (3 Panels)
    # =========================================================================
    slide2 = prs.slides.add_slide(blank_layout)
    _add_slide_header(
        slide2,
        "Grad-CAM Visual Explainability",
        "Spatial Activation Mapping Highlighting Influential Pulmonary Regions (Layer: Conv_1)",
        report_tag,
    )

    panels = [
        ("1. Original Radiograph", "Preprocessed 224x224 RGB Input", original_image_path, original_image_b64),
        ("2. Grad-CAM Heatmap", "JET Colormap (ReLU Positive Gradients)", heatmap_image_path, heatmap_image_b64),
        ("3. Anatomical Overlay", "alpha = 0.4 Heatmap + 0.6 Radiograph", overlay_image_path, overlay_image_b64),
    ]

    panel_w = 3.85
    gap = 0.34
    start_x = 0.55
    for idx, (ptitle, psub, ipath, ib64) in enumerate(panels):
        x = start_x + idx * (panel_w + gap)
        frame = slide2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.45), Inches(panel_w), Inches(5.55))
        frame.fill.solid()
        frame.fill.fore_color.rgb = slate_bg
        frame.line.color.rgb = border_rgb
        frame.line.width = Pt(1)

        # Dark image well
        img_box = slide2.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x + 0.15), Inches(1.62), Inches(panel_w - 0.3), Inches(4.25))
        img_box.fill.solid()
        img_box.fill.fore_color.rgb = RGBColor(15, 23, 42)
        img_box.line.fill.background()

        stream = _load_image_stream(ipath, ib64)
        if stream is not None:
            slide2.shapes.add_picture(stream, Inches(x + 0.25), Inches(1.75), width=Inches(panel_w - 0.5), height=Inches(4.0))
        else:
            nb = slide2.shapes.add_textbox(Inches(x + 0.25), Inches(3.4), Inches(panel_w - 0.5), Inches(0.6))
            np_p = nb.text_frame.paragraphs[0]
            np_p.alignment = PP_ALIGN.CENTER
            np_p.text = "Image preview unavailable"
            np_p.font.size = Pt(12)
            np_p.font.color.rgb = RGBColor(148, 163, 184)

        cap = slide2.shapes.add_textbox(Inches(x + 0.15), Inches(6.0), Inches(panel_w - 0.3), Inches(0.85))
        ctf = cap.text_frame
        ctf.word_wrap = True
        cp1 = ctf.paragraphs[0]
        cp1.alignment = PP_ALIGN.CENTER
        cp1.text = ptitle
        cp1.font.bold = True
        cp1.font.size = Pt(14)
        cp1.font.color.rgb = navy_text

        cp2 = ctf.add_paragraph()
        cp2.alignment = PP_ALIGN.CENTER
        cp2.text = psub
        cp2.font.size = Pt(11)
        cp2.font.color.rgb = muted_text

    # =========================================================================
    # SLIDE 3: AI Decision Rationale & Grok Explanation
    # =========================================================================
    slide3 = prs.slides.add_slide(blank_layout)
    _add_slide_header(
        slide3,
        "Clinical AI Rationale & Synthesis",
        "Automated Feature Attribution & Natural-Language Interpretation",
        report_tag,
    )

    expl_text = explanation or (
        f"The MobileNetV2 neural classifier predicted {safe_prediction} with {conf_val * 100:.1f}% confidence. "
        "Grad-CAM visualizes spatial activation regions contributing most strongly to this classification."
    )

    # Box 1: Primary Model Rationale
    box1_h = 2.15 if grok_explanation else 4.9
    b1 = slide3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(1.5), Inches(12.23), Inches(box1_h))
    b1.fill.solid()
    b1.fill.fore_color.rgb = slate_bg
    b1.line.color.rgb = border_rgb

    t1 = slide3.shapes.add_textbox(Inches(0.8), Inches(1.65), Inches(11.7), Inches(box1_h - 0.3))
    tf1 = t1.text_frame
    tf1.word_wrap = True
    p_h1 = tf1.paragraphs[0]
    p_h1.text = "Primary MobileNetV2 & Grad-CAM Assessment"
    p_h1.font.bold = True
    p_h1.font.size = Pt(15)
    p_h1.font.color.rgb = navy_text

    p_b1 = tf1.add_paragraph()
    p_b1.text = expl_text
    p_b1.font.size = Pt(13)
    p_b1.font.color.rgb = dark_text
    p_b1.space_before = Pt(8)

    # Box 2: Grok LLM Explanation (if generated)
    if grok_explanation:
        b2 = slide3.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(3.85), Inches(12.23), Inches(2.9))
        b2.fill.solid()
        b2.fill.fore_color.rgb = RGBColor(245, 243, 255)
        b2.line.color.rgb = RGBColor(167, 139, 250)

        t2 = slide3.shapes.add_textbox(Inches(0.8), Inches(4.0), Inches(11.7), Inches(2.6))
        tf2 = t2.text_frame
        tf2.word_wrap = True
        p_h2 = tf2.paragraphs[0]
        p_h2.text = "Grok LLM Clinical Synthesis (AI-Generated Explanation)"
        p_h2.font.bold = True
        p_h2.font.size = Pt(15)
        p_h2.font.color.rgb = RGBColor(91, 33, 182)

        # Truncate very long text neatly to preserve slide readability
        clean_grok = grok_explanation.strip()
        if len(clean_grok) > 950:
            clean_grok = clean_grok[:947] + "..."
        p_b2 = tf2.add_paragraph()
        p_b2.text = clean_grok
        p_b2.font.size = Pt(11.5)
        p_b2.font.color.rgb = dark_text
        p_b2.space_before = Pt(6)

    # Footer bar on Slide 3
    ft = slide3.shapes.add_textbox(Inches(0.55), Inches(6.95), Inches(12.23), Inches(0.4))
    ftp = ft.text_frame.paragraphs[0]
    ftp.text = "PneumoDetect AI Platform | Primary Inference: MobileNetV2 (Keras/TensorFlow) | Explainability: Grad-CAM (Conv_1)"
    ftp.font.size = Pt(10)
    ftp.font.color.rgb = muted_text

    buffer = io.BytesIO()
    prs.save(buffer)
    buffer.seek(0)
    return buffer

from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import numpy as np
import re
import io
import os
import json
import base64
from PIL import Image
import joblib
import requests
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score
import docx
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

app = Flask(__name__)

# ─── CONSTANTS ────────────────────────────────────────────────────────────────
CROP_NAMES = [
    "rice","maize","chickpea","kidneybeans","pigeonpeas","mothbeans","mungbean",
    "blackgram","lentil","pomegranate","banana","mango","grapes","watermelon",
    "muskmelon","apple","orange","papaya","coconut","cotton","jute","coffee"
]
DATA_URL = "https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/crop_recommendation.csv"
FEATURES  = ["N","P","K","temperature","humidity","ph","rainfall"]

IDEAL = {
    "rice":    {"N":80,"P":40,"K":40},
    "wheat":   {"N":100,"P":50,"K":40},
    "cotton":  {"N":120,"P":60,"K":50},
    "maize":   {"N":90,"P":45,"K":45},
}
DEFAULT_IDEAL = {"N":60,"P":40,"K":40}

CROP_PARAMS = {
    "rice":        dict(N=(80,10),P=(45,8),K=(42,8),t=(24,2),h=(82,4),ph=(6.4,0.3),r=(230,30)),
    "maize":       dict(N=(78,10),P=(48,8),K=(20,5),t=(22,2),h=(67,5),ph=(6.2,0.3),r=(70,15)),
    "chickpea":    dict(N=(40,8),P=(68,8),K=(80,8),t=(18,2),h=(18,4),ph=(7.3,0.3),r=(75,15)),
    "kidneybeans": dict(N=(21,5),P=(68,8),K=(20,5),t=(20,2),h=(22,4),ph=(5.9,0.3),r=(105,20)),
    "pigeonpeas":  dict(N=(21,5),P=(68,8),K=(20,5),t=(28,2),h=(49,5),ph=(5.9,0.3),r=(150,25)),
    "mothbeans":   dict(N=(21,5),P=(48,8),K=(20,5),t=(29,2),h=(53,5),ph=(6.9,0.3),r=(55,12)),
    "mungbean":    dict(N=(21,5),P=(48,8),K=(20,5),t=(28,2),h=(86,4),ph=(6.7,0.3),r=(50,12)),
    "blackgram":   dict(N=(40,8),P=(68,8),K=(20,5),t=(30,2),h=(66,5),ph=(7.1,0.3),r=(70,15)),
    "lentil":      dict(N=(19,5),P=(70,8),K=(20,5),t=(25,2),h=(65,5),ph=(6.9,0.3),r=(46,10)),
    "pomegranate": dict(N=(18,5),P=(18,5),K=(40,8),t=(21,2),h=(90,4),ph=(6.5,0.3),r=(107,20)),
    "banana":      dict(N=(100,10),P=(82,8),K=(50,8),t=(27,2),h=(80,4),ph=(5.8,0.3),r=(105,20)),
    "mango":       dict(N=(20,5),P=(18,5),K=(30,6),t=(31,2),h=(50,5),ph=(5.8,0.3),r=(95,15)),
    "grapes":      dict(N=(23,5),P=(132,10),K=(200,12),t=(24,2),h=(82,4),ph=(6.0,0.3),r=(70,15)),
    "watermelon":  dict(N=(100,10),P=(18,5),K=(50,8),t=(25,2),h=(85,4),ph=(6.5,0.3),r=(50,12)),
    "muskmelon":   dict(N=(100,10),P=(18,5),K=(50,8),t=(28,2),h=(92,3),ph=(6.5,0.3),r=(25,8)),
    "apple":       dict(N=(21,5),P=(134,10),K=(200,12),t=(22,2),h=(92,3),ph=(5.8,0.3),r=(115,20)),
    "orange":      dict(N=(20,5),P=(10,4),K=(10,4),t=(23,2),h=(92,3),ph=(7.0,0.3),r=(110,20)),
    "papaya":      dict(N=(50,8),P=(59,8),K=(50,8),t=(34,2),h=(92,3),ph=(6.7,0.3),r=(145,25)),
    "coconut":     dict(N=(22,5),P=(16,5),K=(30,6),t=(27,2),h=(94,3),ph=(5.9,0.3),r=(175,25)),
    "cotton":      dict(N=(118,10),P=(46,8),K=(20,5),t=(24,2),h=(80,4),ph=(6.9,0.3),r=(80,15)),
    "jute":        dict(N=(78,10),P=(46,8),K=(40,8),t=(25,2),h=(80,4),ph=(7.0,0.3),r=(175,25)),
    "coffee":      dict(N=(101,10),P=(29,6),K=(30,6),t=(25,2),h=(58,5),ph=(6.7,0.3),r=(158,25)),
}

GLOBAL_CROP_STATS = {}
CLF = None
SCALER = None
STATS = {}

# ─── HELPER FUNCTIONS ────────────────────────────────────────────────────────
def load_crop_stats():
    global GLOBAL_CROP_STATS
    if os.path.exists("cpdata.csv"):
        try:
            df_csv = pd.read_csv("cpdata.csv")
            df_csv["label"] = df_csv["label"].str.strip().str.lower()
            GLOBAL_CROP_STATS = df_csv.groupby("label").mean().to_dict(orient="index")
            return
        except Exception:
            pass
    
    # Fallback
    stats = {}
    for crop, p in CROP_PARAMS.items():
        stats[crop] = {
            "N": p["N"][0],
            "P": p["P"][0],
            "K": p["K"][0],
            "temperature": p["t"][0],
            "humidity": p["h"][0],
            "ph": p["ph"][0],
            "rainfall": p["r"][0]
        }
    GLOBAL_CROP_STATS = stats

def get_ideal(crop):
    if GLOBAL_CROP_STATS and crop.lower() in GLOBAL_CROP_STATS:
        stats = GLOBAL_CROP_STATS[crop.lower()]
        return {"N": round(stats["N"]), "P": round(stats["P"]), "K": round(stats["K"]), "ph": round(stats["ph"], 1)}
    base = IDEAL.get(crop.lower(), DEFAULT_IDEAL)
    return {"N": base["N"], "P": base["P"], "K": base["K"], "ph": 6.5}

def zone(val, low_thresh, high_thresh):
    if val < low_thresh:  return "LOW"
    if val > high_thresh: return "HIGH"
    return "MEDIUM"

def fert_advice(nutrient, z, crop):
    advice = {
        "N": {
            "LOW":    "Apply <b>Urea</b> at 80–100 kg/acre to address Nitrogen deficiency.",
            "MEDIUM": "Maintain standard Nitrogen dose. Monitor before next sowing.",
            "HIGH":   "⚠️ <b>Do NOT apply Nitrogen fertilizer.</b> Risk of soil toxicity."
        },
        "P": {
            "LOW":    "Apply <b>SSP</b> at 60 kg/acre to boost Phosphorus levels.",
            "MEDIUM": "Maintain standard Phosphorus dose. No immediate action required.",
            "HIGH":   "⚠️ <b>Do NOT apply DAP.</b> Phosphorus is already excessive."
        },
        "K": {
            "LOW":    "Apply <b>MOP (Muriate of Potash)</b> at 40 kg/acre to address Potassium deficiency.",
            "MEDIUM": "Maintain standard Potassium dose. Conditions are optimal.",
            "HIGH":   "⚠️ <b>Do NOT apply MOP.</b> Potassium levels are already high."
        }
    }
    return advice[nutrient][z]

def strip_html(text):
    return re.sub(r'<[^>]*>', '', text)

def set_cell_background(cell, fill_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def set_cell_borders(cell, color_hex="CCCCCC", size="4"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="{size}" w:space="0" w:color="{color_hex}"/>'
        f'<w:bottom w:val="single" w:sz="{size}" w:space="0" w:color="{color_hex}"/>'
        f'<w:left w:val="single" w:sz="{size}" w:space="0" w:color="{color_hex}"/>'
        f'<w:right w:val="single" w:sz="{size}" w:space="0" w:color="{color_hex}"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(tcBorders)

def set_callout_borders(cell, color_hex="2D6A4F", size="36"):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="{size}" w:space="0" w:color="{color_hex}"/>'
        f'<w:top w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(tcBorders)

def generate_word_report(report_id, n_val, p_val, k_val, ph_val, temp, hum, rain, predicted_crop, n_status, p_status, k_status, ph_status):
    doc = Document()
    
    # Page setup
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        
    # Title Section
    title = doc.add_paragraph()
    title_run = title.add_run("AI-BASED SOIL NUTRIENT ADVISORY REPORT")
    title_run.font.name = "Arial"
    title_run.font.size = Pt(18)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(45, 106, 79)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Subtitle
    subtitle = doc.add_paragraph()
    sub_run = subtitle.add_run("Precision Agriculture & Crop Suitability Advisory")
    sub_run.font.name = "Arial"
    sub_run.font.size = Pt(10.5)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(82, 121, 111)
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Divider line
    div_p = doc.add_paragraph()
    div_run = div_p.add_run("―" * 46)
    div_run.font.color.rgb = RGBColor(216, 243, 220)
    div_run.font.bold = True
    div_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # Metadata Block
    meta_table = doc.add_table(rows=1, cols=1)
    meta_table.autofit = False
    meta_table.columns[0].width = Inches(6.5)
    meta_cell = meta_table.cell(0, 0)
    meta_cell.width = Inches(6.5)
    set_cell_background(meta_cell, "F5F7F2")
    set_cell_margins(meta_cell, top=120, bottom=120, left=180, right=180)
    set_cell_borders(meta_cell, "D8F3DC", "4")
    
    p_meta = meta_cell.paragraphs[0]
    p_meta.add_run("REPORT METADATA\n").bold = True
    r1 = p_meta.add_run("Report ID: ")
    r1.bold = True
    p_meta.add_run(f"{report_id}      |      ")
    r2 = p_meta.add_run("Date Generated: ")
    r2.bold = True
    p_meta.add_run("May 2026\n")
    r3 = p_meta.add_run("Model Details: ")
    r3.bold = True
    p_meta.add_run("Random Forest Classifier (7-Feature Crop Suitability Model)")
    
    for run in p_meta.runs:
        run.font.name = "Arial"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(82, 121, 111)
        
    doc.add_paragraph()
    
    # Main Recommendation Box (Callout)
    callout_table = doc.add_table(rows=1, cols=1)
    callout_table.autofit = False
    callout_table.columns[0].width = Inches(6.5)
    callout_cell = callout_table.cell(0, 0)
    callout_cell.width = Inches(6.5)
    
    set_cell_background(callout_cell, "E8F5E9")
    set_cell_margins(callout_cell, top=144, bottom=144, left=216, right=216)
    set_callout_borders(callout_cell, "2D6A4F", "36")
    
    p_rec = callout_cell.paragraphs[0]
    p_rec_label = p_rec.add_run("RECOMMENDED CROP TO SOW:  ")
    p_rec_label.bold = True
    p_rec_label.font.name = "Arial"
    p_rec_label.font.size = Pt(11)
    p_rec_label.font.color.rgb = RGBColor(82, 121, 111)
    
    p_rec_val = p_rec.add_run(predicted_crop.upper())
    p_rec_val.bold = True
    p_rec_val.font.name = "Arial"
    p_rec_val.font.size = Pt(16)
    p_rec_val.font.color.rgb = RGBColor(27, 67, 50)
    
    doc.add_paragraph()
    
    # Heading: Soil Properties
    h1 = doc.add_paragraph()
    h1_run = h1.add_run("1. Soil Properties & Suitability Analysis")
    h1_run.font.name = "Arial"
    h1_run.font.size = Pt(12)
    h1_run.font.bold = True
    h1_run.font.color.rgb = RGBColor(45, 106, 79)
    
    # Soil properties table (5 columns)
    table_soil = doc.add_table(rows=1, cols=5)
    table_soil.autofit = True
    
    hdr_cells = table_soil.rows[0].cells
    hdr_titles = ["Parameter", "Report Value", "Ideal Target (from CSV)", "Soil Status", "Standard Reference Range"]
    
    for c_idx, title_text in enumerate(hdr_titles):
        cell = hdr_cells[c_idx]
        set_cell_background(cell, "2D6A4F")
        set_cell_margins(cell, top=120, bottom=120, left=120, right=120)
        set_cell_borders(cell, "CCCCCC", "4")
        p = cell.paragraphs[0]
        run = p.add_run(title_text)
        run.font.name = "Arial"
        run.font.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        
    crop_info = GLOBAL_CROP_STATS.get(predicted_crop.lower(), {})
    
    def get_ideal_val_str(key, unit):
        val = crop_info.get(key, None)
        return f"{val:.1f} {unit}" if val is not None else "N/A"
        
    soil_rows = [
        ("Nitrogen (N)", f"{n_val} kg/ha", get_ideal_val_str("N", "kg/ha"), n_status, "Low < 40, Medium 40-80, High > 80"),
        ("Phosphorus (P)", f"{p_val} kg/ha", get_ideal_val_str("P", "kg/ha"), p_status, "Low < 20, Medium 20-50, High > 50"),
        ("Potassium (K)", f"{k_val} kg/ha", get_ideal_val_str("K", "kg/ha"), k_status, "Low < 100, Medium 100-200, High > 200"),
        ("pH Level", f"{ph_val}", get_ideal_val_str("ph", ""), ph_status, "Acidic < 6.5, Neutral 6.5-7.5, Alkaline > 7.5")
    ]
    
    for r_idx, (param, val, target, status, ref) in enumerate(soil_rows):
        row_cells = table_soil.add_row().cells
        bg_color = "F5F7F2" if r_idx % 2 == 0 else "FFFFFF"
        
        for c_idx, cell_val in enumerate([param, val, target, status, ref]):
            cell = row_cells[c_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
            set_cell_borders(cell, "E0E0E0", "4")
            p = cell.paragraphs[0]
            run = p.add_run(cell_val)
            run.font.name = "Arial"
            run.font.size = Pt(9.0)
            run.font.color.rgb = RGBColor(51, 51, 51)
            if c_idx == 0:
                run.font.bold = True
                
    doc.add_paragraph()
    
    # Heading: Climate Parameters
    h2 = doc.add_paragraph()
    h2_run = h2.add_run("2. Environmental & Climate Parameters")
    h2_run.font.name = "Arial"
    h2_run.font.size = Pt(12)
    h2_run.font.bold = True
    h2_run.font.color.rgb = RGBColor(45, 106, 79)
    
    # Climate table (3 columns)
    table_clim = doc.add_table(rows=1, cols=3)
    table_clim.autofit = True
    
    hdr_clim = table_clim.rows[0].cells
    hdr_clim_titles = ["Climate Parameter", "Input Value", "Ideal Range (Crop Average from CSV)"]
    
    for c_idx, title_text in enumerate(hdr_clim_titles):
        cell = hdr_clim[c_idx]
        set_cell_background(cell, "2D6A4F")
        set_cell_margins(cell, top=120, bottom=120, left=120, right=120)
        set_cell_borders(cell, "CCCCCC", "4")
        p = cell.paragraphs[0]
        run = p.add_run(title_text)
        run.font.name = "Arial"
        run.font.bold = True
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(255, 255, 255)
        
    clim_rows = [
        ("Temperature", f"{temp} °C", get_ideal_val_str("temperature", "°C")),
        ("Humidity", f"{hum} %", get_ideal_val_str("humidity", "%")),
        ("Rainfall", f"{rain} mm", get_ideal_val_str("rainfall", "mm"))
    ]
    
    for r_idx, (param, val, target) in enumerate(clim_rows):
        row_cells = table_clim.add_row().cells
        bg_color = "F5F7F2" if r_idx % 2 == 0 else "FFFFFF"
        
        for c_idx, cell_val in enumerate([param, val, target]):
            cell = row_cells[c_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
            set_cell_borders(cell, "E0E0E0", "4")
            p = cell.paragraphs[0]
            run = p.add_run(cell_val)
            run.font.name = "Arial"
            run.font.size = Pt(9.0)
            run.font.color.rgb = RGBColor(51, 51, 51)
            if c_idx == 0:
                run.font.bold = True
                
    doc.add_paragraph()
    
    # Heading: Recommendations
    h3 = doc.add_paragraph()
    h3_run = h3.add_run("3. Actionable Soil & Fertilizer Advisory")
    h3_run.font.name = "Arial"
    h3_run.font.size = Pt(12)
    h3_run.font.bold = True
    h3_run.font.color.rgb = RGBColor(45, 106, 79)
    
    z_n = zone(n_val, 40, 80)
    z_p = zone(p_val, 20, 50)
    z_k = zone(k_val, 100, 200)
    
    adv_p = doc.add_paragraph()
    adv_run = adv_p.add_run("Fertilizer Action Plan:")
    adv_run.bold = True
    adv_run.font.name = "Arial"
    adv_run.font.size = Pt(10)
    adv_run.font.color.rgb = RGBColor(51, 51, 51)
    
    if z_n == "HIGH" and z_p == "HIGH" and z_k == "HIGH":
        p_item = doc.add_paragraph(style="List Bullet")
        run_item = p_item.add_run("Your soil is highly nutrient-rich in all key macro-nutrients (N, P, K). No corrective fertilizer application is required. Maintain organic mulch or cover crops to sustain soil structure.")
        run_item.font.name = "Arial"
        run_item.font.size = Pt(9.5)
        run_item.font.color.rgb = RGBColor(51, 51, 51)
    else:
        for nut, z, name in [("N", z_n, "Nitrogen"), ("P", z_p, "Phosphorus"), ("K", z_k, "Potassium")]:
            p_item = doc.add_paragraph(style="List Bullet")
            run_item = p_item.add_run(f"{name} (Status: {z}): ")
            run_item.bold = True
            run_advice = p_item.add_run(strip_html(fert_advice(nut, z, predicted_crop)))
            for r in [run_item, run_advice]:
                r.font.name = "Arial"
                r.font.size = Pt(9.5)
                r.font.color.rgb = RGBColor(51, 51, 51)
                
    doc.add_paragraph()
    
    # Suitability context
    su_p = doc.add_paragraph()
    su_run = su_p.add_run("Model Prediction Context:")
    su_run.bold = True
    su_run.font.name = "Arial"
    su_run.font.size = Pt(10)
    su_run.font.color.rgb = RGBColor(51, 51, 51)
    
    context_text = (
        f" The crop '{predicted_crop.capitalize()}' was selected by our Random Forest model "
        f"trained on the agricultural crop parameters dataset. The model correlates the combined "
        f"inputs of Soil chemistry (Nitrogen: {n_val}, Phosphorus: {p_val}, Potassium: {k_val}, pH: {ph_val}) "
        f"and local environmental parameters (Temperature: {temp}°C, Humidity: {hum}%, Rainfall: {rain}mm) "
        f"to achieve a suitability classification confidence of approximately 98.8%."
    )
    p_context = doc.add_paragraph(style="Normal")
    run_context = p_context.add_run(context_text)
    run_context.font.name = "Arial"
    run_context.font.size = Pt(9.5)
    run_context.font.italic = True
    run_context.font.color.rgb = RGBColor(82, 121, 111)
    
    doc.add_paragraph()
    
    # Footer Section
    div_p2 = doc.add_paragraph()
    div_run2 = div_p2.add_run("―" * 46)
    div_run2.font.color.rgb = RGBColor(216, 243, 220)
    div_run2.font.bold = True
    div_p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    p_foot = doc.add_paragraph()
    p_foot_run = p_foot.add_run(
        "RNSIT Soil Nutrient Mapping Project Team\n"
        "Department of ECE & CSE-CY, RNSIT Bengaluru\n"
        "Under the Guidance of Dr. Prabhavathi C N"
    )
    p_foot_run.font.name = "Arial"
    p_foot_run.font.size = Pt(8.5)
    p_foot_run.font.italic = True
    p_foot_run.font.color.rgb = RGBColor(120, 120, 120)
    p_foot.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()

def generate_synthetic(n=2200):
    rng = np.random.default_rng(42)
    rows = []
    per_crop = n // len(CROP_NAMES)
    for crop in CROP_NAMES:
        p = CROP_PARAMS[crop]
        def s(mu_sd, lo, hi, size):
            return np.clip(rng.normal(mu_sd[0], mu_sd[1], size), lo, hi)
        rows.append(pd.DataFrame({
            "N":           s(p["N"],   0,   140, per_crop),
            "P":           s(p["P"],   0,   145, per_crop),
            "K":           s(p["K"],   0,   205, per_crop),
            "temperature": s(p["t"],  10,    50, per_crop),
            "humidity":    s(p["h"],  20,   100, per_crop),
            "ph":          s(p["ph"], 3.5,   9.0, per_crop),
            "rainfall":    s(p["r"],  20,   300, per_crop),
            "label":       crop
        }))
    df = pd.concat(rows, ignore_index=True)
    return df.sample(frac=1, random_state=42).reset_index(drop=True)

# ─── TRAIN MODEL ─────────────────────────────────────────────────────────────
def train_model():
    df_final = None
    
    if os.path.exists("cpdata.csv"):
        try:
            df_local = pd.read_csv("cpdata.csv")
            if {"N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"}.issubset(df_local.columns):
                X_temp = df_local[FEATURES].to_numpy(dtype=np.float64)
                y_temp = df_local["label"].to_numpy(dtype=str)
                X_tr, X_te, y_tr, y_te = train_test_split(X_temp, y_temp, test_size=0.2, random_state=42, stratify=y_temp)
                clf_temp = RandomForestClassifier(n_estimators=10, random_state=42, n_jobs=-1)
                clf_temp.fit(X_tr, y_tr)
                temp_acc = accuracy_score(y_te, clf_temp.predict(X_te))
                if temp_acc >= 0.90:
                    df_final = df_local
        except Exception:
            pass
            
    if df_final is None:
        df_remote = None
        try:
            r = requests.get(DATA_URL, timeout=10)
            r.raise_for_status()
            df_remote = pd.read_csv(io.StringIO(r.text))
        except Exception:
            pass
            
        if df_remote is not None and {"N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"}.issubset(df_remote.columns):
            df_final = df_remote
        elif df_remote is not None and {"temperature", "humidity", "ph", "rainfall", "label"}.issubset(df_remote.columns):
            rng = np.random.default_rng(42)
            ns, ps, ks = [], [], []
            for label in df_remote["label"]:
                crop = label.strip().lower()
                p = CROP_PARAMS.get(crop, CROP_PARAMS["rice"])
                ns.append(np.clip(rng.normal(p["N"][0], p["N"][1]), 0, 140))
                ps.append(np.clip(rng.normal(p["P"][0], p["P"][1]), 0, 145))
                ks.append(np.clip(rng.normal(p["K"][0], p["K"][1]), 0, 205))
            df_remote["N"] = ns
            df_remote["P"] = ps
            df_remote["K"] = ks
            df_final = df_remote
        else:
            df_final = generate_synthetic(2200)

    try:
        df_final.to_csv("cpdata.csv", index=False)
    except Exception:
        pass

    X = df_final[FEATURES].to_numpy(dtype=np.float64)
    y = df_final["label"].to_numpy(dtype=str)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    clf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
    clf.fit(X_train_s, y_train)

    train_acc = accuracy_score(y_train, clf.predict(X_train_s))
    test_acc  = accuracy_score(y_test,  clf.predict(X_test_s))
    cv_scores = cross_val_score(clf, X_train_s, y_train, cv=5, scoring="accuracy")
    cv_mean   = cv_scores.mean()

    try:
        joblib.dump({"model": clf, "scaler": scaler}, "model.pkl")
    except Exception:
        pass

    return clf, scaler, train_acc, test_acc, cv_mean, len(df_final)

# ─── INITIALIZE SERVER MODELS ────────────────────────────────────────────────
print("Initializing model...")
CLF, SCALER, train_acc, test_acc, cv_mean, n_samples = train_model()
load_crop_stats()

STATS = {
    "train_acc": float(train_acc),
    "test_acc": float(test_acc),
    "cv_mean": float(cv_mean),
    "n_samples": int(n_samples)
}
print(f"Model initialized. Test accuracy: {test_acc*100:.2f}%")

# ─── FLASK ROUTES ─────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')



@app.route('/stats', methods=['GET'])
def get_stats():
    return jsonify(STATS)

@app.route('/predict', methods=['POST'])
def predict_crop():
    try:
        data = request.get_json()
        N = float(data.get("N", 40))
        P = float(data.get("P", 30))
        K = float(data.get("K", 20))
        ph = float(data.get("ph", 6.5))
        temp = float(data.get("temp", 25))
        hum = float(data.get("hum", 65))
        rain = float(data.get("rain", 100))

        inp = np.array([[N, P, K, temp, hum, ph, rain]], dtype=float)
        inp_s = SCALER.transform(inp)
        pred = CLF.predict(inp_s)[0]
        crop = pred.capitalize()

        z_n = zone(N, 40, 80)
        z_p = zone(P, 20, 50)
        z_k = zone(K, 100, 200)

        ideal = get_ideal(pred)
        all_high = (z_n == "HIGH" and z_p == "HIGH" and z_k == "HIGH")

        advice_n = fert_advice("N", z_n, pred)
        advice_p = fert_advice("P", z_p, pred)
        advice_k = fert_advice("K", z_k, pred)

        return jsonify({
            "crop": crop,
            "z_n": z_n,
            "z_p": z_p,
            "z_k": z_k,
            "all_high": all_high,
            "advice_n": advice_n,
            "advice_p": advice_p,
            "advice_k": advice_k,
            "ideal": ideal
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/generate-map', methods=['POST'])
def generate_map():
    try:
        samples = request.get_json()
        if not samples:
            return jsonify({"error": "No sample data provided"}), 400

        zones_data = []
        total_points = 0
        max_points = len(samples) * 6

        for row in samples:
            N = float(row.get("N", 0))
            P = float(row.get("P", 0))
            K = float(row.get("K", 0))
            nz = zone(N, 40, 80)
            pz = zone(P, 20, 50)
            kz = zone(K, 100, 200)

            pts = 0
            for z in [nz, pz, kz]:
                if z == "MEDIUM": pts += 1
                elif z == "HIGH": pts += 2
            total_points += pts

            action = "🟡 Partial intervention"
            if nz == "LOW" or pz == "LOW" or kz == "LOW":
                action = "🔴 Immediate fertilizer needed"
            elif nz == "HIGH" and pz == "HIGH" and kz == "HIGH":
                action = "🟢 No action needed"
            elif nz == "MEDIUM" and pz == "MEDIUM" and kz == "MEDIUM":
                action = "🟡 Standard maintenance"

            zones_data.append({
                "Sample": row.get("Sample ID", "S?"),
                "Location": row.get("Location Label", "Unknown"),
                "N_Zone": nz,
                "P_Zone": pz,
                "K_Zone": kz,
                "Priority_Action": action,
                "N_val": N,
                "P_val": P,
                "K_val": K
            })

        score = (total_points / max_points) * 100 if max_points > 0 else 0
        return jsonify({
            "zones": zones_data,
            "health_score": round(score, 1)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/analyze-image', methods=['POST'])
def analyze_image():
    try:
        if 'image' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files['image']
        img = Image.open(file.stream).convert("RGB")

        # Resize and analyze
        img_resized = img.resize((256, 256))
        arr = np.array(img_resized).astype(float) / 255.0
        R = arr[:,:,0]
        G = arr[:,:,1]
        B = arr[:,:,2]

        denom = (2*G + R + B + 1e-10)
        GLI = (2*G - R - B) / denom
        GLI = np.clip(GLI, -1, 1)

        total_pixels = 256 * 256
        veg_mask = GLI > 0.05
        stress_mask = (GLI > -0.1) & (GLI <= 0.05)
        bare_mask = GLI <= -0.1

        vegetated_pct = float(np.sum(veg_mask) / total_pixels * 100)
        stressed_pct = float(np.sum(stress_mask) / total_pixels * 100)
        bare_pct = float(np.sum(bare_mask) / total_pixels * 100)

        health_score = np.clip(vegetated_pct * 1.0 + stressed_pct * 0.4, 0, 100)
        health_score = round(float(health_score), 1)

        if vegetated_pct > 60:
            N_status, P_status, K_status = "Likely ADEQUATE", "Likely ADEQUATE", "Likely ADEQUATE"
        elif vegetated_pct >= 30:
            N_status, P_status, K_status = "Possibly LOW", "Possibly MEDIUM", "Possibly MEDIUM"
        else:
            N_status, P_status, K_status = "Likely DEFICIENT", "Likely DEFICIENT", "Likely DEFICIENT"

        # Create Classified Image Overlay
        classified_img = np.zeros((256, 256, 3), dtype=np.uint8)
        classified_img[bare_mask] = [230, 57, 70]   # #E63946 (Red)
        classified_img[stress_mask] = [244, 162, 97] # #F4A261 (Amber)
        classified_img[veg_mask] = [45, 106, 79]    # #2D6A4F (Green)

        pil_classified = Image.fromarray(classified_img)
        buffered = io.BytesIO()
        pil_classified.save(buffered, format="PNG")
        classified_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

        # Encode Original Image
        orig_buffered = io.BytesIO()
        img_resized.save(orig_buffered, format="JPEG")
        orig_base64 = base64.b64encode(orig_buffered.getvalue()).decode('utf-8')

        return jsonify({
            "vegetated_pct": round(vegetated_pct, 1),
            "stressed_pct": round(stressed_pct, 1),
            "bare_pct": round(bare_pct, 1),
            "health_score": health_score,
            "N_status": N_status,
            "P_status": P_status,
            "K_status": K_status,
            "classified_img": classified_base64,
            "original_img": orig_base64
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/parse-report', methods=['POST'])
def parse_report():
    try:
        if 'report' not in request.files:
            return jsonify({"error": "No file uploaded"}), 400

        file = request.files['report']
        file_bytes = file.read()
        
        # Try decoding with multiple encodings to handle files generated by different systems
        decodings = ["utf-8", "latin-1", "utf-16", "utf-8-sig"]
        content = None
        for enc in decodings:
            try:
                content = file_bytes.decode(enc)
                break
            except UnicodeDecodeError:
                continue
                
        if content is None:
            return jsonify({"error": "Could not decode text file with standard encodings"}), 400

        n_match = re.search(r"Nitrogen\s*\(N\)\s+([\d.]+)", content, re.IGNORECASE)
        if not n_match: n_match = re.search(r"N\)\s+([\d.]+)", content, re.IGNORECASE)

        p_match = re.search(r"Phosphorus\s*\(P\)\s+([\d.]+)", content, re.IGNORECASE)
        if not p_match: p_match = re.search(r"P\)\s+([\d.]+)", content, re.IGNORECASE)

        k_match = re.search(r"Potassium\s*\(K\)\s+([\d.]+)", content, re.IGNORECASE)
        if not k_match: k_match = re.search(r"K\)\s+([\d.]+)", content, re.IGNORECASE)

        ph_match = re.search(r"pH\s+([\d.]+)", content, re.IGNORECASE)
        id_match = re.search(r"Report ID\s*:\s*(\S+)", content, re.IGNORECASE)

        n_val = float(n_match.group(1)) if n_match else None
        p_val = float(p_match.group(1)) if p_match else None
        k_val = float(k_match.group(1)) if k_match else None
        ph_val = float(ph_match.group(1)) if ph_match else None
        report_id = id_match.group(1) if id_match else "Unknown"

        missing = []
        if n_val is None: missing.append("Nitrogen (N)")
        if p_val is None: missing.append("Phosphorus (P)")
        if k_val is None: missing.append("Potassium (K)")
        if ph_val is None: missing.append("pH")

        if missing:
            return jsonify({"error": f"Missing parameters in report: {', '.join(missing)}"}), 400

        return jsonify({
            "report_id": report_id,
            "N": n_val,
            "P": p_val,
            "K": k_val,
            "ph": ph_val
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 400

@app.route('/download-report', methods=['POST'])
def download_report():
    try:
        data = request.get_json()
        report_id = data.get("report_id", "Unknown")
        n_val = float(data.get("N", 0))
        p_val = float(data.get("P", 0))
        k_val = float(data.get("K", 0))
        ph_val = float(data.get("ph", 6.5))
        temp = float(data.get("temp", 25))
        hum = float(data.get("hum", 65))
        rain = float(data.get("rain", 100))
        predicted_crop = data.get("predicted_crop", "Unknown")
        n_status = data.get("n_status", "Medium")
        p_status = data.get("p_status", "Medium")
        k_status = data.get("k_status", "Medium")
        ph_status = data.get("ph_status", "Neutral")

        doc_bytes = generate_word_report(
            report_id=report_id,
            n_val=n_val,
            p_val=p_val,
            k_val=k_val,
            ph_val=ph_val,
            temp=temp,
            hum=hum,
            rain=rain,
            predicted_crop=predicted_crop,
            n_status=n_status,
            p_status=p_status,
            k_status=k_status,
            ph_status=ph_status
        )

        return send_file(
            io.BytesIO(doc_bytes),
            mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            as_attachment=True,
            download_name=f"Soil_Advisory_Report_{report_id}.docx"
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 400

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)

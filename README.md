# AI-Based Soil Nutrient Mapping System

A premium Flask-based web application for crop recommendation, soil nutrient mapping, drone/satellite field image analysis (RGB vegetation/soil indexing), and soil health card report parsing with MS Word document generation.

## 🌿 Project Background
This is the Phase-II review project for the Department of ECE & CSE-CY, RNSIT Bengaluru, supervised by Dr. Prabhavathi C N.

## 🚀 Features

1. **🔬 Crop Analyzer**: Single-point crop suitability predictor using a local Random Forest Classifier trained on Kaggle's `cpdata.csv` (7 features: N, P, K, pH, temp, humidity, rainfall). Includes interactive range sliders and a dynamic Chart.js comparison chart.
2. **🗺️ Nutrient Zone Map**: Multi-sample spatial mapping of Nitrogen (N), Phosphorus (P), and Potassium (K) with dynamic CSS grid cells color-coded by value thresholds (LOW, MEDIUM, HIGH) and prioritization actions.
3. **🛰️ Satellite & Drone Analyzer**: Field drone/satellite image analyzer using computer vision (GLI/ExG indices) to identify healthy vs. stressed vegetation and bare soil, and estimate macro-nutrient adequacy from biomass density.
4. **📋 Soil Report Advisor**: Drag-and-drop parser for Karnataka Soil Health Card text reports. Parses parameters with regex, provides adjustable environmental sliders for sensitivity analysis, and generates a formatted, corporate-styled Word Document (`.docx`) using `python-docx` for local download.

---

## 💻 Local Setup & Running

1. **Prerequisites**:
   Ensure you have Python 3.9+ installed on your system.

2. **Clone the Repository**:
   ```bash
   git clone <your-repository-url>
   cd IDP
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Application**:
   ```bash
   python app.py
   ```
   Open your browser and navigate to `http://127.0.0.1:5000`.

*Note: The machine learning model (`model.pkl`) and scaled metrics are trained and saved automatically on startup using the local `cpdata.csv` dataset, meaning no large model files need to be committed to Git.*

---

## 🌐 Deploying to Render (For Public Link)

You can deploy this application for free on **Render.com** to obtain a public sharing link:

### Option 1: 1-Click Deployment (Recommended)
This repository includes a `render.yaml` blueprint file. Render will automatically read this file to set up the build and start commands.
1. Log in to [Render](https://render.com/).
2. Click **New** -> **Blueprint**.
3. Connect your GitHub repository.
4. Render will auto-detect the service definition and start the deployment process.

### Option 2: Manual Web Service Setup
If you prefer to configure the service manually on Render:
1. Click **New** -> **Web Service**.
2. Connect your GitHub repository.
3. Configure the following settings:
   - **Language / Runtime**: `Python`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
4. Under **Advanced**, add the following environment variables (optional):
   - `PYTHON_VERSION`: `3.10.12`
   - `PORT`: `5000` (or leave default, Render binds to port automatically)
5. Click **Deploy Web Service**.

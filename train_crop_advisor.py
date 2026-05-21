import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import joblib

# 1. Define crop names and synthetic generator as fallback
CROP_NAMES = [
    "rice","maize","chickpea","kidneybeans","pigeonpeas","mothbeans","mungbean",
    "blackgram","lentil","pomegranate","banana","mango","grapes","watermelon",
    "muskmelon","apple","orange","papaya","coconut","cotton","jute","coffee"
]

CROP_PARAMS = {
    "rice":        dict(N=(80,10),P=(45,8),K=(42,8),ph=(6.4,0.3)),
    "maize":       dict(N=(78,10),P=(48,8),K=(20,5),ph=(6.2,0.3)),
    "chickpea":    dict(N=(40,8),P=(68,8),K=(80,8),ph=(7.3,0.3)),
    "kidneybeans": dict(N=(21,5),P=(68,8),K=(20,5),ph=(5.9,0.3)),
    "pigeonpeas":  dict(N=(21,5),P=(68,8),K=(20,5),ph=(5.9,0.3)),
    "mothbeans":   dict(N=(21,5),P=(48,8),K=(20,5),ph=(6.9,0.3)),
    "mungbean":    dict(N=(21,5),P=(48,8),K=(20,5),ph=(6.7,0.3)),
    "blackgram":   dict(N=(40,8),P=(68,8),K=(20,5),ph=(7.1,0.3)),
    "lentil":      dict(N=(19,5),P=(70,8),K=(20,5),ph=(6.9,0.3)),
    "pomegranate": dict(N=(18,5),P=(18,5),K=(40,8),ph=(6.5,0.3)),
    "banana":      dict(N=(100,10),P=(82,8),K=(50,8),ph=(5.8,0.3)),
    "mango":       dict(N=(20,5),P=(18,5),K=(30,6),ph=(5.8,0.3)),
    "grapes":      dict(N=(23,5),P=(132,10),K=(200,12),ph=(6.0,0.3)),
    "watermelon":  dict(N=(100,10),P=(18,5),K=(50,8),ph=(6.5,0.3)),
    "muskmelon":   dict(N=(100,10),P=(18,5),K=(50,8),ph=(6.5,0.3)),
    "apple":       dict(N=(21,5),P=(134,10),K=(200,12),ph=(5.8,0.3)),
    "orange":      dict(N=(20,5),P=(10,4),K=(10,4),ph=(7.0,0.3)),
    "papaya":      dict(N=(50,8),P=(59,8),K=(50,8),ph=(6.7,0.3)),
    "coconut":     dict(N=(22,5),P=(16,5),K=(30,6),ph=(5.9,0.3)),
    "cotton":      dict(N=(118,10),P=(46,8),K=(20,5),ph=(6.9,0.3)),
    "jute":        dict(N=(78,10),P=(46,8),K=(40,8),ph=(7.0,0.3)),
    "coffee":      dict(N=(101,10),P=(29,6),K=(30,6),ph=(6.7,0.3)),
}

def generate_synthetic(n=2200):
    rng = np.random.default_rng(42)
    rows = []
    per_crop = n // len(CROP_NAMES)
    for crop in CROP_NAMES:
        p = CROP_PARAMS[crop]
        def s(mu_sd, lo, hi, size):
            return np.clip(rng.normal(mu_sd[0], mu_sd[1], size), lo, hi)
        rows.append(pd.DataFrame({
            "N":   s(p["N"],   0,   140, per_crop),
            "P":   s(p["P"],   0,   145, per_crop),
            "K":   s(p["K"],   0,   205, per_crop),
            "ph":  s(p["ph"], 3.5,   9.0, per_crop),
            "label": crop
        }))
    df = pd.concat(rows, ignore_index=True)
    return df.sample(frac=1, random_state=42).reset_index(drop=True)

print("Attempting to load cpdata.csv...")
try:
    df = pd.read_csv("cpdata.csv")
    print("Successfully loaded cpdata.csv. Columns:", list(df.columns))
except Exception as e:
    print(f"Error loading cpdata.csv: {e}. Generating synthetic data instead...")
    df = generate_synthetic(2200)

# Check columns
if not {"N", "P", "K", "ph", "label"}.issubset(df.columns):
    print("Columns N, P, K, ph, label not found. Re-generating synthetic data...")
    df = generate_synthetic(2200)

X = df[["N", "P", "K", "ph"]].to_numpy(dtype=np.float64)
y = df["label"].to_numpy(dtype=str)

# Train LabelEncoder
le = LabelEncoder()
y_encoded = le.fit_transform(y)

# Train Random Forest Classifier
clf = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
clf.fit(X, y_encoded)

# Save the models
joblib.dump(clf, "crop_model.pkl")
joblib.dump(le, "label_encoder.pkl")

print("Successfully saved crop_model.pkl and label_encoder.pkl!")
print("Number of training samples:", len(X))
print("Number of crop classes:", len(le.classes_))

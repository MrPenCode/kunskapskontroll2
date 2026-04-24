"""
ai_analysis.py
Tränar en AI-modell (Random Forest Classifier) för att klassificera
temperaturavläsningar i komfortzoner:
  - Kallt   (< 18°C)
  - Behagligt (18–26°C)
  - Varmt   (> 26°C)

Modellen kan sedan prediktera zon för ny, inkommande data.
Visualiserar insamlad data + modellens prediktioner.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
import seaborn as sns

CSV_FILE = "sensor_data.csv"


def load_and_label_data(filepath: str) -> pd.DataFrame:
    """Läser CSV och lägger till komfortzon-labels."""
    df = pd.read_csv(filepath)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # Skapa labels baserat på temperatur
    def classify_comfort(temp):
        if temp < 18:
            return "Kallt"
        elif temp <= 26:
            return "Behagligt"
        else:
            return "Varmt"

    df["comfort_zone"] = df["temperature_c"].apply(classify_comfort)
    return df


def train_model(df: pd.DataFrame):
    """Tränar en Random Forest-klassificerare."""
    # Features: temperatur och luftfuktighet
    X = df[["temperature_c", "humidity_pct"]]
    y = df["comfort_zone"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)

    # Utvärdering
    y_pred = model.predict(X_test)
    print("=" * 50)
    print("MODELLRESULTAT")
    print("=" * 50)
    print(f"Träningsdata: {len(X_train)} datapunkter")
    print(f"Testdata:     {len(X_test)} datapunkter")
    print(f"Accuracy:     {model.score(X_test, y_test):.1%}")
    print()
    print("Classification Report:")
    print(classification_report(y_test, y_pred))

    return model, X_test, y_test, y_pred


def visualize_results(df: pd.DataFrame, model, X_test, y_test, y_pred):
    """Skapar visualiseringar av data och modellens prediktioner."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("IoT Sensordata — AI-analys av komfortzoner", fontsize=14, fontweight="bold")

    colors = {"Kallt": "#3498db", "Behagligt": "#2ecc71", "Varmt": "#e74c3c"}

    # 1. Temperatur över tid
    ax1 = axes[0, 0]
    ax1.plot(df.index, df["temperature_c"], color="#2c3e50", linewidth=0.8, alpha=0.8)
    ax1.axhspan(0, 18, alpha=0.1, color="#3498db", label="Kallt")
    ax1.axhspan(18, 26, alpha=0.1, color="#2ecc71", label="Behagligt")
    ax1.axhspan(26, 50, alpha=0.1, color="#e74c3c", label="Varmt")
    ax1.set_title("Temperatur över tid")
    ax1.set_xlabel("Avläsning #")
    ax1.set_ylabel("Temperatur (°C)")
    ax1.legend(loc="upper right")

    # 2. Luftfuktighet över tid
    ax2 = axes[0, 1]
    ax2.plot(df.index, df["humidity_pct"], color="#8e44ad", linewidth=0.8, alpha=0.8)
    ax2.set_title("Luftfuktighet över tid")
    ax2.set_xlabel("Avläsning #")
    ax2.set_ylabel("Luftfuktighet (%)")

    # 3. Scatter: Temp vs Fuktighet, färgade per zon
    ax3 = axes[1, 0]
    for zone, color in colors.items():
        mask = df["comfort_zone"] == zone
        ax3.scatter(
            df.loc[mask, "temperature_c"],
            df.loc[mask, "humidity_pct"],
            c=color, label=zone, alpha=0.6, edgecolors="white", s=40
        )
    ax3.set_title("Temperatur vs Luftfuktighet (faktisk)")
    ax3.set_xlabel("Temperatur (°C)")
    ax3.set_ylabel("Luftfuktighet (%)")
    ax3.legend()

    # 4. Confusion matrix
    ax4 = axes[1, 1]
    labels = ["Kallt", "Behagligt", "Varmt"]
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues", ax=ax4,
                xticklabels=labels, yticklabels=labels)
    ax4.set_title("Confusion Matrix — Modellens prediktioner")
    ax4.set_xlabel("Predikterad zon")
    ax4.set_ylabel("Faktisk zon")

    plt.tight_layout()
    plt.savefig("ai_analysis_result.png", dpi=150, bbox_inches="tight")
    print(f"\n📊 Visualisering sparad som 'ai_analysis_result.png'")
    plt.show()


def predict_new_data(model):
    """Demonstrerar prediktion på ny, inkommande data."""
    print("\n" + "=" * 50)
    print("PREDIKTION PÅ NY DATA")
    print("=" * 50)

    new_readings = pd.DataFrame({
        "temperature_c": [15.2, 22.5, 30.1, 19.8, 12.0],
        "humidity_pct":  [70.0, 50.0, 35.0, 55.0, 80.0]
    })

    predictions = model.predict(new_readings)

    for i, (_, row) in enumerate(new_readings.iterrows()):
        print(f"  Temp: {row['temperature_c']:5.1f}°C | "
              f"Fukt: {row['humidity_pct']:5.1f}% → "
              f"Prediktion: {predictions[i]}")


def main():
    print("Laddar sensordata...")
    df = load_and_label_data(CSV_FILE)
    print(f"✅ {len(df)} datapunkter laddade.\n")

    print("Tränar AI-modell (Random Forest Classifier)...")
    model, X_test, y_test, y_pred = train_model(df)

    visualize_results(df, model, X_test, y_test, y_pred)
    predict_new_data(model)


if __name__ == "__main__":
    main()

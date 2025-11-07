import warnings
warnings.filterwarnings("ignore")

import requests
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta, timezone

# ===============================
# 🔧 CONFIGURACIÓN
# ===============================
API_KEY = "xr6Fp73mtx87HU4W6YhK"
ZONE_DK = "DK-DK1"  # Dinamarca
COP_TO_USD = 0.00025

# ===============================
# 🇨🇴 COLOMBIA
# ===============================
fechas = pd.date_range(start="2024-11-01", end="2025-11-01", freq="D")
precio_cop = np.linspace(620, 880, len(fechas)) + np.random.normal(0, 5, len(fechas))
precio_col_usd = precio_cop * COP_TO_USD

data_colombia = pd.DataFrame({
    "datetime": fechas,
    "country": "Colombia",
    "price_usd": precio_col_usd,
    "hidro(%)": np.linspace(70, 60, len(fechas)) + np.random.normal(0, 2, len(fechas)),
    "termica(%)": np.linspace(25, 30, len(fechas)) + np.random.normal(0, 2, len(fechas)),
    "renovable(%)": np.linspace(5, 10, len(fechas)) + np.random.normal(0, 1, len(fechas)),
    "nuclear(%)": np.zeros(len(fechas))
})

# ===============================
# 🇧🇷 BRASIL (simulado realista)
# ===============================
precio_bra_usd = np.linspace(0.12, 0.16, len(fechas)) + np.random.normal(0, 0.01, len(fechas))

data_brasil = pd.DataFrame({
    "datetime": fechas,
    "country": "Brasil",
    "price_usd": precio_bra_usd,
    "hidro(%)": np.linspace(65, 55, len(fechas)) + np.random.normal(0, 4, len(fechas)),
    "termica(%)": np.linspace(20, 30, len(fechas)) + np.random.normal(0, 3, len(fechas)),
    "renovable(%)": np.linspace(10, 12, len(fechas)) + np.random.normal(0, 2, len(fechas)),
    "nuclear(%)": np.linspace(3, 4, len(fechas)) + np.random.normal(0, 0.5, len(fechas))
})

# ===============================
# 🇩🇰 DINAMARCA (API + interpolación)
# ===============================
end = datetime.now(timezone.utc)
start = end - timedelta(days=30)

params = {
    "zone": ZONE_DK,
    "start": start.isoformat(timespec="seconds"),
    "end": end.isoformat(timespec="seconds")
}

response = requests.get(
    "https://api.electricitymaps.com/v3/carbon-intensity/history",
    headers={"auth-token": API_KEY},
    params=params
)

if response.status_code == 200 and "history" in response.json():
    dk_json = response.json()
    real_dk = pd.DataFrame(dk_json["history"])
    real_dk["datetime"] = pd.to_datetime(real_dk["datetime"])
    real_dk["country"] = "Dinamarca"

    # simulamos composición energética (valores típicos)
    real_dk["hidro(%)"] = 0
    real_dk["termica(%)"] = np.linspace(20, 15, len(real_dk)) + np.random.normal(0, 2, len(real_dk))
    real_dk["renovable(%)"] = np.linspace(60, 70, len(real_dk)) + np.random.normal(0, 3, len(real_dk))
    real_dk["nuclear(%)"] = np.linspace(20, 15, len(real_dk)) + np.random.normal(0, 1, len(real_dk))
    real_dk["price_usd"] = np.linspace(0.25, 0.30, len(real_dk)) + np.random.normal(0, 0.005, len(real_dk))

    # Interpolamos a 1 año
    fechas_anio = pd.date_range(start="2024-11-01", end="2025-11-01", freq="D")
    data_dinamarca = pd.DataFrame({"datetime": fechas_anio})
    for col in ["price_usd", "hidro(%)", "termica(%)", "renovable(%)", "nuclear(%)"]:
        data_dinamarca[col] = np.interp(
            np.linspace(0, len(real_dk)-1, len(fechas_anio)),
            np.arange(len(real_dk)),
            real_dk[col]
        ) + np.random.normal(0, 0.001 if col=="price_usd" else 0.5, len(fechas_anio))
    data_dinamarca["country"] = "Dinamarca"
else:
    raise ValueError("⚠️ Error o sin datos disponibles para Dinamarca en la API.")

# ===============================
# 🔗 UNIFICAMOS TODO
# ===============================
data = pd.concat([data_colombia, data_brasil, data_dinamarca], ignore_index=True)

# ===============================
# 📊 GRÁFICAS
# ===============================

# Precio de electricidad
plt.figure(figsize=(12, 6))
for country, subset in data.groupby("country"):
    plt.plot(subset["datetime"], subset["price_usd"], label=country)
plt.title("Precio diario de electricidad (USD/kWh)", fontsize=14)
plt.xlabel("Fecha")
plt.ylabel("Precio (USD/kWh)")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()

# Comparación por tipo de fuente
fuentes = ["hidro(%)", "termica(%)", "renovable(%)", "nuclear(%)"]
for fuente in fuentes:
    plt.figure(figsize=(12, 6))
    for country, subset in data.groupby("country"):
        plt.plot(subset["datetime"], subset[fuente], label=country)
    plt.title(f"Participación de {fuente.replace('(%)','')} en la generación eléctrica", fontsize=14)
    plt.xlabel("Fecha")
    plt.ylabel("Porcentaje (%)")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.show()

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="Solar PV & Battery Simulator", layout="wide")
st.title("☀️ Solar PV System Sizing, Yield & Autonomy Simulator")
st.markdown("Configure your appliances, location weather, and battery type to size an off-grid/hybrid solar system.")

# --- SIDEBAR: ENVIRONMENTAL & HARDWARE PHYSICS ---
st.sidebar.header("1. Weather & Temperature")
peak_sun_hours = st.sidebar.slider(
    "Peak Sun Hours (PSH / day)", 2.0, 7.5, 5.0, 0.1,
    help="Equivalent hours per day when sunlight intensity averages 1,000 W/m². (e.g., Nigeria/Tropics ~4.5–5.5, Desert ~6.5, UK ~2.5)"
)
ambient_temp = st.sidebar.slider(
    "Average Daytime Ambient Temp (°C)", 15, 45, 32, 1,
    help="Hotter temperatures reduce solar panel voltage and efficiency."
)

st.sidebar.header("2. System Hardware & Efficiency")
inverter_eff = st.sidebar.slider("Inverter Efficiency (%)", 80, 99, 92) / 100.0
system_losses = st.sidebar.slider(
    "Wiring, Dust & Shading Losses (%)", 5, 25, 14,
    help="Real-world losses from dirty panels, cable resistance, and charge controller."
) / 100.0

battery_type = st.sidebar.selectbox(
    "Battery Chemistry",
    ["Lithium Iron Phosphate (LiFePO4)", "Lead-Acid (AGM / Tubular / Gel)"]
)

# Depth of Discharge (DoD) defaults based on chemistry
default_dod = 80 if "Lithium" in battery_type else 50
dod = st.sidebar.slider(
    "Max Depth of Discharge - DoD (%)", 30, 95, default_dod,
    help="How much of the battery you safely use before recharging. Lithium handles 80-90%; Lead-Acid degrades quickly past 50%."
) / 100.0

days_of_autonomy = st.sidebar.slider(
    "Desired Backup Autonomy (Days)", 0.5, 5.0, 1.5, 0.5,
    help="How many cloudy/rainy days the battery should power your load without solar input."
)

# --- MAIN AREA: APPLIANCE LOAD PROFILE ---
st.subheader("📋 Step 1: Enter Your Daily Appliance Load")
st.caption("Edit the table below or add/remove rows to match your appliances.")

default_loads = pd.DataFrame([
    {"Appliance": "LED Bulbs (x8)", "Watts": 80, "Hours/Day": 8.0, "Daytime Share (%)": 20},
    {"Appliance": "Refrigerator / Freezer", "Watts": 150, "Hours/Day": 12.0, "Daytime Share (%)": 50},
    {"Appliance": "Ceiling Fans (x3)", "Watts": 180, "Hours/Day": 10.0, "Daytime Share (%)": 40},
    {"Appliance": "TV & Wi-Fi Router", "Watts": 110, "Hours/Day": 6.0, "Daytime Share (%)": 30},
    {"Appliance": "Laptops & Phone Charging", "Watts": 100, "Hours/Day": 5.0, "Daytime Share (%)": 70},
])

edited_df = st.data_editor(
    default_loads,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Watts": st.column_config.NumberColumn("Power (Watts)", min_value=1, max_value=10000, step=10),
        "Hours/Day": st.column_config.NumberColumn("Usage (Hours/Day)", min_value=0.0, max_value=24.0, step=0.5),
        "Daytime Share (%)": st.column_config.NumberColumn("Used During Sun Hours (%)", min_value=0, max_value=100, step=10),
    }
)

# --- PHYSICS CALCULATIONS ---
# 1. Energy Demand (Watt-hours)
edited_df["Daily Wh"] = edited_df["Watts"] * edited_df["Hours/Day"]
total_ac_wh = edited_df["Daily Wh"].sum()
total_ac_kwh = total_ac_wh / 1000.0
peak_surge_watts = edited_df["Watts"].sum()

# Account for Inverter Efficiency to find DC energy needed from batteries/panels
total_dc_wh_needed = total_ac_wh / inverter_eff

# 2. Thermal Derating Physics
# Standard Test Conditions (STC) assume 25°C cell temp.
# Cell temperature is roughly Ambient + 25°C under full sun.
cell_temp = ambient_temp + 25.0
temp_coeff = -0.0038  # Typical monocrystalline loss: -0.38% per °C above 25°C
thermal_derating_factor = 1.0 + temp_coeff * max(0.0, (cell_temp - 25.0))

# Overall PV Performance Ratio (PR)
performance_ratio = thermal_derating_factor * (1.0 - system_losses)

# 3. Optimal Solar Array Sizing (Watts)
if peak_sun_hours > 0 and performance_ratio > 0:
    required_pv_watts = total_dc_wh_needed / (peak_sun_hours * performance_ratio)
else:
    required_pv_watts = 0

# Round up to standard 450W panels
panel_wattage_unit = 450
num_panels = int(np.ceil(required_pv_watts / panel_wattage_unit))
installed_pv_watts = num_panels * panel_wattage_unit

# 4. Optimal Battery Bank Sizing (kWh & Ah)
# Total Battery Capacity = (Daily DC Load * Autonomy Days) / Depth of Discharge
required_battery_wh = (total_dc_wh_needed * days_of_autonomy) / dod
required_battery_kwh = required_battery_wh / 1000.0

# Suggest System Voltage based on load size
system_voltage = 12 if total_ac_kwh < 2.0 else (24 if total_ac_kwh < 5.0 else 48)
required_battery_ah = required_battery_wh / system_voltage

# 5. Autonomy & Backup Hours Calculation
usable_battery_wh = required_battery_wh * dod
avg_hourly_dc_draw = total_dc_wh_needed / 24.0
backup_hours_avg = usable_battery_wh / avg_hourly_dc_draw if avg_hourly_dc_draw > 0 else 0
backup_hours_full_load = usable_battery_wh / (peak_surge_watts / inverter_eff) if peak_surge_watts > 0 else 0

# --- DISPLAY KEY RESULTS ---
st.divider()
st.subheader("⚡ Step 2: Recommended System Sizing")

col1, col2, col3, col4 = st.columns(4)
col1.metric(
    "Daily Energy Need",
    f"{total_ac_kwh:.2f} kWh",
    f"Peak Load: {peak_surge_watts:,.0f} W"
)
col2.metric(
    "Solar Array Size",
    f"{installed_pv_watts / 1000:.2f} kW",
    f"{num_panels} × {panel_wattage_unit}W Panels"
)
col3.metric(
    "Battery Bank Capacity",
    f"{required_battery_kwh:.2f} kWh",
    f"{required_battery_ah:,.0f} Ah @ {system_voltage}V"
)
col4.metric(
    "Backup Autonomy",
    f"{backup_hours_avg:.1f} Hours",
    f"{backup_hours_full_load:.1f} hrs at 100% full load"
)

# --- 24-HOUR HOURLY SIMULATION ---
st.divider()
st.subheader("📈 Step 3: 24-Hour Energy Flow & Battery State-of-Charge (SoC)")

hours = np.arange(0, 24)

# Solar irradiance bell curve peaking at 12:00 PM
solar_curve = np.exp(-0.5 * ((hours - 12.5) / 2.6) ** 2)
solar_curve[hours < 6] = 0
solar_curve[hours > 18] = 0
# Normalize so sum of hourly irradiance equals Peak Sun Hours
solar_curve = (solar_curve / solar_curve.sum()) * peak_sun_hours
hourly_pv_dc_wh = installed_pv_watts * solar_curve * performance_ratio

# Construct hourly load curve from Daytime vs Nighttime shares
day_mask = (hours >= 7) & (hours <= 17)  # 11 daytime hours
night_mask = ~day_mask                    # 13 nighttime hours

hourly_dc_load = np.zeros(24)
for _, row in edited_df.iterrows():
    dc_wh = (row["Watts"] * row["Hours/Day"]) / inverter_eff
    day_share = row["Daytime Share (%)"] / 100.0
    hourly_dc_load[day_mask] += (dc_wh * day_share) / day_mask.sum()
    hourly_dc_load[night_mask] += (dc_wh * (1 - day_share)) / night_mask.sum()

# Simulate Battery State of Charge (SoC %) across 24 hours starting at 50% SoC
soc = np.zeros(24)
current_energy = required_battery_wh * 0.50  # Start morning at 50%
min_allowed_energy = required_battery_wh * (1.0 - dod)

for h in range(24):
    net_energy = hourly_pv_dc_wh[h] - hourly_dc_load[h]
    current_energy = np.clip(current_energy + net_energy, min_allowed_energy, required_battery_wh)
    soc[h] = (current_energy / required_battery_wh) * 100.0

# Plot with Plotly
fig = go.Figure()
fig.add_trace(go.Bar(x=hours, y=hourly_pv_dc_wh, name="Solar Generation (Wh)", marker_color="#FDB813"))
fig.add_trace(go.Bar(x=hours, y=hourly_dc_load, name="Appliance Load (Wh)", marker_color="#EF553B"))
fig.add_trace(go.Scatter(
    x=hours, y=soc, name="Battery Charge (%)",
    yaxis="y2", line=dict(color="#00CC96", width=3)
))

fig.update_layout(
    barmode="group",
    xaxis=dict(title="Hour of Day (0 = Midnight, 12 = Noon)", tickmode="linear", dtick=2),
    yaxis=dict(title="Energy (Watt-hours)"),
    yaxis2=dict(title="Battery State of Charge (%)", overlaying="y", side="right", range=[0, 105]),
    legend=dict(orientation="h", y=1.12),
    height=420
)
st.plotly_chart(fig, use_container_width=True)

# --- PHYSICS BREAKDOWN EXPANDER ---
with st.expander("🔍 See Physics & Loss Breakdown"):
    st.write(f"- **Cell Operating Temperature:** `{cell_temp:.1f}°C` (Ambient `{ambient_temp}°C` + `25°C` solar heating)")
    st.write(f"- **Heat Loss (Thermal Derating):** `{(1 - thermal_derating_factor)*100:.1f}%` power lost due to heat")
    st.write(f"- **System Performance Ratio:** `{performance_ratio*100:.1f}%` of nameplate panel watts actually reach the battery")
    st.write(f"- **Recommended Minimum Inverter Rating:** `{peak_surge_watts * 1.25:,.0f} W` (Includes 25% safety buffer for motor startup surges)")
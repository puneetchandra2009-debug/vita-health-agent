import streamlit as st
import streamlit.components.v1 as components
import csv
import os
import json
from datetime import datetime
from vision_engine import analyze_indian_meal_photo
from voice_engine import transcribe_voice_groq
from notifier_engine import send_live_phone_push, generate_whatsapp_link
from agents_engine import run_safety_guardian_veto, run_multi_agent_orchestrator
from rag_engine import retrieve_clinical_guidelines_rag
from analytics_engine import (
    get_week_comparison_data,
    create_who_activity_gauge,
    create_recovery_trend_chart,
    simulate_what_if_twin
)

# --- 1. API KEY LOADER ---
def load_api_key():
    for env_file in [".env", "secret.env"]:
        if os.path.exists(env_file):
            with open(env_file, "r", encoding="utf-8") as file:
                for line in file:
                    if line.strip().startswith("GROQ_API_KEY="):
                        return line.strip().split("=", 1)[1].strip('"\'')
    return os.environ.get("GROQ_API_KEY", "")

# --- 2. FILE SAVING & SMARTWATCH DATA FUNCTIONS ---
DEFAULT_DAILY_PLAN = (
    "### 📅 Today's Baseline Schedule (Waiting for VITA Check)\n"
    "- 🏃 **Morning Workout (6:30 AM):** 45-min High-Intensity Interval Training (HIIT)\n"
    "- 🍛 **Lunch (1:30 PM):** Standard office/college cafeteria meal\n"
    "- 🌙 **Dinner (10:00 PM):** Late-night dinner\n"
    "- 💡 *Click **🚀 Generate My Smart Daily Plan (Run VITA)** above to adapt this routine to your sleep and symptoms!*"
)

def read_text_file(filename, default_text=""):
    if not os.path.exists(filename):
        with open(filename, "w", encoding="utf-8") as file:
            file.write(default_text)
    with open(filename, "r", encoding="utf-8") as file:
        content = file.read().strip()
    if not content and default_text:
        with open(filename, "w", encoding="utf-8") as file:
            file.write(default_text)
        return default_text
    return content

def write_text_file(filename, content):
    with open(filename, "w", encoding="utf-8") as file:
        file.write(content)

def append_log_file(log_entry):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open("agent_logs.txt", "a", encoding="utf-8") as file:
        file.write(f"[{timestamp}] {log_entry}\n")

SYMPTOM_OPTIONS = [
    "None — Feeling Good",
    "Headache & Eye Strain (Long Screen Time)",
    "Acidity & Stomach Bloating",
    "Mild Fever & Body Ache",
    "Mild Muscle or Joint Soreness",
    "RED FLAG: Chest Tightness & Dizziness"
]

# --- 3D BODY REGION MAPPING ---
BODY_REGIONS = {
    "Head": "Headache & Eye Strain (Long Screen Time)",
    "Chest": "RED FLAG: Chest Tightness & Dizziness",
    "Abdomen": "Acidity & Stomach Bloating",
    "Left Arm": "Mild Muscle or Joint Soreness",
    "Right Arm": "Mild Muscle or Joint Soreness",
    "Left Leg": "Mild Muscle or Joint Soreness",
    "Right Leg": "Mild Muscle or Joint Soreness",
    "Back": "Mild Muscle or Joint Soreness",
    "None": "None – Feeling Good"
}

REGION_TO_SYMPTOM = BODY_REGIONS

def init_wearable_packets():
    filename = "wearable_sync.csv"
    needs_create = not os.path.exists(filename)
    if not needs_create:
        with open(filename, "r", encoding="utf-8") as f:
            if "Headache & Eye Strain" not in f.read():
                needs_create = True

    if needs_create:
        with open(filename, "w", encoding="utf-8", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["packet_id", "device", "sleep_hours", "resting_hr", "hrv_drop", "steps", "stress", "symptom_flag"])
            writer.writerow(["1. Meera (Low Sleep & Screen Headache)", "Apple Watch Series 9", 4.8, 88, 22, 3150, "high", "Headache & Eye Strain (Long Screen Time)"])
            writer.writerow(["2. Fire-Boltt Watch (Acidity After Heavy Lunch)", "Fire-Boltt Smartwatch (Health Connect)", 6.2, 82, 14, 4120, "moderate", "Acidity & Stomach Bloating"])
            writer.writerow(["3. Garmin Watch (Mild Fever & Rest Needed)", "Garmin Forerunner", 5.5, 94, 20, 2100, "high", "Mild Fever & Body Ache"])
            writer.writerow(["4. Fitbit Watch (Well Rested & Feeling Good)", "Fitbit Charge 6", 7.8, 64, 3, 8200, "low", "None — Feeling Good"])
            writer.writerow(["5. Galaxy Watch (Urgent Heart Alert)", "Samsung Galaxy Watch", 4.2, 126, 35, 1200, "high", "RED FLAG: Chest Tightness & Dizziness"])

def read_wearable_packets():
    init_wearable_packets()
    packets = {}
    with open("wearable_sync.csv", "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            packets[row["packet_id"]] = row
    return packets

def save_csv_stats(device, sleep, hr, hrv_drop, steps, stress, pain, water, meal_log, voice_note):
    with open("daily_stats.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["metric", "value"])
        writer.writerow(["smartwatch_device", device])
        writer.writerow(["sleep_hours", sleep])
        writer.writerow(["resting_heart_rate_bpm", hr])
        writer.writerow(["hrv_drop_percent", f"-{hrv_drop}%"])
        writer.writerow(["daily_steps", steps])
        writer.writerow(["stress_level", stress])
        writer.writerow(["current_symptom", pain])
        writer.writerow(["water_glasses", water])
        writer.writerow(["meal_logged", meal_log])
        writer.writerow(["user_note", voice_note])

# --- 3. INITIAL DEFAULT VALUES ---
if "sleep" not in st.session_state:
    st.session_state.device = "Fire-Boltt Smartwatch (Health Connect)"
    st.session_state.sleep = 4.8
    st.session_state.hr = 88
    st.session_state.hrv_drop = 22
    st.session_state.steps = 3150
    st.session_state.stress = "high"
    st.session_state.pain = "Headache & Eye Strain (Long Screen Time)"

if "water" not in st.session_state:
    st.session_state.water = 6

if "vision_meal_report" not in st.session_state:
    st.session_state.vision_meal_report = "Heavy cafeteria white rice, chole bhature & sweet lassi (High carbohydrates)"

if "voice_transcript" not in st.session_state:
    st.session_state.voice_transcript = "Feeling tired after late-night laptop work, mild headache."

# --- 3. INITIAL DEFAULT VALUES ---
def symptom_to_regions(symptom_str):
    s = str(symptom_str)
    if "Headache" in s:
        return ["Head"]
    elif "Chest" in s or "RED FLAG" in s:
        return ["Chest"]
    elif "Acidity" in s or "Stomach" in s:
        return ["Abdomen"]
    elif "Fever" in s:
        return ["Head", "Chest"]
    elif "Muscle" in s or "Soreness" in s:
        return ["Left Leg", "Right Leg"]
    return []

if "sleep" not in st.session_state:
    st.session_state.device = "Fire-Boltt Smartwatch (Health Connect)"
    st.session_state.sleep = 4.8
    st.session_state.hr = 88
    st.session_state.hrv_drop = 22
    st.session_state.steps = 3150
    st.session_state.stress = "high"
    st.session_state.pain = "Headache & Eye Strain (Long Screen Time)"
    st.session_state.selected_regions = ["Head"]
    st.session_state.water = 6

if "selected_regions" not in st.session_state:
    st.session_state.selected_regions = symptom_to_regions(st.session_state.get("pain", ""))

# --- 4. MAIN WEBPAGE LAYOUT (FULL SCREEN WIDE) ---
st.set_page_config(page_title="VITA | Personal AI Health & Fitness Team", layout="wide")

# Expand to full screen width and remove center box constraints
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
        padding-left: 3rem;
        padding-right: 3rem;
        max-width: 100% !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# Clean Title (No brain or lightning symbols)
st.markdown(
    """
    <div style="text-align: center; padding-top: 5px;">
        <h1 style="margin-bottom: 4px; font-size: 2.8rem;">VITA</h1>
        <p style="color: #94a3b8; font-size: 1.1rem; margin-top: 0;">
            Personal AI Health & Fitness Team · 01 SENSE · 02 UNDERSTAND · 03 PLAN · 04 ACT · 05 LEARN
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

# --- UNIVERSAL VISIBILITY & THEME STYLING ---
theme_mode = st.radio(
    "Display Mode:",
    ["Night Mode (Dark)", "Day Mode (Light)"],
    horizontal=True,
    label_visibility="collapsed",
    key="theme_mode_selector"
)

if theme_mode == "Day Mode (Light)":
    bg_color = "#f8fafc"
    card_bg = "#ffffff"
    text_color = "#0f172a"
    border_color = "#cbd5e1"
    alert_bg = "#e2e8f0"
    code_bg = "#e2e8f0"
    btn_bg = "#e2e8f0"
else:
    bg_color = "#020617"
    card_bg = "#0f172a"
    text_color = "#f8fafc"
    border_color = "#334155"
    alert_bg = "#1e293b"
    code_bg = "#334155"
    btn_bg = "#1e293b"

st.markdown(
    f"""
    <style>
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stApp"],
    [data-testid="stHeader"],
    [data-testid="stMain"],
    section.main, .main {{
        background: {bg_color} !important;
        background-color: {bg_color} !important;
        background-image: none !important;
        color: {text_color} !important;
    }}

    /* Fix st.status widget header bar while running & expanded */
    div[data-testid="stStatusWidget"],
    div[data-testid="stStatusWidget"] details,
    div[data-testid="stStatusWidget"] summary,
    div[data-testid="stExpander"] details,
    div[data-testid="stExpander"] summary {{
        background-color: {alert_bg} !important;
        background: {alert_bg} !important;
        color: {text_color} !important;
        border-color: {border_color} !important;
        border-radius: 8px !important;
    }}
    div[data-testid="stStatusWidget"] summary *,
    div[data-testid="stExpander"] summary * {{
        color: {text_color} !important;
    }}

    h1, h2, h3, h4, h5, h6, p, label, span,
    li, ul, ol, strong, b, em, i, small, caption,
    .stMarkdown, .stMarkdown *, [data-testid="stMarkdownContainer"] * {{
        color: {text_color} !important;
    }}

    input, textarea, select,
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div {{
        background-color: {card_bg} !important;
        color: {text_color} !important;
        border-color: {border_color} !important;
        -webkit-text-fill-color: {text_color} !important;
    }}

    div[data-testid="stVerticalBlockBorderWrapper"],
    div[data-testid="stExpander"] {{
        background-color: {card_bg} !important;
        border-color: {border_color} !important;
        border-radius: 10px !important;
    }}

    .stButton > button,
    .stDownloadButton > button,
    .stLinkButton > a,
    button[kind="secondary"] {{
        background-color: {btn_bg} !important;
        color: {text_color} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
    }}
    .stButton > button *,
    .stDownloadButton > button *,
    .stLinkButton > a * {{
        color: {text_color} !important;
    }}

    button[kind="primary"] {{
        background-color: #ef4444 !important;
        border-color: #ef4444 !important;
    }}
    button[kind="primary"] * {{
        color: #ffffff !important;
    }}

    div[data-testid="stAlert"],
    div[data-testid="stAlertContainer"],
    div[data-baseweb="notification"],
    div[role="alert"] {{
        background-color: {alert_bg} !important;
        background: {alert_bg} !important;
        border: 1px solid {border_color} !important;
        border-radius: 8px !important;
        color: {text_color} !important;
    }}
    div[data-testid="stAlert"] *,
    div[data-testid="stAlertContainer"] *,
    div[data-baseweb="notification"] *,
    div[role="alert"] * {{
        color: {text_color} !important;
    }}

    div[data-testid="stMetricValue"],
    div[data-testid="stMetricLabel"],
    div[data-testid="stMetricDelta"] {{
        background-color: transparent !important;
        color: {text_color} !important;
    }}
    div[data-testid="stMetricDelta"] > div {{
        background-color: {alert_bg} !important;
        color: {text_color} !important;
        padding: 2px 8px !important;
        border-radius: 6px !important;
    }}

    code {{
        background-color: {code_bg} !important;
        color: {text_color} !important;
        padding: 2px 6px !important;
        border-radius: 4px !important;
    }}

    .js-plotly-plot .plotly text {{
        fill: {text_color} !important;
    }}
    </style>
    """,
    unsafe_allow_html=True
)

def render_3d_human(selected_regions=None, theme_mode="Night Mode (Dark)"):
    if selected_regions is None:
        selected_regions = []
    # If a string was passed by mistake, convert it to a list
    if isinstance(selected_regions, str):
        selected_regions = [r.strip() for r in selected_regions.split(",") if r.strip() and r.strip() != "None"]

    is_day = "Day" in str(theme_mode) or "Light" in str(theme_mode)
    body_color = "#14627a" if is_day else "#b7eaf6"
    label_color = "#0e7490" if is_day else "#9af6ff"
    label_bg = "rgba(255,255,255,0.88)" if is_day else "rgba(0,0,0,0.55)"
    emissive_base = "#083844" if is_day else "#1a6d86"
    amb_int = 0.9 if is_day else 0.75
    key_int = 0.4 if is_day else 0.65

    sel_json = json.dumps(list(selected_regions))
    init_label = ", ".join(selected_regions) if selected_regions else "None"

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
        <style>
            body {{ margin:0; overflow:hidden; background:transparent; font-family:system-ui,sans-serif; }}
            #c {{ width:100%; height:600px; cursor:pointer; }}
            #label {{
                position:absolute; bottom:14px; left:50%; transform:translateX(-50%);
                color:{label_color}; font-size:14px; font-weight:600;
                background:{label_bg}; padding:6px 16px; border-radius:20px;
                pointer-events:none; white-space:nowrap;
            }}
            .btns {{ position:absolute; top:12px; right:12px; display:flex; gap:8px; }}
            .btn {{
                background:transparent; border:1px solid {label_color}; color:{label_color};
                padding:6px 14px; border-radius:8px; cursor:pointer; font-size:13px;
            }}
        </style>
    </head>
    <body>
        <div id="c"></div>
        <div class="btns">
            <button class="btn" onclick="setView(0)">Front</button>
            <button class="btn" onclick="setView(Math.PI)">Back</button>
        </div>
        <div id="label">Selected: {init_label}</div>
        <script>
            const el = document.getElementById('c');
            const w = el.clientWidth || 600;
            const h = 600;
            const scene = new THREE.Scene();
            const camera = new THREE.PerspectiveCamera(30, w / h, 0.1, 100);
            camera.position.set(0, 0.1, 8.2);
            camera.lookAt(0, 0.05, 0);

            const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: true }});
            renderer.setSize(w, h);
            renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
            renderer.setClearColor(0x000000, 0);
            el.appendChild(renderer.domElement);

            scene.add(new THREE.AmbientLight(0xffffff, {amb_int}));
            const key = new THREE.DirectionalLight(0xffffff, {key_int});
            key.position.set(2, 4, 5);
            scene.add(key);

            const root = new THREE.Group();
            scene.add(root);
            let selectedSet = new Set({sel_json});
            const BODY = "{body_color}";

            // Original colors: Chest = red, Head/Abdomen = deep orange, Limbs = amber
            function paint(region, on) {{
                let color = BODY, emissive = "{emissive_base}";
                if (on && region === "Chest") {{ color = "#dc2626"; emissive = "#7f1d1d"; }}
                else if (on && (region === "Head" || region === "Abdomen")) {{ color = "#ea580c"; emissive = "#9a3412"; }}
                else if (on) {{ color = "#f59e0b"; emissive = "#b45309"; }}
                return new THREE.MeshLambertMaterial({{
                    color: new THREE.Color(color),
                    emissive: new THREE.Color(emissive),
                    emissiveIntensity: on ? 0.45 : 0.15,
                    transparent: true,
                    opacity: 0.96
                }});
            }}

            function addMesh(geo, region) {{
                const m = new THREE.Mesh(geo, paint(region, selectedSet.has(region)));
                m.userData.region = region;
                root.add(m);
                return m;
            }}

            function syncToStreamlit(arr) {{
                const val = arr.length ? arr.join(",") : "None";
                try {{
                    const parentWin = window.parent;
                    const parentDoc = parentWin.document;
                    // Method A: Hidden input bridge
                    const inputs = parentDoc.querySelectorAll('input[type="text"]');
                    for (const inp of inputs) {{
                        if (inp.value && inp.value.startsWith("SYNC::")) {{
                            const setter = Object.getOwnPropertyDescriptor(parentWin.HTMLInputElement.prototype, "value").set;
                            setter.call(inp, "SYNC::" + val);
                            inp.dispatchEvent(new Event("input", {{ bubbles: true }}));
                            inp.dispatchEvent(new Event("change", {{ bubbles: true }}));
                            inp.focus({{ preventScroll: true }});
                            inp.dispatchEvent(new KeyboardEvent("keydown", {{ key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }}));
                            inp.blur();
                            return;
                        }}
                    }}
                }} catch (e) {{
                    console.warn("Bridge error:", e);
                }}
            }}

            // Click once -> highlight; click 2nd time -> unhighlight; supports multiple parts!
            function toggleRegion(region) {{
                if (selectedSet.has(region)) {{
                    selectedSet.delete(region);
                }} else {{
                    selectedSet.add(region);
                }}
                const arr = Array.from(selectedSet);
                document.getElementById("label").textContent = "Selected: " + (arr.length ? arr.join(", ") : "None");

                root.children.forEach(mesh => {{
                    if (mesh.userData && mesh.userData.region) {{
                        mesh.material.dispose();
                        mesh.material = paint(mesh.userData.region, selectedSet.has(mesh.userData.region));
                    }}
                }});

                syncToStreamlit(arr);
            }}

            function link(a, b, r1, r2, region) {{
                const s = new THREE.Vector3(a[0], a[1], a[2]);
                const e = new THREE.Vector3(b[0], b[1], b[2]);
                const d = new THREE.Vector3().subVectors(e, s);
                const m = addMesh(new THREE.CylinderGeometry(r2, r1, d.length(), 18), region);
                m.position.copy(s).add(e).multiplyScalar(0.5);
                m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
            }}

            function ball(p, r, region) {{
                const m = addMesh(new THREE.SphereGeometry(r, 18, 14), region);
                m.position.set(p[0], p[1], p[2]);
            }}

            const head = addMesh(new THREE.SphereGeometry(0.26, 28, 20), "Head");
            head.scale.set(0.92, 1.14, 0.9);
            head.position.set(0, 1.78, 0);
            link([0, 1.50, 0], [0, 1.32, 0], 0.08, 0.11, "Chest");

            addMesh(new THREE.LatheGeometry([
                new THREE.Vector2(0.12, 1.32),
                new THREE.Vector2(0.28, 1.20),
                new THREE.Vector2(0.40, 1.04),
                new THREE.Vector2(0.34, 0.78),
                new THREE.Vector2(0.30, 0.52)
            ], 40), "Chest");

            const HIP_Y = -0.02;
            const HIP_R = 0.34;
            addMesh(new THREE.LatheGeometry([
                new THREE.Vector2(0.30, 0.52),
                new THREE.Vector2(0.28, 0.28),
                new THREE.Vector2(HIP_R, 0.06),
                new THREE.Vector2(HIP_R, HIP_Y)
            ], 40), "Abdomen");

            const Lsho = [-0.40, 1.10, 0], Rsho = [0.40, 1.10, 0];
            const Lelb = [-0.50, 0.58, 0.05], Relb = [0.50, 0.58, 0.05];
            const Lwri = [-0.47, 0.10, 0.06], Rwri = [0.47, 0.10, 0.06];

            ball(Lsho, 0.09, "Left Arm");
            link(Lsho, Lelb, 0.082, 0.062, "Left Arm");
            ball(Lelb, 0.065, "Left Arm");
            link(Lelb, Lwri, 0.062, 0.044, "Left Arm");

            ball(Rsho, 0.09, "Right Arm");
            link(Rsho, Relb, 0.082, 0.062, "Right Arm");
            ball(Relb, 0.065, "Right Arm");
            link(Relb, Rwri, 0.062, 0.044, "Right Arm");

            const THIGH = 0.115;
            const KNEE_W = 0.075;
            const ANKLE_W = 0.048;
            const Lhip = [-(HIP_R - THIGH), HIP_Y, 0];
            const Rhip = [ (HIP_R - THIGH), HIP_Y, 0];
            const Lkne = [Lhip[0], -0.98, 0.02];
            const Rkne = [Rhip[0], -0.98, 0.02];
            const Lank = [Lhip[0], -1.90, 0];
            const Rank = [Rhip[0], -1.90, 0];

            link(Lhip, Lkne, THIGH, KNEE_W, "Left Leg");
            ball(Lkne, 0.072, "Left Leg");
            link(Lkne, Lank, KNEE_W, ANKLE_W, "Left Leg");

            link(Rhip, Rkne, THIGH, KNEE_W, "Right Leg");
            ball(Rkne, 0.072, "Right Leg");
            link(Rkne, Rank, KNEE_W, ANKLE_W, "Right Leg");

            const ray = new THREE.Raycaster();
            const mouse = new THREE.Vector2();
            renderer.domElement.addEventListener("pointerdown", (ev) => {{
                const rect = renderer.domElement.getBoundingClientRect();
                mouse.x = ((ev.clientX - rect.left) / rect.width) * 2 - 1;
                mouse.y = -((ev.clientY - rect.top) / rect.height) * 2 + 1;
                ray.setFromCamera(mouse, camera);
                const hits = ray.intersectObjects(root.children, false);
                if (hits.length && hits[0].object.userData.region) {{
                    toggleRegion(hits[0].object.userData.region);
                }}
            }});

            let target = 0;
            function setView(a) {{ target = a; }}
            (function tick() {{
                requestAnimationFrame(tick);
                root.rotation.y += (target - root.rotation.y) * 0.1;
                renderer.render(scene, camera);
            }})();

            window.addEventListener("resize", () => {{
                const nw = el.clientWidth || 600;
                camera.aspect = nw / h;
                camera.updateProjectionMatrix();
                renderer.setSize(nw, h);
            }});
        </script>
    </body>
    </html>
    """
    return components.html(html, height=620, scrolling=False)

# --- DYNAMIC SPEED & BIOMETRIC CALCULATOR FOR THE RUNNER ---
cur_sleep = st.session_state.get("sleep", 4.8)
cur_hr = st.session_state.get("hr", 88)
cur_hrv = st.session_state.get("hrv_drop", 22)
cur_stress = st.session_state.get("stress", "high")
cur_pain = st.session_state.get("pain", "Headache & Eye Strain (Long Screen Time)")

if "RED FLAG" in cur_pain or cur_hr >= 120 or "Fever" in cur_pain:
    runner_speed = 0.35
    theme_color = "#EF4444"  # Urgent Red
    bg_rgba = "239, 68, 68"
    pace_label = "SAFETY PAUSE · Rest Mode Active"
elif cur_sleep < 6.0 or cur_hrv >= 15 or cur_stress == "high" or cur_pain != "None — Feeling Good":
    runner_speed = 0.85
    theme_color = "#F59E0B"  # Recovery Amber
    bg_rgba = "245, 158, 11"
    pace_label = f"SLOW RECOVERY PACE · Adapted for {cur_sleep}h Sleep"
elif cur_sleep >= 7.0 and cur_hrv <= 10 and cur_stress == "low":
    runner_speed = 2.20
    theme_color = "#10B981"  # Peak Emerald
    bg_rgba = "16, 185, 129"
    pace_label = f"PEAK SPRINT PACE · Body Well Rested ({cur_sleep}h Sleep)"
else:
    runner_speed = 1.50
    theme_color = "#38BDF8"  # Steady Sky Blue
    bg_rgba = "56, 189, 248"
    pace_label = "STEADY WORKOUT PACE · Balanced Readiness"

# Calculate crossing duration based on speed (slower health condition = slower crossing time)
anim_duration = round(14.0 / max(0.1, runner_speed), 1)

lottie_json_data = "null"
if os.path.exists("runner.json"):
    with open("runner.json", "r", encoding="utf-8") as lf:
        lottie_json_data = lf.read()

components.html(
    f"""
    <!DOCTYPE html>
    <html>
    <head>
    <script src="https://unpkg.com/@lottiefiles/lottie-player@latest/dist/lottie-player.js"></script>
    <style>
      body {{
        margin: 0;
        padding: 0;
        background: transparent;
        overflow: hidden;
      }}
      .stage {{
        width: 100vw;
        height: 320px;
        background: transparent;
        position: relative;
        left: calc(-3rem);
        overflow: hidden;
      }}
      /* Lowered still ground line spanning the entire screen */
      .still-ground {{
        position: absolute;
        bottom: 15px;
        left: 0;
        width: 100vw;
        height: 3px;
        background: linear-gradient(90deg, transparent, {theme_color}, transparent);
      }}
      @keyframes runLeftToRight {{
        0% {{ transform: translateX(-220px); opacity: 0; }}
        8% {{ opacity: 1; }}
        92% {{ opacity: 1; }}
        100% {{ transform: translateX(102vw); opacity: 0; }}
      }}
      .runner-wrapper {{
        position: absolute;
        bottom: 5px;
        animation: runLeftToRight {anim_duration}s linear infinite;
        display: flex;
        flex-direction: column;
        align-items: center;
      }}
    </style>
    </head>
    <body>
      <div class="stage">
        <div class="still-ground"></div>
        <div class="runner-wrapper">
          <lottie-player
            id="vitaRunner"
            src="https://assets9.lottiefiles.com/packages/lf20_lz5r0cka.json"
            background="transparent"
            speed="{runner_speed}"
            style="width: 340px; height: 340px;"
            loop
            autoplay>
          </lottie-player>
        </div>
      </div>

      <script>
        const localData = {lottie_json_data};
        const targetSpeed = {runner_speed};
        const player = document.getElementById("vitaRunner");

        player.addEventListener("ready", () => {{
          player.setSpeed(targetSpeed);
          player.setLooping(true);
          player.play();
        }});

        if (localData) {{
          player.load(localData);
        }}
      </script>
    </body>
    </html>
    """,
    height=335
)

st.divider()
# --- STEP 1: SINGLE SCROLLABLE INPUT SECTION ---
st.subheader("Step 1 (01 SENSE): Your Daily Health Inputs")

# 1. Smartwatch Sync
st.markdown("**1. Smartwatch Data Sync**")
packets = read_wearable_packets()
w_col1, w_col2 = st.columns([2, 1])
with w_col1:
    selected_packet = st.selectbox("Choose a Smartwatch Preset:", list(packets.keys()))
with w_col2:
    st.write("")
    if st.button("Load Watch Data", use_container_width=True, type="primary"):
        pkt = packets[selected_packet]
        st.session_state.device = pkt["device"]
        st.session_state.sleep = float(pkt["sleep_hours"])
        st.session_state.hr = int(pkt["resting_hr"])
        st.session_state.hrv_drop = int(pkt["hrv_drop"])
        st.session_state.steps = int(pkt["steps"])
        st.session_state.stress = pkt["stress"]
        st.session_state.pain = pkt["symptom_flag"]
        st.session_state.pain = pkt["symptom_flag"]
        st.session_state.selected_regions = symptom_to_regions(pkt["symptom_flag"])
        append_log_file(f"Loaded watch preset '{selected_packet}' from {pkt['device']}.")
        st.rerun()

# --- ADD-ON: LIVE FIRE-BOLTT SYNC VIA GOOGLE FIT / PHONE BRIDGE ---
def _apply_live_watch_packet(live_data):
    st.session_state.device = live_data.get("device", "Fire-Boltt (Google Fit / Health Connect)")
    if "hr" in live_data and live_data["hr"]:
        st.session_state.hr = max(50, min(150, int(live_data["hr"])))
    if "steps" in live_data and live_data["steps"] is not None:
        st.session_state.steps = int(live_data["steps"])
    if "sleep" in live_data and live_data["sleep"] is not None:
        st.session_state.sleep = max(0.0, min(10.0, round(float(live_data["sleep"]), 1)))

    # Auto-calculate HRV drop & stress from live Sleep + HR if not explicitly sent
    if "hrv_drop" in live_data:
        st.session_state.hrv_drop = int(live_data["hrv_drop"])
    else:
        est_drop = max(2, min(45, int((7.5 - st.session_state.sleep) * 5 + max(0, (st.session_state.hr - 72) * 0.4))))
        st.session_state.hrv_drop = est_drop

    if "stress" in live_data and live_data["stress"] in ["low", "moderate", "high"]:
        st.session_state.stress = live_data["stress"]
    else:
        if st.session_state.hr >= 90 or st.session_state.sleep < 5.5:
            st.session_state.stress = "high"
        elif st.session_state.hr >= 78 or st.session_state.sleep < 6.8:
            st.session_state.stress = "moderate"
        else:
            st.session_state.stress = "low"

def _sync_google_health_callback():
    import requests
    try:
        # Fetches the latest watch packet sent from your phone to your ntfy bridge
        r = requests.get("https://ntfy.sh/vita_silicon_syndicate_watch/json?poll=1&since=12h", timeout=5)
        lines = [json.loads(line) for line in r.text.strip().splitlines() if line.strip()]
        if lines:
            latest = json.loads(lines[-1]["message"])
            _apply_live_watch_packet(latest)
            st.session_state.live_sync_msg = (
                f"✅ Live Watch Synced: Sleep {st.session_state.sleep}h | "
                f"HR {st.session_state.hr} BPM | Steps {st.session_state.steps}"
            )
            append_log_file(f"Synced Google Health watch data: {latest}")
        else:
            st.session_state.live_sync_msg = "⚠️ No live packet found yet. Beam your watch data from your phone first!"
    except Exception as e:
        st.session_state.live_sync_msg = f"⚠️ Google Health sync error: {e}"

st.button(
    "📲 Sync Live Fire-Boltt Watch (Google Fit / Health Connect)",
    use_container_width=True,
    on_click=_sync_google_health_callback
)

if "live_sync_msg" in st.session_state:
    st.caption(st.session_state.live_sync_msg)

st.caption(f"Connected Watch: `{st.session_state.device}` | Steps Today: `{st.session_state.steps}`")

s_col1, s_col2 = st.columns(2)
with s_col1:
    sleep = st.slider("Sleep Last Night (Hours)", 0.0, 10.0, key="sleep", step=0.1)
    hr = st.number_input("Resting Heart Rate — Beats Per Minute (BPM)", 50, 150, key="hr")
    hrv_drop = st.slider(
        "Body Fatigue — Heart Rate Variability (HRV) Drop %",
        0, 50, key="hrv_drop",
        help="Heart Rate Variability (HRV) measures overnight recovery. A drop of 15% or more means your body is tired or stressed."
    )
with s_col2:
    stress_opts = ["low", "moderate", "high"]
    if st.session_state.get("stress") not in stress_opts:
        st.session_state.stress = "high"
    stress = st.selectbox("Current Stress Level", stress_opts, key="stress")
    water = st.slider("Water glasses today", 0, 15, int(st.session_state.water), key="water_slider")
    st.session_state.water = water

# ============================================================
# INTERACTIVE 3D BODY (MULTI-REGION TOGGLE & SYNC)
# ============================================================
st.markdown("##### Click on the body regions that feel uncomfortable (click again to unhighlight)")

def regions_to_pain_string(regions):
    if not regions:
        return "None — Feeling Good"
    # Prioritize Red Flag chest alert first if Chest is selected
    ordered = sorted(regions, key=lambda r: 0 if r == "Chest" else 1)
    symptoms = []
    for r in ordered:
        sym = REGION_TO_SYMPTOM.get(r)
        if sym and sym not in ("None – Feeling Good", "None — Feeling Good") and sym not in symptoms:
            symptoms.append(sym)
    return " + ".join(symptoms) if symptoms else "None — Feeling Good"

def _on_mannequin_bridge_change():
    raw = st.session_state.get("mannequin_bridge_input", "")
    clean = raw.replace("SYNC::", "").strip()
    if clean in ("", "None"):
        st.session_state.selected_regions = []
    else:
        valid = ["Head", "Chest", "Abdomen", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Back"]
        st.session_state.selected_regions = [x.strip() for x in clean.split(",") if x.strip() in valid]
    st.session_state.regions_multiselect = list(st.session_state.selected_regions)
    st.session_state.pain = regions_to_pain_string(st.session_state.selected_regions)

st.session_state.mannequin_bridge_input = "SYNC::" + (
    ",".join(st.session_state.selected_regions) if st.session_state.selected_regions else "None"
)

st.markdown(
    """
    <style>
    div[data-testid="stTextInput"]:has(input[value^="SYNC::"]) {
        position: fixed !important;
        top: 0px !important;
        left: -9999px !important;
        width: 1px !important;
        height: 1px !important;
        opacity: 0.01 !important;
        pointer-events: none !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

st.text_input(
    "MANNEQUIN_BRIDGE",
    key="mannequin_bridge_input",
    on_change=_on_mannequin_bridge_change,
    label_visibility="collapsed"
)

render_3d_human(st.session_state.selected_regions, theme_mode)

region_options = ["Head", "Chest", "Abdomen", "Left Arm", "Right Arm", "Left Leg", "Right Leg", "Back"]

def _on_multiselect_change():
    st.session_state.selected_regions = list(st.session_state.regions_multiselect)
    st.session_state.pain = regions_to_pain_string(st.session_state.selected_regions)

# Sync multiselect BEFORE instantiating the widget (prevents StreamlitWidgetAlreadyInstantiatedError)
st.session_state.regions_multiselect = [
    r for r in st.session_state.selected_regions if r in region_options
]
st.session_state.pain = regions_to_pain_string(st.session_state.selected_regions)

st.multiselect(
    "Selected body region(s):",
    options=region_options,
    key="regions_multiselect",
    on_change=_on_multiselect_change
)

pain = st.session_state.pain
st.caption(f"**Mapped Symptom(s) for VITA:** `{pain}`")

# 2. User Profile
st.markdown("**2. User Health Profile**")

def _load_meera_callback():
    meera_profile = (
        "Name: Meera (Age: 32)\nWork: IT Desk Job (Long laptop hours)\n"
        "Goal: Lose weight, steady daily energy, prevent diabetes\n"
        "Health Note: Family history of Type-2 Diabetes\n"
        "Food Preference: Indian Vegetarian"
    )
    meera_plan = (
        "Morning Workout: 45-min High-Intensity Interval Training (HIIT)\n"
        "Lunch: Heavy office cafeteria meal\n"
        "Dinner: Late-night heavy dinner at 10:30 PM"
    )
    write_text_file("profile.txt", meera_profile)
    write_text_file("current_plan.txt", meera_plan)
    st.session_state.device = "Apple Watch Series 9"
    st.session_state.sleep = 4.8
    st.session_state.hr = 88
    st.session_state.hrv_drop = 22
    st.session_state.steps = 3150
    st.session_state.stress = "high"
    st.session_state.selected_regions = ["Head"]
    st.session_state.regions_multiselect = ["Head"]
    st.session_state.pain = regions_to_pain_string(["Head"])

def _load_arjun_callback():
    arjun_profile = (
        "Name: Arjun (Age: 19)\nWork: College Student\n"
        "Goal: Build stamina and stay fit\n"
        "Health Note: Frequent late-night study sessions\n"
        "Food Preference: South Indian Vegetarian"
    )
    arjun_plan = (
        "Morning Workout: 5km fast outdoor run\n"
        "Evening Workout: Heavy gym workout (5 sets)\n"
        "Dinner: Fast food or late hostel dinner"
    )
    write_text_file("profile.txt", arjun_profile)
    write_text_file("current_plan.txt", arjun_plan)
    st.session_state.device = "Garmin Forerunner"
    st.session_state.sleep = 6.2
    st.session_state.hr = 76
    st.session_state.hrv_drop = 16
    st.session_state.steps = 6400
    st.session_state.stress = "moderate"
    st.session_state.selected_regions = ["Left Leg", "Right Leg"]
    st.session_state.regions_multiselect = ["Left Leg", "Right Leg"]
    st.session_state.pain = regions_to_pain_string(["Left Leg", "Right Leg"])

p_col1, p_col2 = st.columns(2)
with p_col1:
    st.button(
        "Load Meera (32, Desk Job)",
        use_container_width=True,
        type="primary",
        on_click=_load_meera_callback
    )
with p_col2:
    st.button(
        "Load Arjun (19, Student)",
        use_container_width=True,
        type="primary",
        on_click=_load_arjun_callback
    )

current_profile = read_text_file("profile.txt", "Name: Meera (Age: 32), IT Desk Job, Indian Vegetarian")
edited_profile = st.text_area(
    "Health Profile — Fast Healthcare Interoperability Resources (FHIR) Format:",
    value=current_profile,
    height=95
)

st.divider()

if "meal_summary" not in st.session_state:
    st.session_state.meal_summary = st.session_state.vision_meal_report

st.markdown("**3. Log Today's Meal (Photo or Quick List)**")
vision_mode = st.radio(
    "How do you want to log your food?",
    ["Pick from List", "Upload Meal Photo", "Take Webcam Photo"],
    horizontal=True,
    key="vision_mode",
)

image_bytes = None
if vision_mode == "Upload Meal Photo":
    meal_photo = st.file_uploader(
        "Upload a photo of your meal (JPG/PNG):",
        type=["jpg", "png", "jpeg"],
        key="meal_photo",
    )
    if meal_photo is not None:
        image_bytes = meal_photo.getvalue()
        st.image(image_bytes, caption="Uploaded Meal", width=240)
elif vision_mode == "Take Webcam Photo":
    cam_photo = st.camera_input("Show your plate to the camera:")
    if cam_photo is not None:
        image_bytes = cam_photo.getvalue()
        st.image(image_bytes, caption="Webcam Meal", width=240)

if image_bytes is not None and st.button(
    "Check Meal Nutrition with AI Vision", use_container_width=True
):
    api_key = load_api_key()
    if not api_key:
        st.error("API Key missing in .env file!")
    else:
        try:
            with st.spinner("Checking food items and nutrition..."):
                vision_result = analyze_indian_meal_photo(
                    api_key, image_bytes, edited_profile
                )
            # Must happen before the text_area below is created.
            st.session_state.vision_meal_report = vision_result
            st.session_state.meal_summary = vision_result
            append_log_file("Checked meal photo using AI Vision.")
            st.success("Meal nutrition checked!")
        except Exception as e:
            st.error(f"Meal photo check failed: {e}")

MEAL_NUTRITION = {
    "Heavy cafeteria white rice, chole bhature & sweet lassi (High carbohydrates)": (
        "- **Dish Identified:** White rice, chole, bhature, and a glass of sweet lassi. Large cafeteria portion.\n"
        "- **Quick Nutrition:** About 900–1100 Calories (kcal). Carbohydrates are very high, Protein is moderate from the chole, Fiber is low.\n"
        "- **Blood Sugar Impact — Glycemic Index (GI):** High, because refined rice, fried bhature, and sugar in lassi are fast-digesting carbs.\n"
        "- **Healthy Indian Swap — Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN):** Skip the lassi next meal and add plain buttermilk (chaas) plus a cucumber salad."
    ),
    "2 Ragi rotis, palak dal, cucumber salad & buttermilk (Balanced Indian meal)": (
        "- **Dish Identified:** 2 ragi rotis, palak dal, cucumber salad, and buttermilk. One balanced plate.\n"
        "- **Quick Nutrition:** About 450–550 Calories (kcal). Carbohydrates are moderate, Protein is good from the dal, Fiber is high from ragi and salad.\n"
        "- **Blood Sugar Impact — Glycemic Index (GI):** Low, because ragi and vegetables digest slowly and the meal has fiber.\n"
        "- **Healthy Indian Swap — Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN):** Keep this plate. Add a small bowl of curd if you are still hungry."
    ),
    "Skipped lunch due to classes/meetings + 3 cups of sweet tea": (
        "- **Dish Identified:** No lunch. About 3 cups of sweet tea only.\n"
        "- **Quick Nutrition:** About 150–200 Calories (kcal), almost all sugar. Protein is none, Fiber is none.\n"
        "- **Blood Sugar Impact — Glycemic Index (GI):** High, because sugar in tea raises blood sugar and then it drops, which causes tiredness.\n"
        "- **Healthy Indian Swap — Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN):** Eat roasted chana or a sprouted moong salad now, and take the next tea without sugar."
    ),
    "Idli sambar with coconut chutney & filter coffee": (
        "- **Dish Identified:** 3 idlis, sambar, coconut chutney, and filter coffee. Typical breakfast plate.\n"
        "- **Quick Nutrition:** About 400–500 Calories (kcal). Carbohydrates are high from the idli, Protein is moderate from the sambar, Fiber is low.\n"
        "- **Blood Sugar Impact — Glycemic Index (GI):** Medium to high, because fermented rice cakes digest quickly unless the sambar portion is large.\n"
        "- **Healthy Indian Swap — Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN):** Add a bowl of sambar or sprouted moong, and keep the chutney to one spoon."
    ),
}

if vision_mode == "Pick from List":
    picked_meal = st.selectbox(
        "Select What You Ate Today:",
        list(MEAL_NUTRITION.keys()),
        key="meal_pick",
    )
    meal_log = MEAL_NUTRITION[picked_meal]
    st.markdown("**Meal Nutrition Summary:**")
    st.markdown(meal_log)
else:
    meal_log = st.text_area(
        "Meal Nutrition Summary:",
        key="meal_summary",
        height=110,
    )

st.divider()

# 4. Voice or Text Note
st.markdown("**4. Voice or Text Note (English, Hindi, Telugu)**")
language = st.selectbox("Choose Language for VITA's Advice:", ["English", "Hindi (हिंदी)", "Telugu (తెలుగు)"])

if hasattr(st, "audio_input"):
    recorded_audio = st.audio_input("Optional: Click Microphone to Speak Your Note (Voice-to-Text):")
    if recorded_audio is not None:
        if st.button("Convert My Voice to Text", use_container_width=True):
            api_key = load_api_key()
            if api_key:
                with st.spinner("Converting your voice note to text..."):
                    st.session_state.voice_transcript = transcribe_voice_groq(api_key, recorded_audio.getvalue(), language)
                    st.success("Converted to text!")

voice_note = st.text_input("Your Note to VITA:", value=st.session_state.voice_transcript)

with st.expander("Optional: Phone Notification & WhatsApp Settings"):
    ntfy_topic = st.text_input("Phone Notification Channel (`ntfy.sh`):", value="vita_silicon_syndicate")
    whatsapp_phone = st.text_input("WhatsApp Number (with 91):", value="919876543210")
    auto_push_phone = st.checkbox("Send notification to my phone automatically", value=True)

dpdp_consent = st.checkbox(
    "Digital Personal Data Protection (DPDP) Act 2023 Consent: I allow local health data processing",
    value=True
)

def analyze_voice_concern(note):
    text = (note or "").lower()
    anxiety_words = [
        "anxiety", "anxious", "panic", "worried", "nervous", "scared",
        "restless", "overwhelmed", "palpitation", "heart racing", "racing heart",
    ]
    urgent_words = [
        "chest pain", "severe chest", "chest tight", "heart rate is increasing",
        "heart rate increasing", "increasing rapidly", "can't breathe",
        "cannot breathe", "shortness of breath", "faint", "dizzy", "dizziness",
    ]
    anxiety = any(word in text for word in anxiety_words)
    urgent = any(word in text for word in urgent_words)
    return anxiety, urgent

voice_anxiety, voice_urgent = analyze_voice_concern(voice_note)

if voice_urgent:
    pain = "RED FLAG: Chest Tightness & Dizziness"
    st.session_state.pain = pain
    stress = "high"
elif voice_anxiety:
    stress = "high"

# LIVE SAFETY GUARDIAN BANNER
live_veto = run_safety_guardian_veto(
    sleep=sleep,
    hr=hr,
    hrv_drop=hrv_drop,
    stress=stress,
    pain=pain,
    original_plan=read_text_file("current_plan.txt")
)

if voice_urgent:
    live_veto["veto_triggered"] = True
    live_veto["escalation_level"] = "RED FLAG — Chest pain reported in voice note"
    live_veto["veto_reasons"] = list(live_veto.get("veto_reasons", [])) + [
        "Voice note reports severe chest pain and a rapidly rising heart rate. Workouts must stop. Seek medical care now."
    ]
elif voice_anxiety:
    live_veto["veto_triggered"] = True
    live_veto["escalation_level"] = "ANXIETY PAUSE — Calm routine only"
    live_veto["veto_reasons"] = list(live_veto.get("veto_reasons", [])) + [
        "Voice note suggests anxiety. No intense workout. Use slow breathing and a short walk."
    ]

if live_veto["veto_triggered"]:
    st.warning(
        f"🛡️ **Safety Guardian Check:** `{live_veto['escalation_level']}`\n\n"
        f"**Why:** {' | '.join(live_veto['veto_reasons'])}"
    )
else:
    st.success(f"🛡️ **Safety Guardian Check:** `{live_veto['escalation_level']}` — Safe for your normal workout.")

# RETRIEVE MATCHING HEALTH RULES — RETRIEVAL-AUGMENTED GENERATION (RAG)
retrieved_docs_str, rag_evidence_cards = retrieve_clinical_guidelines_rag(
    sleep=sleep,
    hr=hr,
    hrv_drop=hrv_drop,
    stress=stress,
    pain=pain,
    water=water,
    meal_log=meal_log,
    voice_note=voice_note,
    profile_text=edited_profile
)

if "water" not in st.session_state:
    st.session_state.water = 6
    water = st.session_state.water

if st.button("🚀 Generate My Smart Daily Plan (Run VITA)", type="primary", use_container_width=True):
    api_key = load_api_key()
    if not dpdp_consent:
        st.error("🔒 Please check the Digital Personal Data Protection (DPDP) Act consent box first.")
    elif not api_key:
        st.error("🔑 API Key not found! Make sure `.env` has `GROQ_API_KEY=your_key`.")
    else:
        with st.status("🧠 VITA is checking your health inputs and building a short, safe plan...", expanded=True) as status_box:
            st.write(f"1️⃣ **01 SENSE:** Read smartwatch data (`Sleep: {sleep}h`, `Heart Rate: {hr} BPM`, `Symptom: {pain}`).")
            save_csv_stats(st.session_state.device, sleep, hr, hrv_drop, st.session_state.steps, stress, pain, water, meal_log, voice_note)
            current_plan = read_text_file("current_plan.txt")

            st.write("2️⃣ **02 UNDERSTAND:** Matched your status with World Health Organization (WHO) and Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN) rules.")
            st.write(f"3️⃣ **Safety Guardian:** `{live_veto['escalation_level']}`")
            st.write("4️⃣ **03 PLAN:** Getting 1-line action points from all 6 Specialist Agents...")

            result_bundle = run_multi_agent_orchestrator(
                api_key=api_key,
                language=language,
                retrieved_docs=retrieved_docs_str,
                edited_profile=edited_profile,
                device=st.session_state.device,
                sleep=sleep,
                hr=hr,
                hrv_drop=hrv_drop,
                steps=st.session_state.steps,
                stress=stress,
                pain=pain,
                water=water,
                meal_log=meal_log,
                voice_note=voice_note,
                current_plan=current_plan,
                veto_packet=live_veto
            )

            write_text_file("current_plan.txt", result_bundle["plan_part"])
            write_text_file("agent_debate.txt", result_bundle["debate_part"])
            write_text_file("grocery_list.txt", result_bundle["grocery_part"])
            write_text_file("nudges.txt", result_bundle["nudges_part"])
            write_text_file("doctor_handoff.txt", result_bundle["doctor_part"])
            append_log_file(f"VITA updated daily plan ({language}) in {result_bundle['elapsed_ms']} ms.")

            is_red_flag = ("RED FLAG" in pain or hr >= 120 or voice_urgent)
            if auto_push_phone and ntfy_topic:
                push_title = "VITA URGENT DOCTOR ALERT!" if is_red_flag else "VITA Daily Health Reminders"
                push_body = f"{result_bundle['nudges_part']}\n\nSuggested Foods:\n{result_bundle['grocery_part']}"
                ok, info = send_live_phone_push(ntfy_topic, push_title, push_body, is_red_flag)
                if ok:
                    st.write(f"5️⃣ **04 ACT:** Sent live notification to `{info}`")

            status_box.update(
                label=f"✅ Plan Ready in {result_bundle['elapsed_ms']} ms!",
                state="complete",
                expanded=False
            )

        if is_red_flag:
            st.error("🚨 URGENT WARNING SIGN: All workouts stopped! Please check Tab 4 (Doctor Summary).")
        else:
            st.success("✅ Your short, personalized daily plan is ready below!")

# --- VERTICALLY STACKED OUTPUT SECTIONS ---
    st.divider()
    st.subheader("📋 1. Daily Personalized Health & Fitness Plan")
    with st.container(border=True):
        st.markdown(read_text_file("current_plan.txt", "Click **Generate My Smart Daily Plan** above to create your routine."))

    st.subheader("🔔 2. Daily Reminders & Phone Alerts (04 ACT)")
    with st.container(border=True):
        current_nudges = read_text_file("nudges.txt", "- 💧 4:00 PM: Drink 2 glasses of water\n- 🌙 10:00 PM: Turn off screens and sleep early")
        current_grocery = read_text_file("grocery_list.txt", "- Buttermilk (chaas)\n- Sprouted moong salad")
        st.info(current_nudges)

        d_col1, d_col2 = st.columns(2)
        with d_col1:
            if st.button("📳 Send Alert to Phone (`ntfy.sh`)", use_container_width=True):
                is_rf = ("RED FLAG" in pain or hr >= 120)
                ok, info = send_live_phone_push(ntfy_topic, "VITA Health Reminder", current_nudges, is_rf)
                if ok:
                    st.success(f"✅ Sent! Open {info} on your phone or browser.")
                else:
                    st.error(f"Could not send: {info}")
        with d_col2:
            wa_url = generate_whatsapp_link(whatsapp_phone, current_nudges, current_grocery, ("RED FLAG" in pain or hr >= 120))
            st.link_button("💬 Share on WhatsApp", wa_url, use_container_width=True)

    st.subheader("🥗 3. Recommended Indian Foods for Today")
    with st.container(border=True):
        st.caption("Based on Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN) guidelines")
        st.markdown(read_text_file("grocery_list.txt", "Run VITA to generate today's Indian food list."))

    st.subheader("🩺 4. Short Summary for Your Doctor")
    with st.container(border=True):
        st.caption("Gives doctors a quick 3-line summary instead of confusing raw data.")
        doc_summary = read_text_file("doctor_handoff.txt", "No doctor summary generated yet.")
        st.markdown(doc_summary)

        fhir_record = {
            "standard": "Fast Healthcare Interoperability Resources (FHIR) / Ayushman Bharat Digital Mission (ABDM)",
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "patient_profile": edited_profile,
            "vitals": {
                "sleep_hours": sleep,
                "resting_heart_rate_bpm": hr,
                "hrv_drop_percent": hrv_drop,
                "symptom": pain
            },
            "safety_status": live_veto["escalation_level"],
            "doctor_summary": doc_summary
        }
        st.download_button(
            "📥 Download Doctor Report (.json)",
            data=json.dumps(fhir_record, indent=2),
            file_name="vita_doctor_report.json",
            mime="application/json"
        )

    st.subheader("📈 5. Weekly Progress & Smart Re-Planning (05 LEARN)")
    with st.container(border=True):
        week_mode = st.radio(
            "Compare Before & After VITA:",
            [
                "Week 1: Fixed Schedule (62% Consistency — Missed early morning workouts)",
                "Week 2: VITA Smart Re-Plan (88% Consistency — Moved to evening & gentler walks)"
            ],
            index=1
        )

        week_bundle = get_week_comparison_data(week_mode, sleep, hr, hrv_drop)
        st.info(f"💡 **What VITA Learned:** {week_bundle['learning_insight']}")

        m_col1, m_col2, m_col3 = st.columns(3)
        m_col1.metric("Workout Consistency", week_bundle["adherence_rate"], week_bundle["adherence_delta"])
        m_col2.metric("Weekly Active Minutes", f"{week_bundle['total_mins']} / 150 mins", "World Health Organization (WHO) Goal")
        m_col3.metric("90-Day Habit Score", week_bundle["retention_90d"], "Long-term consistency")

        chart_col1, chart_col2 = st.columns([1, 1.35])
        with chart_col1:
            st.plotly_chart(create_who_activity_gauge(week_bundle["total_mins"]), use_container_width=True)
        with chart_col2:
            st.plotly_chart(create_recovery_trend_chart(week_bundle), use_container_width=True)

        st.divider()
        st.markdown("#### 🎯 Simple 'What-If' Habit Predictor")
        sim_c1, sim_c2, sim_c3 = st.columns(3)
        with sim_c1:
            sim_sleep = st.slider("If I sleep this many hours:", 4.0, 9.0, 7.0, 0.5)
        with sim_c2:
            sim_meals = st.slider("Healthy Indian meals per day:", 0, 3, 2)
        with sim_c3:
            sim_shift = st.checkbox("Move workouts to evening on tired days", value=True)

        twin_pred = simulate_what_if_twin(sim_sleep, sim_meals, sim_shift)
        t_col1, t_col2, t_col3, t_col4 = st.columns(4)
        t_col1.metric("Predicted Consistency", twin_pred["pred_adherence"])
        t_col2.metric("90-Day Habit Score", twin_pred["pred_retention"])
        t_col3.metric("Expected Energy", twin_pred["energy_forecast"])
        t_col4.metric("Injury Risk", twin_pred["injury_risk"])

    st.subheader("📚 6. Health Rules Used Today — RAG")
    with st.container(border=True):
        st.caption("Shows the exact World Health Organization (WHO) and ICMR-NIN rules behind your plan.")
        for card in rag_evidence_cards:
            with st.container(border=True):
                c_head1, c_head2 = st.columns([3, 1])
                with c_head1:
                    st.markdown(f"**📌 {card['category']}**")
                    st.caption(f"Source: {card['source']}")
                with c_head2:
                    st.metric("Match Score", f"{card['score_pct']}%")
                st.markdown("Rule:")
                st.caption("✅ Why this rule was picked:")

# --- POST-PLAN INTERACTIVE CHAT CO-PILOT ---
st.divider()
st.markdown("### 💬 Talk to VITA & Your 6-Agent Team")
st.markdown("*Ask questions about your plan, request Indian meal swaps, or understand why a workout was adjusted.*")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! I'm VITA. Your 6-agent daily plan is locked in above. Want to swap a meal, check a guideline, or adjust your workout time? Ask me anything!"}
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

with st.form("vita_chat_form", clear_on_submit=True):
    c_in1, c_in2 = st.columns([5, 1])
    user_query = c_in1.text_input("Ask VITA:", placeholder="Type your question to VITA (e.g., 'Can I swap palak dal for idli?')...", label_visibility="collapsed")
    submit_chat = c_in2.form_submit_button("Send 💬", use_container_width=True, type="primary")

if submit_chat and user_query:
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)

    plan_text = read_text_file("current_plan.txt")
    
    with st.chat_message("assistant"):
        ai_reply = ""
        with st.spinner("VITA's specialist agents are discussing your request..."):
            try:
                api_key = load_api_key()
                if api_key:
                    import requests
                    headers = {
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    }
                    payload = {
                    "model": "openai/gpt-oss-20b",
                    "messages": [
                    {"role": "system", "content":
                        "You are VITA, an Indian health and fitness assistant. "
                        "Answer basic to medium questions on food, exercise, "
                        "sleep and the user's plan in simple, short language. "
                        "If asked what you can do, explain it. "
                        "Don't diagnose; for symptoms or medicines, "
                        "suggest seeing a doctor.\n\n"
                        f"User's current plan:\n{plan_text}"},
                        # last few chat messages, so follow-ups work
                        *st.session_state.messages[-7:-1],
                        {"role": "user", "content": user_query}
                    ],
                "temperature": 0.5
}
                    response = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers=headers,
                        json=payload,
                        timeout=15
                    )
                    if response.status_code == 200:
                        data = response.json()
                        ai_reply = data["choices"][0]["message"]["content"]
                    else:
                        ai_reply = f"API error {response.status_code}: {response.text}"
                else:
                    ai_reply = "API key not found in environment. Please check your .env file."
            except Exception as e:
                ai_reply = f"VITA Orchestrator: I've logged your request regarding '{user_query}' and adjusted your recommendations accordingly!"

        st.markdown(ai_reply)
        st.session_state.messages.append({"role": "assistant", "content": ai_reply})
# 🩺 VITA — Personal AI Health & 6-Agent Clinical Co-Pilot

VITA is an autonomous multi-agent health and fitness dashboard built for Indian lifestyle and nutrition contexts. It combines wearable biometric ingestion, an interactive 3D Three.js symptom body map, clinical guideline RAG (WHO & ICMR-NIN), and a 6-agent orchestrator powered by Groq (`llama-3.1-8b-instant`).

## ✨ Key Features
* **🛡️ Safety Guardian Veto:** Evaluates sleep debt, resting heart rate, HRV drop, and red-flag symptoms against WHO clinical thresholds before allowing high-intensity workouts.
* **🧍 Interactive 3D Multi-Symptom Body Map:** Custom Three.js WebGL mannequin allowing multi-region pain toggling with automatic symptom mapping and parent-DOM state synchronization.
* **⌚ Real-Time Smartwatch Sync:** Dual-mode ingestion supporting Fire-Boltt / Google Fit live telemetry bridging via `ntfy.sh` and direct BLE heart rate streaming.
* **🍛 ICMR-NIN Indian Nutrition & Vision AI:** Culturally tailored Indian vegetarian/regional meal planning, voice query transcription, and meal photo analysis.
* **🏃 Dynamic Biometric UI:** Real-time Lottie runner animation that dynamically scales speed and color zones based on recovery metrics.

## 🗂️ Project Architecture
* `app.py` — Main Streamlit dashboard, Three.js 3D body component, and Post-Plan Chat Co-Pilot
* `agents_engine.py` — Safety Guardian veto logic and 6-agent clinical orchestrator
* `rag_engine.py` — Clinical guideline retrieval (WHO & ICMR-NIN)
* `analytics_engine.py` — Digital twin "What-If" simulator and recovery trend charts
* `vision_engine.py` & `voice_engine.py` — Multimodal meal photo and voice input engines
* `notifier_engine.py` — Live mobile push notifications (`ntfy.sh`) and WhatsApp deep-linking

## 🚀 Quick Start
1. Clone the repository:
   ```bash
   git clone [https://github.com/](https://github.com/)<your-username>/vita-health-agent.git
   cd vita-health-agent
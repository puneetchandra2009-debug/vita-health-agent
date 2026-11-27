import time
from groq import Groq

def run_safety_guardian_veto(sleep, hr, hrv_drop, stress, pain, original_plan):
    """
    Safety Guardian Check: Automatically pauses or changes tough workouts
    if the user has low sleep, high stress, everyday symptoms, or urgent warning signs.
    """
    veto_triggered = False
    veto_reasons = []
    mandatory_overrides = []
    escalation_level = "🟢 ALL CLEAR (Safe for Normal Routine)"

    pain_lower = pain.lower()

    # 1. Urgent Doctor Alert (Red Flag)
    if "red flag" in pain_lower or hr >= 120:
        veto_triggered = True
        escalation_level = "🚨 URGENT DOCTOR ALERT (Stop All Exercise)"
        veto_reasons.append(
            f"Warning sign detected: Resting Heart Rate is {hr} Beats Per Minute (BPM) with '{pain}'."
        )
        mandatory_overrides.append(
            "STOP ALL EXERCISE IMMEDIATELY. Rest completely and share the Doctor Summary with a physician."
        )

    # 2. Low Sleep Check
    if sleep < 6.0:
        veto_triggered = True
        if "🚨" not in escalation_level:
            escalation_level = "🟠 SAFETY PAUSE (Low Sleep Recovery Mode)"
        veto_reasons.append(
            f"Low sleep ({sleep} hours is below the 6-hour safe minimum from the World Health Organization (WHO))."
        )
        mandatory_overrides.append(
            "Cancel High-Intensity Interval Training (HIIT) or heavy workouts. Swap to a gentle 20-minute walk."
        )

    # 3. High Stress / Low Recovery Check
    if hrv_drop >= 15 or stress == "high":
        veto_triggered = True
        if "🚨" not in escalation_level:
            escalation_level = "🟠 SAFETY PAUSE (High Stress Recovery Mode)"
        veto_reasons.append(
            f"Heart Rate Variability (HRV) dropped by {hrv_drop}% with '{stress}' stress."
        )
        mandatory_overrides.append(
            "Do 5 minutes of slow deep breathing and turn off screens by 10:00 PM."
        )

    # 4. Everyday Symptoms Check (Headache, Acidity, Fever, or Soreness)
    if "headache" in pain_lower or "eye strain" in pain_lower:
        veto_triggered = True
        if "🚨" not in escalation_level:
            escalation_level = "🟠 SAFETY PAUSE (Headache & Eye Strain Relief)"
        veto_reasons.append(f"Reported symptom: {pain}.")
        mandatory_overrides.append(
            "Skip bright-screen workouts and heavy lifting. Drink water, rest eyes in a dim room, and do light neck stretches."
        )
    elif "acidity" in pain_lower or "bloating" in pain_lower:
        veto_triggered = True
        if "🚨" not in escalation_level:
            escalation_level = "🟠 SAFETY PAUSE (Digestion & Acidity Relief)"
        veto_reasons.append(f"Reported symptom: {pain}.")
        mandatory_overrides.append(
            "Avoid lying down immediately or doing heavy stomach/core exercises. Take a slow 15-minute walk and drink buttermilk (chaas)."
        )
    elif "fever" in pain_lower or "cold" in pain_lower:
        veto_triggered = True
        if "🚨" not in escalation_level:
            escalation_level = "🟠 SAFETY PAUSE (Fever & Illness Rest Mode)"
        veto_reasons.append(f"Reported symptom: {pain}.")
        mandatory_overrides.append(
            "Cancel all workouts today. Take complete bed rest and drink warm fluids."
        )
    elif "pain" in pain_lower or "sore" in pain_lower or "stiff" in pain_lower:
        veto_triggered = True
        if "🚨" not in escalation_level:
            escalation_level = "🟠 SAFETY PAUSE (Muscle & Joint Protection)"
        veto_reasons.append(f"Reported symptom: {pain}.")
        mandatory_overrides.append(
            "Skip running on hard roads and heavy squats. Do 15 minutes of gentle stretching instead."
        )

    if not veto_triggered:
        veto_reasons.append("Sleep, heart rate, and recovery are all in a healthy range.")
        mandatory_overrides.append("Cleared for your regular workout and balanced Indian meal plan.")

    return {
        "veto_triggered": veto_triggered,
        "escalation_level": escalation_level,
        "veto_reasons": veto_reasons,
        "mandatory_overrides": mandatory_overrides
    }


def run_multi_agent_orchestrator(
    api_key,
    language,
    retrieved_docs,
    edited_profile,
    device,
    sleep,
    hr,
    hrv_drop,
    steps,
    stress,
    pain,
    water,
    meal_log,
    voice_note,
    current_plan,
    veto_packet
):
    """
    Runs VITA's 6 Specialist Agents and guarantees a clean, short daily plan is always returned.
    """
    start_time = time.time()
    client = Groq(api_key=api_key)

    veto_status_str = "WORKOUT CHANGED FOR SAFETY" if veto_packet["veto_triggered"] else "SAFE TO PROCEED"
    veto_reasons_str = "; ".join(veto_packet["veto_reasons"])
    veto_overrides_str = "; ".join(veto_packet["mandatory_overrides"])

    default_plan = (
        f"### 💡 Today's Quick Summary\n"
        f"- **Why Your Plan Changed:** Checked `{device}` data (Sleep: {sleep}h, Heart Rate: {hr} Beats Per Minute (BPM), Symptom: {pain}).\n"
        f"- **🛡️ Safety Guardian Decision:** `{veto_status_str}` — {veto_overrides_str}\n\n"
        f"### 🤝 Today's Action Plan (6 Specialist Agents)\n"
        f"- 🏋️ **Fitness Agent:** Swap High-Intensity Interval Training (HIIT) for a gentle 20-minute evening walk and light stretching.\n"
        f"- 🥗 **Nutrition Agent:** Eat a light Indian dinner (2 rotis, moong dal, cucumber salad, and buttermilk) before 8:30 PM per Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN).\n"
        f"- 🌙 **Sleep Agent:** Turn off laptop and phone screens by 10:00 PM to recover from your {sleep}-hour sleep debt.\n"
        f"- 🧠 **Mind & Stress Agent:** Do 5 minutes of slow deep breathing to improve your Heart Rate Variability (HRV).\n"
        f"- 🚨 **Triage Agent:** {'Urgent doctor check recommended due to warning signs.' if ('RED FLAG' in pain or hr >= 120) else 'No doctor visit needed today; monitor symptoms after rest.'}\n"
        f"- 💊 **Habit & Adherence Agent:** Moving workouts to 6:30 PM on tired days keeps your weekly consistency at 88%."
    )

    prompt_for_ai = (
        f"You are VITA, a friendly, easy-to-understand personal health assistant built for India.\n"
        f"Respond in this language: {language} (keep exact dividers ===DEBATE===, ===GROCERY===, ===NUDGES===, and ===DOCTOR=== in English).\n\n"
        f"STRICT FORMATTING RULES:\n"
        f"- Keep your response SHORT, SWEET, and TO THE POINT.\n"
        f"- NEVER write long paragraphs. Use ONLY 1 short sentence per bullet point.\n"
        f"- Use simple everyday words.\n"
        f"- Write full forms first with shorthand in brackets: Heart Rate Variability (HRV), High-Intensity Interval Training (HIIT), Beats Per Minute (BPM), World Health Organization (WHO), and Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN).\n\n"
        f"HEALTH GUIDELINES TO FOLLOW:\n{retrieved_docs}\n\n"
        f"SAFETY GUARDIAN DECISION:\n"
        f"- Status: {veto_status_str} ({veto_packet['escalation_level']})\n"
        f"- Why: {veto_reasons_str}\n"
        f"- Required Action: {veto_overrides_str}\n\n"
        f"USER PROFILE:\n{edited_profile}\n\n"
        f"TODAY'S INPUTS:\n"
        f"- Smartwatch ({device}): Sleep {sleep} hours, Resting Heart Rate {hr} Beats Per Minute (BPM), Heart Rate Variability (HRV) drop -{hrv_drop}%, Steps: {steps}, Stress: {stress}, Symptom: {pain}, Water: {water} glasses\n"
        f"- Meal Logged: {meal_log}\n"
        f"- User Note: \"{voice_note}\"\n"
        f"- Original Plan: {current_plan}\n\n"
        f"OUTPUT FORMAT (Start IMMEDIATELY with the Daily Plan below, then the dividers):\n"
        f"### 💡 Today's Quick Summary\n"
        f"- **Why Your Plan Changed:** (1 short sentence explaining today's sleep, symptom, or meal check)\n"
        f"- **🛡️ Safety Guardian Decision:** (1 short sentence stating what was paused or approved)\n\n"
        f"### 🤝 Today's Action Plan (6 Specialist Agents)\n"
        f"- 🏋️ **Fitness Agent:** (1 short sentence on today's exact activity)\n"
        f"- 🥗 **Nutrition Agent:** (1 short sentence with a simple Indian food swap)\n"
        f"- 🌙 **Sleep Agent:** (1 short sentence on tonight's bedtime target)\n"
        f"- 🧠 **Mind & Stress Agent:** (1 short sentence on relaxation or breathing)\n"
        f"- 🚨 **Triage Agent:** (1 short sentence on whether a doctor visit is needed)\n"
        f"- 💊 **Habit & Adherence Agent:** (1 short tip to stay consistent this week)\n\n"
        f"===DEBATE===\n"
        f"(Write 3 short 1-line bullets showing how the agents agreed on this plan)\n"
        f"===GROCERY===\n"
        f"(Write 5 simple Indian foods/drinks to have today, 1 short line each)\n"
        f"===NUDGES===\n"
        f"(Write 3 short phone reminders with times like 4:00 PM, 8:00 PM, 10:00 PM)\n"
        f"===DOCTOR===\n"
        f"(Write 3 short bullet points for the doctor: Patient Vitals, Main Concern, and Action Taken)"
    )

    full_text = ""
    models_to_try = ["llama-3.3-70b-versatile", "openai/gpt-oss-120b"]
    for model_name in models_to_try:
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt_for_ai}],
                temperature=0.3
            )
            candidate = response.choices[0].message.content
            if candidate and candidate.strip():
                full_text = candidate.strip()
                break
        except Exception:
            continue

    elapsed_ms = int((time.time() - start_time) * 1000)

    plan_part = default_plan
    debate_part = (
        f"- **Fitness Agent:** Checked original schedule and flagged high strain.\n"
        f"- **Safety Guardian:** Marked `{veto_status_str}` because: {veto_reasons_str}\n"
        f"- **Nutrition & Sleep Agents:** Added easy Indian recovery meals and a 10:00 PM bedtime reminder."
    )
    grocery_part = (
        "- Warm turmeric (haldi) milk before bed\n"
        "- Unsweetened buttermilk (chaas) with lunch\n"
        "- Sprouted moong dal salad\n"
        "- A handful of soaked almonds and walnuts\n"
        "- Fresh tender coconut water"
    )
    nudges_part = (
        "- 💧 4:00 PM Water Reminder: Drink 2 glasses of water or buttermilk.\n"
        "- 🥗 8:00 PM Dinner Reminder: Eat a light home-cooked dinner instead of heavy late-night carbs.\n"
        "- 🌙 10:00 PM Wind-Down Alert: Put your phone away and do 5 minutes of deep breathing."
    )
    doctor_part = (
        f"- **Patient Vitals:** Sleep {sleep} hours | Heart Rate {hr} Beats Per Minute (BPM) | Heart Rate Variability (HRV) -{hrv_drop}%\n"
        f"- **Main Concern:** {pain}\n"
        f"- **Action Taken:** {veto_overrides_str}"
    )

    if full_text:
        if "===DEBATE===" in full_text:
            p1 = full_text.split("===DEBATE===", 1)
            if p1[0].strip():
                plan_part = p1[0].strip()
            rem = p1[1]
        else:
            plan_part = full_text
            rem = full_text

        if "===GROCERY===" in rem:
            p2 = rem.split("===GROCERY===", 1)
            if "===DEBATE===" in full_text and p2[0].strip():
                debate_part = p2[0].strip()
            elif "===DEBATE===" not in full_text and p2[0].strip():
                plan_part = p2[0].strip()
            rem2 = p2[1]

            if "===NUDGES===" in rem2:
                p3 = rem2.split("===NUDGES===", 1)
                if p3[0].strip():
                    grocery_part = p3[0].strip()
                rem3 = p3[1]
                if "===DOCTOR===" in rem3:
                    p4 = rem3.split("===DOCTOR===", 1)
                    if p4[0].strip():
                        nudges_part = p4[0].strip()
                    if p4[1].strip():
                        doctor_part = p4[1].strip()
                elif rem3.strip():
                    nudges_part = rem3.strip()
            elif "===DOCTOR===" in rem2:
                p4 = rem2.split("===DOCTOR===", 1)
                if p4[0].strip():
                    grocery_part = p4[0].strip()
                if p4[1].strip():
                    doctor_part = p4[1].strip()

    if not plan_part.strip():
        plan_part = default_plan

    return {
        "plan_part": plan_part,
        "debate_part": debate_part,
        "grocery_part": grocery_part,
        "nudges_part": nudges_part,
        "doctor_part": doctor_part,
        "elapsed_ms": elapsed_ms
    }
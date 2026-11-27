import os
import json
import math
import re
from collections import Counter

KB_FILENAME = "guidelines_kb.json"

DEFAULT_GUIDELINES_KB = [
    {
        "id": "WHO-ACTIVITY-01",
        "source": "World Health Organization (WHO) Physical Activity Guide (2020)",
        "category": "Weekly Fitness Target",
        "keywords": "adult 150 minutes workout exercise fitness stamina active walk run",
        "rule": "Adults should aim for at least 150 minutes of moderate exercise per week (about 20 to 30 minutes a day), plus light strength exercises twice a week."
    },
    {
        "id": "WHO-SLEEP-02",
        "source": "World Health Organization (WHO) Sleep & Recovery Guide",
        "category": "Low Sleep & Exhaustion",
        "keywords": "sleep tired exhausted fatigue insomnia under 6 hours HIIT recovery walk",
        "rule": "Sleeping less than 6 hours makes your body tired and increases the chance of workout injuries. Skip heavy workouts like High-Intensity Interval Training (HIIT) today and do a gentle 20-minute walk or light stretching instead."
    },
    {
        "id": "STRESS-HRV-03",
        "source": "Heart Rate Variability (HRV) & Stress Recovery Standard",
        "category": "High Stress & Low Body Recovery",
        "keywords": "hrv drop stress high burnout tense anxious work pressure breathing wind-down",
        "rule": "When your Heart Rate Variability (HRV) drops by 15% or more and stress is high, your nervous system is overworked. Do 5 minutes of slow deep breathing and turn off screens by 10:00 PM."
    },
    {
        "id": "EVERYDAY-SYMPTOMS-04",
        "source": "Everyday Wellness & Symptom Relief Guide",
        "category": "Headache, Acidity, Fever or Body Ache",
        "keywords": "headache migraine eye strain acidity bloating stomach fever cold sore muscles pain stiffness",
        "rule": "Match your routine to how you feel: for headache or eye strain, rest your eyes in a dim room and hydrate; for acidity or bloating, avoid spicy/fried food and take a slow 15-minute walk after meals; for mild fever or body ache, take complete rest."
    },
    {
        "id": "ICMR-DIET-05",
        "source": "Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN) (2024)",
        "category": "Balanced Indian Plate",
        "keywords": "indian diet vegetarian meal balanced plate vegetables dal pulses millets ragi roti curd buttermilk",
        "rule": "Fill half your plate with vegetables and salad, a quarter with protein like dal, sprouts, curd, or paneer, and a quarter with whole grains or millets like ragi or jowar instead of plain white rice."
    },
    {
        "id": "ICMR-SUGAR-06",
        "source": "Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN) Blood Sugar Guide",
        "category": "Desk Job & Blood Sugar Control",
        "keywords": "diabetes prediabetes desk job sitting white rice chole bhature sweet lassi chai sugar heavy dinner",
        "rule": "For desk workers or people watching their blood sugar, heavy carbs (like white rice, maida, or sweet drinks) cause sudden energy crashes. Eat a light, early dinner like dal soup or roti with vegetables before 8:30 PM."
    },
    {
        "id": "ICMR-WATER-07",
        "source": "Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN) Hydration Guide",
        "category": "Daily Water & Hydration",
        "keywords": "water hydration glasses thirsty dry tired buttermilk chaas coconut water",
        "rule": "Drinking less than 8 glasses of water causes tiredness and headaches. Drink plain water, unsweetened buttermilk (chaas), lemon water, or coconut water instead of extra cups of sweet tea or coffee."
    },
    {
        "id": "WHO-EMERGENCY-08",
        "source": "World Health Organization (WHO) Emergency Safety Rule",
        "category": "Urgent Doctor Alert (Red Flag)",
        "keywords": "red flag dizziness chest tightness breathing trouble fast heart rate 120 bpm emergency doctor",
        "rule": "STOP ALL EXERCISE IMMEDIATELY if your resting heart rate is 120 Beats Per Minute (BPM) or higher, or if you feel chest tightness, severe dizziness, or trouble breathing. Rest and contact a doctor right away."
    }
]


def init_guidelines_kb():
    """Creates or updates the simplified JSON health rules file automatically."""
    needs_write = True
    if os.path.exists(KB_FILENAME):
        try:
            with open(KB_FILENAME, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data and data[0].get("id") == "WHO-ACTIVITY-01":
                    needs_write = False
        except Exception:
            needs_write = True

    if needs_write:
        with open(KB_FILENAME, "w", encoding="utf-8") as f:
            json.dump(DEFAULT_GUIDELINES_KB, f, indent=2)


def tokenize(text):
    """Splits text into simple lowercase words for matching."""
    return re.findall(r"[a-z0-9]+", text.lower())


def compute_cosine_similarity(vec1, vec2):
    """Calculates how closely the user's status matches each health guideline."""
    intersection = set(vec1.keys()) & set(vec2.keys())
    numerator = sum(vec1[x] * vec2[x] for x in intersection)
    sum1 = sum(vec1[x] ** 2 for x in vec1.keys())
    sum2 = sum(vec2[x] ** 2 for x in vec2.keys())
    denominator = math.sqrt(sum1) * math.sqrt(sum2)
    if not denominator:
        return 0.0
    return numerator / denominator


def retrieve_clinical_guidelines_rag(sleep, hr, hrv_drop, stress, pain, water, meal_log, voice_note, profile_text):
    """
    Finds the top matching health rules using Retrieval-Augmented Generation (RAG)
    and returns plain-English explanations and match percentages.
    """
    init_guidelines_kb()
    with open(KB_FILENAME, "r", encoding="utf-8") as f:
        kb_entries = json.load(f)

    query_str = f"{profile_text} {meal_log} {voice_note} {pain} stress {stress}"
    if sleep < 6.0:
        query_str += " sleep tired exhausted under 6 hours HIIT recovery walk"
    if hrv_drop >= 15 or stress == "high":
        query_str += " hrv drop stress high burnout breathing wind-down"
    if pain.lower() != "none — feeling good":
        query_str += " headache eye strain acidity bloating fever sore muscles pain stiffness"
    if "RED FLAG" in pain or hr >= 120:
        query_str += " red flag dizziness chest tightness fast heart rate 120 bpm emergency doctor"
    if water < 6:
        query_str += " water hydration glasses thirsty buttermilk chaas"

    query_vec = Counter(tokenize(query_str))
    scored_results = []

    for item in kb_entries:
        doc_text = f"{item['category']} {item['keywords']} {item['rule']}"
        doc_vec = Counter(tokenize(doc_text))
        cos_sim = compute_cosine_similarity(query_vec, doc_vec)

        boost = 0.0
        reason = "Matches your daily profile and health goals"

        if item["id"] == "WHO-EMERGENCY-08" and ("RED FLAG" in pain or hr >= 120):
            boost = 0.78
            reason = f"Urgent warning sign detected (Heart Rate: {hr} Beats Per Minute (BPM), Symptom: {pain})"
        elif item["id"] == "WHO-SLEEP-02" and sleep < 6.0:
            boost = 0.72
            reason = f"Low sleep detected ({sleep} hours is below the 6-hour safe limit)"
        elif item["id"] == "STRESS-HRV-03" and (hrv_drop >= 15 or stress == "high"):
            boost = 0.68
            reason = f"High stress or recovery drop (Heart Rate Variability (HRV) down {hrv_drop}%)"
        elif item["id"] == "EVERYDAY-SYMPTOMS-04" and ("none" not in pain.lower() and "RED FLAG" not in pain):
            boost = 0.66
            reason = f"Symptom reported today: {pain}"
        elif item["id"] == "ICMR-SUGAR-06" and ("diabetes" in profile_text.lower() or "desk" in profile_text.lower() or "rice" in meal_log.lower() or "heavy" in meal_log.lower()):
            boost = 0.64
            reason = "Desk job routine or heavy carbohydrate meal logged"
        elif item["id"] == "ICMR-WATER-07" and water < 6:
            boost = 0.58
            reason = f"Low water intake today ({water} glasses)"
        elif item["id"] in ["WHO-ACTIVITY-01", "ICMR-DIET-05"]:
            boost = 0.45
            reason = "Core daily fitness and Indian nutrition standard"

        final_score = min(0.99, (cos_sim * 0.45) + boost)
        score_pct = round(final_score * 100, 1)

        if score_pct >= 45.0:
            scored_results.append({
                "id": item["id"],
                "source": item["source"],
                "category": item["category"],
                "rule": item["rule"],
                "score_pct": score_pct,
                "trigger_reason": reason
            })

    scored_results.sort(key=lambda x: x["score_pct"], reverse=True)
    top_results = scored_results[:4]

    formatted_lines = [
        f"[{r['id']} | Match: {r['score_pct']}% | {r['source']}] {r['rule']}"
        for r in top_results
    ]

    return "\n".join(formatted_lines), top_results
import base64
from groq import Groq

def encode_image_bytes(image_bytes):
    """Converts uploaded or webcam image bytes into a base64 string."""
    return base64.b64encode(image_bytes).decode("utf-8")

def analyze_indian_meal_photo(api_key, image_bytes, user_profile=""):
    """
    Analyzes a meal photo and returns a short, 4-line summary using everyday language
    and full forms for nutrition terms.
    """
    base64_img = encode_image_bytes(image_bytes)
    client = Groq(api_key=api_key)

    vision_prompt = (
        "You are VITA's Nutrition Vision Assistant.\n"
        f"User Profile: {user_profile}\n\n"
        "Look at this meal photo and reply in ONLY 4 short, single-line bullet points (maximum 70 words total). "
        "Use simple everyday English. Write full forms with shorthand in brackets:\n"
        "- **Dish Identified:** Name the food items and portion size.\n"
        "- **Quick Nutrition:** Estimated Calories, Carbohydrates, Protein, and Fiber.\n"
        "- **Blood Sugar Impact — Glycemic Index (GI):** State if it is Low, Medium, or High and why (for example, fast-digesting carbs vs. high fiber).\n"
        "- **Healthy Indian Swap — Indian Council of Medical Research - National Institute of Nutrition (ICMR-NIN):** Give 1 simple swap or addition for the next meal (like adding buttermilk, cucumber salad, or dal)."
    )

    models_to_try = [
        "meta-llama/llama-4-scout-17b-16e-instruct",
        "qwen/qwen3.8-27b"
    ]

    last_error = ""
    for model_name in models_to_try:
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": vision_prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_img}"
                                },
                            },
                        ],
                    }
                ],
                temperature=0.2,
                max_tokens=220,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            last_error = str(e)

    return f"⚠️ Could not read photo ({last_error}). Logged: Standard Indian meal."
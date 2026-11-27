import os
from groq import Groq

# Safe: loads from your local .env or environment variables
API_KEY = os.environ.get("GROQ_API_KEY")

def main():
    # 1. OBSERVE: Read the user's files
    profile = read_text_file("profile.txt")
    current_plan = read_text_file("current_plan.txt")
    stats = read_csv_stats("daily_stats.csv")

    print("--- 1. READING CURRENT PLAN ---")
    print(current_plan)
    print("\n--- 2. AI AGENT IS THINKING... ---")

    # 2. REASON & PLAN: Create the instructions for the AI
    prompt_for_ai = (
        f"You are an autonomous Fitness and Wellness Scheduling Agent.\n\n"
        f"USER PROFILE:\n{profile}\n\n"
        f"TODAY'S SMARTWATCH STATS:\n{stats}\n\n"
        f"ORIGINAL SCHEDULE:\n{current_plan}\n\n"
        f"INSTRUCTIONS:\n"
        f"1. Under a heading called 'AGENT REASONING:', briefly explain why the original "
        f"workout should be adjusted based on the sleep, heart rate, and joint discomfort stats.\n"
        f"2. Under a heading called 'UPDATED SCHEDULE:', write a modified, low-impact workout "
        f"and hydration/nutrition plan for today.\n"
        f"3. End with the line: 'Status: Automatically updated by AI Agent'"
    )

    # 3. CALL THE AI BRAIN
    client = Groq(api_key=API_KEY)
    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt_for_ai}]
    )
    ai_decision = response.choices[0].message.content.replace("\u202f", " ")  # Replace non-breaking spaces with regular spaces

    # 4. ACT: Overwrite current_plan.txt with the AI's new schedule
    update_plan_file(ai_decision)

    print("--- 3. ACTION COMPLETE! ---")
    print("The AI has automatically rewritten 'current_plan.txt'. Here is the new content:\n")
    print(ai_decision)


# Helper function to read .txt files
def read_text_file(filename):
    with open(filename, "r", encoding="utf-8") as file:
        return file.read().strip()


# Helper function to read .csv files
def read_csv_stats(filename):
    stats_dict = {}
    with open(filename, "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        for row in reader:
            stats_dict[row["metric"]] = row["value"]
    return stats_dict


# Helper function to write the new plan to the file
def update_plan_file(new_plan):
    with open("current_plan.txt", "w", encoding="utf-8") as file:
        file.write(new_plan)


if __name__ == "__main__":
    main()
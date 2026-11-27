import plotly.graph_objects as go

def get_week_comparison_data(week_mode, today_sleep, today_hr, today_hrv_drop):
    """
    Compares Week 1 (Fixed Schedule) vs. Week 2 (VITA Smart Re-Planned Schedule).
    """
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    if "Week 1" in week_mode:
        return {
            "days": days,
            "active_mins": [30, 0, 0, 25, 0, 20, 20],
            "total_mins": 95,
            "adherence_rate": "62%",
            "adherence_delta": "Missed 3 morning workouts",
            "retention_90d": "54%",
            "sleep_trend": [5.2, 4.9, 5.1, 5.5, 4.7, 5.0, today_sleep],
            "hrv_drop_trend": [16, 20, 24, 18, 25, 21, today_hrv_drop],
            "learning_insight": (
                "Week 1 Problem: You slept under 5.5 hours after late-night work and skipped 3 early morning "
                "High-Intensity Interval Training (HIIT) workouts because your body was exhausted."
            )
        }
    else:
        return {
            "days": days,
            "active_mins": [25, 30, 20, 25, 25, 15, 25],
            "total_mins": 165,
            "adherence_rate": "88%",
            "adherence_delta": "+26% improvement with VITA",
            "retention_90d": "91%",
            "sleep_trend": [6.5, 6.8, 7.0, 6.7, 7.1, 7.4, max(today_sleep, 6.8)],
            "hrv_drop_trend": [12, 9, 6, 8, 5, 4, min(today_hrv_drop, 6)],
            "learning_insight": (
                "Week 2 What VITA Learned (05 LEARN): Gentler days worked! VITA moved your workouts to 6:30 PM "
                "and swapped tough workouts for 25-minute walks on low-sleep days, boosting consistency from 62% to 88%."
            )
        }


def create_who_activity_gauge(total_mins, goal_mins=150):
    """
    Builds a clean speedometer chart that fits inside its column without clipping the title.
    """
    bar_color = "#22c55e" if total_mins >= goal_mins else "#f59e0b"

    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=total_mins,
        number={"suffix": " mins", "font": {"size": 28}},
        delta={"reference": goal_mins, "increasing": {"color": "#22c55e"}, "decreasing": {"color": "#ef4444"}},
        title={
            "text": "Weekly Exercise Goal<br><span style='font-size:12px;color:#94a3b8'>WHO 150-Min Target</span>",
            "font": {"size": 15}
        },
        gauge={
            "axis": {"range": [0, 200], "tickwidth": 1},
            "bar": {"color": bar_color},
            "steps": [
                {"range": [0, 100], "color": "rgba(239, 68, 68, 0.2)"},
                {"range": [100, 150], "color": "rgba(245, 158, 11, 0.2)"},
                {"range": [150, 200], "color": "rgba(34, 197, 94, 0.2)"}
            ],
            "threshold": {
                "line": {"color": "#ef4444", "width": 4},
                "thickness": 0.8,
                "value": goal_mins
            }
        }
    ))
    fig.update_layout(
        height=310,
        margin=dict(l=25, r=25, t=65, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": "#e2e8f0"}
    )
    return fig


def create_recovery_trend_chart(data_bundle):
    """
    Builds a 7-day chart with the legend placed cleanly below the X-axis so it never overlaps the title.
    """
    days = data_bundle["days"]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=days,
        y=data_bundle["active_mins"],
        name="Daily Exercise (Mins)",
        marker_color="#3b82f6",
        opacity=0.85
    ))

    fig.add_trace(go.Scatter(
        x=days,
        y=data_bundle["hrv_drop_trend"],
        name="Body Fatigue / HRV Drop %",
        mode="lines+markers",
        line=dict(color="#ef4444", width=3),
        marker=dict(size=8)
    ))

    fig.update_layout(
        title=dict(
            text="7-Day Exercise Minutes vs. Body Fatigue Trend",
            font=dict(size=15),
            x=0.0,
            y=0.95
        ),
        height=310,
        margin=dict(l=20, r=20, t=45, b=65),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": "#e2e8f0"},
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5
        )
    )
    return fig


def simulate_what_if_twin(proj_sleep, proj_icmr_meals, evening_shift_enabled):
    """
    Simple 'What-If' Habit Predictor showing how sleep and healthy meals
    improve next week's workout consistency and energy levels.
    """
    base_adherence = 58
    sleep_bonus = int((proj_sleep - 5.0) * 6)
    diet_bonus = int(proj_icmr_meals * 2.5)
    shift_bonus = 14 if evening_shift_enabled else 0

    pred_adherence = max(35, min(98, base_adherence + sleep_bonus + diet_bonus + shift_bonus))
    pred_retention = max(40, min(96, pred_adherence + 3))

    if proj_sleep < 6.0:
        injury_risk = "High (Tired body)"
        energy_forecast = "Low Energy"
    elif proj_sleep < 7.0:
        injury_risk = "Medium (Recovering)"
        energy_forecast = "Steady Energy"
    else:
        injury_risk = "Low (Well rested)"
        energy_forecast = "High Energy"

    return {
        "pred_adherence": f"{pred_adherence}%",
        "pred_retention": f"{pred_retention}%",
        "injury_risk": injury_risk,
        "energy_forecast": energy_forecast
    }
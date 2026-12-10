"""
Expense Tracker (showcase edition) - a complete Streamlit app.

What it does
- Starts with realistic DEMO DATA so there is something to explore straight away
- Add, search, delete and download expenses
- Filter by month and category
- Dashboard: summary cards, budget bar, donut chart, daily and monthly charts
- Insights: biggest expense, busiest weekday, daily average, month-end forecast
- Everything is saved in expenses.json

Run with:  python -m streamlit run app.py
"""

import calendar
import json
import random
import uuid
from datetime import date, timedelta
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA_FILE = Path(__file__).parent / "expenses.json"
CURRENCY = "$"  # change to any symbol you like

# Every category gets its own emoji and colour
CATEGORIES = {
    "Food":      {"emoji": "🍔", "color": "#F97316"},
    "Transport": {"emoji": "🚌", "color": "#06B6D4"},
    "Study":     {"emoji": "📚", "color": "#7C3AED"},
    "Shopping":  {"emoji": "🛍️", "color": "#EC4899"},
    "Bills":     {"emoji": "💡", "color": "#EAB308"},
    "Fun":       {"emoji": "🎮", "color": "#10B981"},
    "Other":     {"emoji": "✨", "color": "#64748B"},
}
NAMES = list(CATEGORIES)
COLORS = [CATEGORIES[c]["color"] for c in NAMES]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def label(category):
    """'Food' -> '🍔 Food'"""
    return f"{CATEGORIES[category]['emoji']} {category}"


def money(amount):
    """1234.5 -> '$1,234.50'"""
    return f"{CURRENCY}{amount:,.2f}"


# ---------- Styling ----------

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;600;700;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {
    font-family: 'Poppins', sans-serif;
}
footer { visibility: hidden; }
.block-container { padding-top: 2rem; max-width: 1250px; }

/* Colours below use transparency or 'inherit', so they look right in light and dark mode */
.hero {
    background: linear-gradient(120deg, #4F46E5 0%, #7C3AED 30%, #EC4899 70%, #F59E0B 100%);
    padding: 1.8rem 2.2rem; border-radius: 24px; color: white; margin-bottom: 1.2rem;
    box-shadow: 0 14px 34px rgba(124, 58, 237, 0.35);
}
.hero h1 { color: white; margin: 0; font-size: 2.3rem; font-weight: 800; }
.hero p  { margin: 0.35rem 0 0; opacity: 0.95; font-size: 1.05rem; }

.demo-note {
    background: rgba(245, 158, 11, 0.16); border: 1px dashed #F59E0B; color: inherit;
    padding: 0.7rem 1rem; border-radius: 14px; margin-bottom: 1rem; font-size: 0.92rem;
}

.card {
    border-radius: 20px; padding: 1.1rem 1.3rem; color: white; height: 100%;
    box-shadow: 0 8px 20px rgba(0, 0, 0, 0.18); transition: transform 0.2s, box-shadow 0.2s;
}
.card:hover { transform: translateY(-4px); box-shadow: 0 14px 28px rgba(0, 0, 0, 0.25); }
.card .icon  { font-size: 1.7rem; }
.card .label { font-size: 0.78rem; opacity: 0.92; text-transform: uppercase; letter-spacing: 0.08em; }
.card .value { font-size: 1.85rem; font-weight: 800; line-height: 1.25; }
.card .sub   { font-size: 0.82rem; opacity: 0.95; min-height: 1.2rem; }

.insight {
    background: rgba(124, 58, 237, 0.09); border: 1px solid rgba(124, 58, 237, 0.2);
    border-left: 6px solid #7C3AED; border-radius: 18px; padding: 1rem 1.2rem;
    display: flex; gap: 0.9rem; height: 100%; align-items: center; color: inherit;
}
.insight .i-icon  { font-size: 2rem; }
.insight .i-title { font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.07em; opacity: 0.65; }
.insight .i-value { font-size: 1.25rem; font-weight: 700; }
.insight .i-note  { font-size: 0.82rem; opacity: 0.7; }

.bar-wrap { background: rgba(128, 128, 128, 0.28); border-radius: 999px; height: 24px; overflow: hidden; }
.bar-fill { height: 100%; border-radius: 999px; }

section[data-testid="stSidebar"] {
    background-image: linear-gradient(180deg, rgba(124, 58, 237, 0.16), rgba(236, 72, 153, 0.12));
}
div.stButton > button, div.stFormSubmitButton > button, div.stDownloadButton > button {
    background: linear-gradient(135deg, #7C3AED, #EC4899); color: white;
    border: none; border-radius: 12px; font-weight: 700;
}
div.stButton > button:hover, div.stFormSubmitButton > button:hover,
div.stDownloadButton > button:hover { filter: brightness(1.1); color: white; }

/* Purple accents instead of Streamlit's default red */
span[data-baseweb="tag"] { background-color: #7C3AED !important; color: white !important; }
button[data-baseweb="tab"] { font-weight: 700; font-size: 1.05rem; }
button[data-baseweb="tab"][aria-selected="true"] { color: #8B5CF6; }
div[data-baseweb="tab-highlight"] { background-color: #8B5CF6 !important; }
h2, h3 { font-weight: 700; }
</style>
"""


def card(icon, title, value, start, end, sub=""):
    return (
        f'<div class="card" style="background: linear-gradient(135deg, {start}, {end});">'
        f'<div class="icon">{icon}</div><div class="label">{title}</div>'
        f'<div class="value">{value}</div><div class="sub">{sub}</div></div>'
    )


def insight(icon, title, value, note, color):
    return (
        f'<div class="insight" style="border-left-color:{color};"><div class="i-icon">{icon}</div>'
        f'<div><div class="i-title">{title}</div><div class="i-value">{escape(str(value))}</div>'
        f'<div class="i-note">{escape(str(note))}</div></div></div>'
    )


def budget_bar(spent, budget):
    """Green when safe, orange when close, red when over budget."""
    pct = spent / budget
    colour = "#10B981" if pct < 0.75 else "#F59E0B" if pct <= 1 else "#EF4444"
    return (
        f'<div class="bar-wrap"><div class="bar-fill" '
        f'style="width:{min(pct, 1) * 100:.0f}%; background:{colour};"></div></div>'
    )


# ---------- Demo data ----------

DEMO_ITEMS = {
    "Food":      (["Lunch", "Groceries", "Coffee", "Dinner out", "Snacks", "Pizza"], 3, 25),
    "Transport": (["Bus ticket", "Taxi", "Train ticket", "Fuel"], 2, 24),
    "Study":     (["Textbook", "Online course", "Stationery", "Printing"], 4, 34),
    "Shopping":  (["T-shirt", "Headphones", "Shoes", "Gift", "Backpack"], 8, 48),
    "Fun":       (["Movie night", "Video game", "Concert ticket", "Bowling"], 5, 30),
    "Other":     (["Haircut", "Phone repair", "Donation"], 4, 24),
}
DEMO_WEIGHTS = {"Food": 40, "Transport": 18, "Study": 10, "Shopping": 12, "Fun": 14, "Other": 6}


def make_demo_data():
    """Three months of believable spending, ending today. Same every time (seed 42)."""
    rng = random.Random(42)
    today = date.today()
    first_this_month = today.replace(day=1)
    start = (first_this_month - timedelta(days=1)).replace(day=1)   # last month
    start = (start - timedelta(days=1)).replace(day=1)              # two months ago

    expenses = []

    def add(when, name, category, amount):
        expenses.append({"id": uuid.uuid4().hex[:8], "date": when.isoformat(),
                         "name": name, "category": category, "amount": round(amount, 2)})

    day = start
    while day <= today:
        if day.day == 5:
            add(day, "Internet bill", "Bills", 29.99)
        if day.day == 10:
            add(day, "Phone bill", "Bills", 15.00)
        for _ in range(rng.choices([0, 1, 2, 3], [3, 5, 3, 1])[0]):
            category = rng.choices(list(DEMO_WEIGHTS), list(DEMO_WEIGHTS.values()))[0]
            items, low, high = DEMO_ITEMS[category]
            add(day, rng.choice(items), category, rng.uniform(low, high))
        day += timedelta(days=1)

    return {"budget": 700.0, "demo": True, "expenses": expenses}


# ---------- Saving and loading ----------

def load_data():
    """Read the JSON file. The very first time, create it with demo data."""
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text())
        except json.JSONDecodeError:
            pass  # damaged file: fall back to demo data
    data = make_demo_data()
    save_data(data)
    return data


def save_data(data):
    """Write the data back to the JSON file."""
    DATA_FILE.write_text(json.dumps(data, indent=2))


# ---------- Small helpers ----------

def to_dataframe(expenses):
    """Turn the list of expenses into a table (DataFrame)."""
    columns = ["id", "date", "name", "category", "amount"]
    df = pd.DataFrame(expenses, columns=columns)
    return df.sort_values("date", ascending=False).reset_index(drop=True)


def add_expense(data, name, amount, category, when):
    data["expenses"].append(
        {
            "id": uuid.uuid4().hex[:8],
            "date": when.isoformat(),
            "name": name.strip(),
            "category": category,
            "amount": round(float(amount), 2),
        }
    )
    save_data(data)


def delete_expenses(data, ids):
    data["expenses"] = [e for e in data["expenses"] if e["id"] not in ids]
    save_data(data)


# ---------- Charts ----------

def centre_text_colour():
    """A violet that stays readable on both light and dark backgrounds."""
    return "#8B5CF6"


def donut_chart(by_category):
    colour_scale = alt.Scale(domain=NAMES, range=COLORS)
    ring = (
        alt.Chart(by_category.reset_index())
        .mark_arc(innerRadius=75, outerRadius=135, padAngle=0.03, cornerRadius=6)
        .encode(
            theta="amount:Q",
            color=alt.Color("category:N", scale=colour_scale,
                            legend=alt.Legend(title=None, orient="bottom")),
            tooltip=["category", alt.Tooltip("amount:Q", format=",.2f")],
        )
    )
    centre = (
        alt.Chart(pd.DataFrame({"t": [money(by_category.sum())]}))
        .mark_text(fontSize=22, fontWeight="bold", color=centre_text_colour())
        .encode(text="t:N")
    )
    return (ring + centre).properties(height=340)


def daily_chart(view):
    daily = view.groupby("date")["amount"].sum().reset_index()
    return (
        alt.Chart(daily)
        .mark_area(line={"color": "#EC4899", "strokeWidth": 3}, color="#C4B5FD",
                   opacity=0.55, interpolate="monotone")
        .encode(
            x=alt.X("date:T", title=None),
            y=alt.Y("amount:Q", title=None),
            tooltip=[alt.Tooltip("date:T", title="Day"), alt.Tooltip("amount:Q", format=",.2f")],
        )
        .properties(height=340)
    )


def monthly_chart(df):
    colour_scale = alt.Scale(domain=NAMES, range=COLORS)
    monthly = df.groupby(["month", "category"])["amount"].sum().reset_index()
    return (
        alt.Chart(monthly)
        .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6)
        .encode(
            x=alt.X("month:N", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("amount:Q", title=None),
            color=alt.Color("category:N", scale=colour_scale,
                            legend=alt.Legend(title=None, orient="bottom")),
            tooltip=["month", "category", alt.Tooltip("amount:Q", format=",.2f")],
        )
        .properties(height=300)
    )


def weekday_chart(view):
    totals = view.groupby("weekday")["amount"].sum().reindex(WEEKDAYS, fill_value=0).reset_index()
    best = totals.loc[totals["amount"].idxmax(), "weekday"]
    return (
        alt.Chart(totals)
        .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8)
        .encode(
            x=alt.X("weekday:N", sort=WEEKDAYS, title=None, axis=alt.Axis(labelAngle=-30)),
            y=alt.Y("amount:Q", title=None),
            color=alt.condition(alt.datum.weekday == best, alt.value("#EC4899"), alt.value("#A78BFA")),
            tooltip=["weekday", alt.Tooltip("amount:Q", format=",.2f")],
        )
        .properties(height=300)
    )


# ---------- The app ----------

def main():
    st.set_page_config(page_title="Expense Tracker", page_icon="💸", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(
        '<div class="hero"><h1>💸 Expense Tracker</h1>'
        "<p>Know where your money goes, one colourful chart at a time.</p></div>",
        unsafe_allow_html=True,
    )

    data = load_data()

    # ----- Sidebar: add expense, budget, data tools -----
    with st.sidebar:
        st.header("➕ Add an expense")
        with st.form("add_form", clear_on_submit=True):
            name = st.text_input("What did you buy?", placeholder="e.g. Lunch with friends")
            amount = st.number_input("Amount", min_value=0.0, step=1.0, format="%.2f")
            category = st.selectbox("Category", NAMES, format_func=label)
            when = st.date_input("Date", value=date.today())
            submitted = st.form_submit_button("Add expense")

        if submitted:
            if not name.strip():
                st.error("Please enter a name.")
            elif amount <= 0:
                st.error("Amount must be more than 0.")
            else:
                add_expense(data, name, amount, category, when)
                st.success(f"Added {name.strip()} 🎉")

        st.divider()
        st.header("🎯 Monthly budget")
        budget = st.number_input(
            "Budget (0 = no budget)", min_value=0.0, step=10.0,
            value=float(data.get("budget", 0.0)), format="%.2f",
        )
        if budget != data.get("budget", 0.0):
            data["budget"] = budget
            save_data(data)

        st.divider()
        with st.expander("🛠️ Data tools"):
            st.caption("Both buttons replace your current data.")
            if st.button("🎲 Load demo data"):
                save_data(make_demo_data())
                st.rerun()
            if st.button("🧹 Start fresh (clear all)"):
                save_data({"budget": 0.0, "demo": False, "expenses": []})
                st.rerun()

    if data.get("demo"):
        st.markdown(
            '<div class="demo-note">🎲 You are looking at <b>demo data</b>. Add your own expenses '
            "from the sidebar, or open <b>Data tools</b> to start fresh.</div>",
            unsafe_allow_html=True,
        )

    df = to_dataframe(data["expenses"])

    if df.empty:
        st.info("No expenses yet. Add your first one from the sidebar 👈 or load the demo data.")
        return

    # ----- Filters -----
    df["month"] = df["date"].str[:7]  # e.g. "2026-11"
    months = ["All months"] + sorted(df["month"].unique(), reverse=True)

    col1, col2 = st.columns([1, 2])
    month = col1.selectbox("📅 Month", months)
    chosen = col2.multiselect("🏷️ Categories", NAMES, default=[], format_func=label,
                              placeholder="All categories (click to pick some)")

    in_categories = df[df["category"].isin(chosen or NAMES)]
    view = in_categories if month == "All months" else in_categories[in_categories["month"] == month]
    view = view.copy()

    if view.empty:
        st.warning("No expenses match these filters.")
        return

    view["weekday"] = pd.to_datetime(view["date"]).dt.day_name()
    total = view["amount"].sum()
    by_category = view.groupby("category")["amount"].sum()
    top = by_category.idxmax()

    # ----- Summary cards (with change vs last month) -----
    change = ""
    if month != "All months":
        last_month = str(pd.Period(month) - 1)
        last_total = in_categories[in_categories["month"] == last_month]["amount"].sum()
        if last_total > 0:
            pct = (total - last_total) / last_total * 100
            change = f"{'▲' if pct > 0 else '▼'} {abs(pct):.0f}% vs last month"

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(card("💰", "Total spent", money(total), "#7C3AED", "#A78BFA", change), unsafe_allow_html=True)
    c2.markdown(card("🧾", "Expenses", len(view), "#EC4899", "#F472B6", "transactions"), unsafe_allow_html=True)
    c3.markdown(card("📊", "Average", money(view["amount"].mean()), "#06B6D4", "#67E8F9", "per expense"), unsafe_allow_html=True)
    c4.markdown(card(CATEGORIES[top]["emoji"], "Top category", top, "#F97316", "#FBBF24",
                     f"{by_category[top] / total:.0%} of spending"), unsafe_allow_html=True)
    st.write("")

    # ----- Tabs -----
    tab_dash, tab_table, tab_insights = st.tabs(["📊 Dashboard", "🧾 Transactions", "💡 Insights"])

    # --- Dashboard ---
    with tab_dash:
        if budget > 0 and month != "All months":
            month_total = in_categories[in_categories["month"] == month]["amount"].sum()
            st.markdown(f"**🎯 Budget for {month}**: {money(month_total)} of {money(budget)}")
            st.markdown(budget_bar(month_total, budget), unsafe_allow_html=True)
            if month_total > budget:
                st.error(f"🚨 Over budget by {money(month_total - budget)}")
            else:
                st.caption(f"✅ {money(budget - month_total)} left this month")
            st.write("")

        left, right = st.columns(2)
        with left:
            st.subheader("🍩 Where it goes")
            st.altair_chart(donut_chart(by_category), width="stretch")
        with right:
            st.subheader("📈 Day by day")
            st.altair_chart(daily_chart(view), width="stretch")

        if month == "All months" and in_categories["month"].nunique() > 1:
            st.subheader("🗓️ Month by month")
            st.altair_chart(monthly_chart(in_categories), width="stretch")

    # --- Transactions ---
    with tab_table:
        search = st.text_input("🔎 Search by name", placeholder="e.g. lunch")
        shown = view[view["name"].str.contains(search, case=False, na=False)] if search else view

        table = shown[["id", "date", "name", "category", "amount"]].set_index("id")
        table["category"] = table["category"].map(label)
        table.insert(0, "Delete", False)

        edited = st.data_editor(
            table,
            hide_index=True,
            disabled=["date", "name", "category", "amount"],
            column_config={"amount": st.column_config.NumberColumn(format=f"{CURRENCY}%.2f")},
            height=420,
            key="table",
        )

        to_delete = list(edited[edited["Delete"]].index)
        b1, b2, _ = st.columns([1, 1, 3])
        if b1.button(f"🗑️ Delete selected ({len(to_delete)})", disabled=not to_delete):
            delete_expenses(data, set(to_delete))
            st.rerun()
        b2.download_button(
            "⬇️ Download CSV",
            df.drop(columns=["id", "month"]).to_csv(index=False),
            file_name="expenses.csv",
            mime="text/csv",
        )

    # --- Insights ---
    with tab_insights:
        biggest = view.loc[view["amount"].idxmax()]
        by_weekday = view.groupby("weekday")["amount"].sum()
        days_covered = (pd.to_datetime(view["date"]).max() - pd.to_datetime(view["date"]).min()).days + 1

        boxes = [
            insight("🏆", "Biggest expense", biggest["name"],
                    f"{money(biggest['amount'])} on {biggest['date']}", "#EC4899"),
            insight("📅", "Busiest weekday", by_weekday.idxmax(),
                    f"{money(by_weekday.max())} spent in total", "#7C3AED"),
            insight("☀️", "Daily average", money(total / days_covered),
                    f"over {days_covered} days", "#06B6D4"),
        ]
        if month == date.today().strftime("%Y-%m"):
            days_in_month = calendar.monthrange(date.today().year, date.today().month)[1]
            forecast = total / date.today().day * days_in_month
            boxes.append(insight("🔮", "Month-end forecast", money(forecast),
                                 "if you keep spending like this", "#F59E0B"))
        else:
            boxes.append(insight("🥇", "Top category", top,
                                 f"{by_category[top] / total:.0%} of spending", "#F97316"))

        for column, box in zip(st.columns(4), boxes):
            column.markdown(box, unsafe_allow_html=True)

        st.write("")
        st.subheader("📆 Which days cost the most?")
        st.altair_chart(weekday_chart(view), width="stretch")


main()
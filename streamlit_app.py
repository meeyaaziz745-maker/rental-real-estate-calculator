"""MAXD 5213 lab — Rental Real Estate Calculator.

Run locally with conda env create -f environment.yml, then
conda activate rental-calculator and streamlit run streamlit_app.py.
Streamlit reruns this script whenever one of the six sidebar sliders changes.
"""
from base64 import b64encode
from pathlib import Path

import streamlit as st

from calculator import calculate

st.set_page_config(page_title="Rental Real Estate Calculator", page_icon="🏠",
                   layout="wide", initial_sidebar_state="expanded")
ROOT = Path(__file__).parent
st.html(ROOT / "style.css")

# Figure 1 defaults and slider limits. Keep the six values in session state
# so Reset restores the entire example with one click.
DEFAULTS = dict(price=500000, rent=3000, down=100000, years=30, interest=5.0, taxes=250)


def reset():
    st.session_state.update(DEFAULTS)
    st.session_state.pop("adjusted", None)


def limit_down_payment():
    """Preserve the chosen payment as price moves, capping it for cash buyers."""
    state = st.session_state
    if state.down > state.price:
        state.down = state.price
        state.adjusted = True


for key, initial in DEFAULTS.items():
    st.session_state.setdefault(key, initial)

with st.sidebar:
    st.html('<h2 class="inputTitle">Property inputs</h2><div class="sideNote">Dollar amounts in USD</div>')
    price = st.slider("House Price", 200000, 2000000, step=1000, format="localized", key="price", on_change=limit_down_payment)
    rent = st.slider("Monthly Rent", 1000, 10000, step=25, format="localized", key="rent")
    # A cash purchase is allowed, but a negative loan is not.
    down = st.slider("Down Payment", 40000, 400000, step=1000, format="localized", key="down", on_change=limit_down_payment)
    if st.session_state.pop("adjusted", False):
        st.caption("Down payment adjusted to match the house price.")
    years = st.slider("Loan Term in Years", 1, 30, key="years")
    interest = st.slider("Annual Interest (%)", 0.0, 10.0, step=0.01, format="%.2f", key="interest")
    taxes = st.slider("Monthly Taxes", 0, 1000, step=5, format="localized", key="taxes")
    st.button("Reset to example", icon=":material/restart_alt:", on_click=reset, width="stretch")

result = calculate(price, rent, down, years, interest, taxes)
monthly = result.annual_profit / 12


def dollars(amount, cents=False):
    """Use a leading minus sign for losses and retain cents for loan figures."""
    return ("−" if amount < 0 else "") + f"${abs(amount):,.{2 if cents else 0}f}"


def row(label, value, extra=""):
    suffix = f'<small>{extra}</small>' if extra else ""
    return f'<div class="detail"><span>{label}</span><strong>{value}{suffix}</strong></div>'


# Use the larger of receipts and costs as the scale. A shortfall is shown
# separately, so losses never generate negative bar widths.
cost = result.mortgage + taxes
scale = max(rent, cost)
parts = [(result.mortgage, "Mortgage", "blue"), (taxes, "Taxes", "sand"),
         (max(0, monthly), "Profit", "mint")]
segments = "".join(f'<i class="{color}" style="width:{100*v/scale:.8f}%"></i>'
                   for v, _, color in parts if v > 0)
legend = "".join(f'<span><i class="{color}"></i>{name} <b>{dollars(v, True)}</b></span>'
                 for v, name, color in parts if v or name != "Profit")
if monthly < 0:
    note = f'Costs exceed rent by <b>{dollars(-monthly, True)}</b> per month.'
    status = "Shortfall"
elif monthly == 0:
    note = "The rent covers the mortgage and taxes exactly."
    status = "Break-even"
else:
    note = f'You keep <b>{monthly / rent:.1%}</b> of the monthly rent after mortgage and taxes.'
    status = "Surplus"

# All interpolated values below come from numeric sliders or local assets.
house = b64encode((ROOT / "house.svg").read_bytes()).decode("ascii")
st.html(f"""
<div class="dashboard">
  <h1>Rental Real Estate Calculator</h1>
  <div class="subtitle">Adjust the sliders to see how rent, financing and taxes affect your profit.</div>
  <section class="hero">
    <div class="heroText">
      <div class="kicker">Annual Profit</div>
      <div class="total">{dollars(result.annual_profit, True)}</div>
      <div class="monthly"><span class="badge {'loss' if monthly < 0 else ''}">{status}</span>
      {dollars(monthly, True)} per month</div>
    </div>
    <img class="house" alt="" src="data:image/svg+xml;base64,{house}">
  </section>
  <div class="grid">
    <section class="panel">
      <h2>Property &amp; loan</h2>
      {row("House Price", dollars(price))}
      {row("Down Payment", dollars(down), f"{result.down_percent:.2f}%")}
      {row("Loan Principal", dollars(result.principal))}
      {row("Monthly Mortgage", dollars(result.mortgage, True))}
    </section>
    <section class="panel">
      <h2>Rental income</h2>
      {row("Monthly Rent", dollars(rent))}
      {row("Monthly Taxes", dollars(taxes))}
      {row("Monthly Rent-to-Value", f"{result.rent_to_value:.2f}%")}
      {row("Annual Gross Rental", dollars(result.annual_rent))}
    </section>
  </div>
  <section class="panel flow">
    <h2>Monthly breakdown</h2>
    <div class="bar" aria-hidden="true">{segments}</div>
    <div class="legend">{legend}</div>
    <div class="note">{note}</div>
  </section>
</div>
""")

with st.expander("How the calculations work"):
    st.write("The mortgage uses a fixed interest rate over the full loan term. "
             "The annual profit calculation assumes twelve months of rent and deducts only mortgage payments and taxes.")
    st.markdown(f"""
- **Down payment percentage** = down payment ÷ house price × 100 = **{result.down_percent:.2f}%**
- **Loan principal** = house price − down payment = **{result.principal:,.2f} USD**
- **Monthly rent-to-value** = monthly rent ÷ house price × 100 = **{result.rent_to_value:.2f}%**
- **Annual gross rental** = monthly rent × 12 = **{result.annual_rent:,.2f} USD**
- **Annual profit** = annual gross rental − 12 × (monthly mortgage + monthly taxes) = **{result.annual_profit:,.2f} USD**
""")
    st.write(f"The principal P is {result.principal:,.2f} USD. The monthly rate r is "
             f"{interest:.2f}% ÷ 12, and the loan has {years * 12} monthly payments (n).")
    if interest:
        st.latex(r"M = \frac{P r}{1-(1+r)^{-n}}")
    else:
        st.latex(r"M = P / n")
    st.write(f"Monthly mortgage M = {result.mortgage:,.2f} USD. "
             "Annual totals use the unrounded mortgage payment.")

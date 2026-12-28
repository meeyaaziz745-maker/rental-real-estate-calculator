"""Rental property cash flow, following Tables 1 and 2 of MAXD 5213.

All amounts are in dollars. Keep full precision until display, including when
annualising the loan payment. No costs beyond mortgage and taxes are assumed.
"""
from dataclasses import dataclass
from math import expm1, log1p


@dataclass(frozen=True)
class Results:
    principal: int
    down_percent: float
    mortgage: float
    rent_to_value: float
    annual_rent: int
    annual_profit: float


def calculate(price, rent, down, years, interest, taxes):
    """Return the lab outputs for a fully amortising, fixed-rate loan.

    Interest is entered as an annual percentage, e.g. 5.00 for 5%.
    Payments are made monthly at the end of each period.
    """
    if price <= 0 or not 0 <= down <= price or years <= 0:
        raise ValueError("Check the house price, down payment and loan term.")
    if min(rent, interest, taxes) < 0:
        raise ValueError("Rent, interest and taxes must be nonnegative.")

    principal = price - down
    rate = interest / 1200
    months = years * 12
    if rate == 0:
        mortgage = principal / months
    else:
        # Stable evaluation of P*r / (1 - (1+r)**(-n)) for small rates.
        mortgage = principal * rate / -expm1(-months * log1p(rate))
    annual_rent = rent * 12
    annual_profit = annual_rent - 12 * (mortgage + taxes)
    return Results(principal, 100 * down / price, mortgage,
                   100 * rent / price, annual_rent, annual_profit)

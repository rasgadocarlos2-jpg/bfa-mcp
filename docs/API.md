# API Reference — bfa-mcp tools

All tools return a human-readable string (MCP convention). All write operations are **simulation-only**.

## Accounts (3)

### `bfa_list_accounts(scope="particulares")`
Lists accounts under the given scope. `scope` in `{"particulares", "empresas"}`.

### `bfa_account_balance(iban)`
Balance + available on one account by IBAN.

### `bfa_account_statement(iban, days=30, limit=20)`
Recent transactions on one account.

## Transfers (5) — simulation only

### `bfa_transfer_internal(from_iban, to_iban, amount, description="")`
BFA-to-BFA transfer. Free.

### `bfa_transfer_external(from_iban, to_iban, amount, description="")`
Transfer to another bank in Kz. Fee: 1,500 Kz.

### `bfa_transfer_kwik(from_iban, to_phone_or_iban, amount)`
Instant KWiK transfer. Fee: 500 Kz.

### `bfa_transfer_international(from_iban, to_swift, to_iban_or_account, amount_usd, beneficiary)`
SWIFT USD transfer. Fee: 15,000 Kz. Note about BFA–Citibank correspondence.

### `bfa_list_simulated_transfers(limit=10)`
Recent simulations in this session.

## Cards (2)

### `bfa_list_cards()`
Cards with limits, state, expiry.

### `bfa_card_details(card_id)`
One card's details.

## Multicaixa / Payments (4) — simulation only

### `bfa_cardless_withdrawal(amount_kz, from_iban)`
Generates a Multicaixa cardless withdrawal code (CSPRNG-based). Max 300,000 Kz per rule.

### `bfa_pay_service(service_code, reference, amount_kz, from_iban)`
Pay utility/tax bill by Multicaixa reference.

### `bfa_list_payment_services()`
Available service codes (EDEL, ENDE, Unitel, AGT, INSS, TV Cabo).

### `bfa_mobile_recharge(phone_number, operator, amount_kz)`
Top up Unitel / Africell / Movicel.

## FX (2)

### `bfa_fx_rates(pair=None)`
BFA indicative rates for USD/EUR/ZAR/GBP vs AOA.

### `bfa_fx_simulate(from_currency, to_currency, amount)`
Simulate currency conversion.

## Fees (1)

### `bfa_list_fees(category=None)`
BFA preçário v71 (2026-05-29) fees. Filter by keyword: `transfer`, `card`, `withdraw`, `account`, `statement`.

## Branches (1)

### `bfa_list_branches(latitude, longitude, region=None, has_private_banking=False, limit=10)`
Nearest branches. Sample of 9 from 194 national branches.

## Business (2) — simulation only

### `bfa_prepare_salary_batch(from_iban, employees_json)`
Prepare a bulk salary batch. `employees_json`: `[{"name":"...", "iban":"...", "amount": N}]`.

### `bfa_list_salary_batches(limit=10)`
Recent batches.

## Savings (2)

### `bfa_list_savings_products()`
Catalog: Classic, Children's, USD.

### `bfa_simulate_savings_growth(initial_amount, monthly_contribution, months, product_code="POUP_AOA_CLASSICA")`
Compound-interest projection with monthly contributions. Months in [1, 600].

## Term Deposits (2)

### `bfa_list_term_deposits()`
Catalog: 90, 180, 365 days in Kz and USD.

### `bfa_simulate_term_deposit(amount, product_code, early_withdraw_days=None)`
Interest at maturity + IAC tax + optional early-withdrawal penalty.

## Credit (4)

### `bfa_list_credit_products()`
Catalog: Personal, Auto, Housing, Consumer POS, Business Treasury.

### `bfa_simulate_loan(amount, months, product_code)`
Monthly payment (French system), total interest, TAEG, opening fee.

### `bfa_amortization_schedule(amount, months, product_code, show_months=12)`
Principal / interest breakdown per month.

### `bfa_credit_eligibility(monthly_income_kz, existing_monthly_debts_kz, requested_amount_kz, product_code)`
Indicative 35% effort-rate check.

## Securities / Investment (2)

### `bfa_list_securities()`
Catalog: BT, OT (Kz and USD), UP BFA funds.

### `bfa_simulate_bond_investment(amount, product_code)`
Projected yield at maturity. BT: zero-coupon linear. OT: semestral coupons.

## Explainer / Advisor (4)

### `bfa_explain_product(product_code)`
Plain-language explanation + when to use + alternatives.

### `bfa_recommend_product(goal, amount_kz, horizon_months, risk_tolerance="medio")`
Recommends products by `goal` (`"poupar"`, `"investir"`, `"financiar"`) + risk tolerance. Filters out products incompatible with horizon.

### `bfa_compare_products(product_code_a, product_code_b)`
Side-by-side quick comparison.

### `bfa_macro_context()`
Current Taxa BNA + inflation (indicative) to contextualize decisions.

## Product codes

### Savings
`POUP_AOA_CLASSICA`, `POUP_AOA_CRIANCA`, `POUP_USD`

### Term Deposits
`DP_AOA_90`, `DP_AOA_180`, `DP_AOA_365`, `DP_USD_180`, `DP_USD_365`

### Credit
`CRED_PESSOAL`, `CRED_AUTO`, `CRED_HABITACAO`, `CRED_CONSUMO`, `CRED_EMPRESAS_TESOURARIA`

### Securities
`BT_91`, `BT_182`, `OT_AOA_2Y`, `OT_USD_3Y`, `UP_BFA_FUNDOS`

## Error contract

All tools raise `ValidationError` (Pydantic) or `ValueError` on invalid inputs. MCP will surface this as an error message to the AI client, which can then ask the user for corrected input.

## Simulation disclaimer

Every tool that writes state returns a response containing `[SIMULAÇÃO]` or `SIMULATED_ONLY` and a note stating no real operation was executed. This is enforced in `storage.py`.

# Data sources

Every data point in `bfa-mcp` falls into one of three categories, documented here for transparency.

## 1. Public BFA information

Pulled from BFA's own official documents. Not fabricated.

| Fact | Source | Date |
|---|---|---|
| 194 branches, 119 in Luanda | [Apresentação Institucional BFA](https://bfa.ao/media/7682/apresentacao-bfa.pdf) | 2024 (end of year) |
| ~3M clients | BFA institutional presentation | 2024 |
| #2 in profits (230.6B Kz) in 2024 | [Ver Angola — lucros BFA 2024](https://www.verangola.net/va/pt/052025/BancaSeguros/44315/) | 2025-05 |
| BFA App 2.0 features | [Apple App Store listing](https://apps.apple.com/us/app/id1590186393) | Verified 2026-11 |
| BFA Net functionality | [bfanet.ao public docs](https://www.bfanet.ao) | Verified 2026-11 |
| Preçário v71 fees | [Preçário Particulares PDF](https://www.bfa.ao/media/8543/) | 2026-05-29 |
| Citibank correspondence partnership | [BFA official press release](https://www.bfa.ao/media/8919/) | 2026 |
| Payment services (EDEL, ENDE, Unitel, AGT, INSS, TV Cabo) | BFA preçário + BNA docs | 2026 |
| Mobile operators (Unitel, Africell, Movicel) | Public knowledge, operator sites | 2026 |

## 2. Indicative / market data

Based on public financial information but **not official BFA quotes**. Values will drift from reality. Clearly labeled as "indicative" in responses.

| Fact | Source | How indicative |
|---|---|---|
| Taxa BNA 19.5% | [BNA website](https://www.bna.ao) | Representative 2026 range; actual rate updates every BNA meeting |
| Inflation 22% | INE Angola CPI publications | Representative 2026 range |
| FX rates USD/EUR/ZAR/GBP vs AOA | Illustrative, near BFA public rates | Not live; placeholder |
| DP rates (13%, 15.5%, 17.5%) | Angolan market averages 2025-2026 | Not BFA's exact promotional rates |
| Credit rates (22-32%) | Angolan banking sector averages | Not BFA's exact offer |
| OT / BT yields (16-19.5%) | Tesouro de Angola historical ranges | Not live auction values |
| UP fund yield 14% | Illustrative | Placeholder for BFA Gestão de Activos funds |

**Why not live data?** Live feeds require either BFA authorization (preferred, M4) or scraping (fragile). Both are out of scope for the current scaffold. Users are told clearly the rates are indicative.

## 3. Mock / demo data (unambiguously fake)

Generated for scaffold demonstrations. Never confused with real data.

### IBANs
- All start with `AO06.9999.` — bank code `9999` does not exist in Angola. No real system will accept these.
- All labelled `[DEMO]` in the response `type` field.

### Cards
- All end in `0000`, `0001`, `0002` — card numbers used in no real system.
- Expiry dates `12/2099`.
- Labelled `[DEMO]` in `type` field.

### Transactions
- All descriptions prefixed `[DEMO]`.
- Counterparties named `FUNC_DEMO_A`, `FUNC_DEMO_B`, `Loja Fictícia`.

### Phone numbers
- Use ranges obviously fake (e.g., `923 000 000`).

### Branches
- 9 branches sampled from BFA's 194 real network. Addresses are approximate, coordinates are public landmarks.

## Updating the data

When BFA publishes a new preçário:
1. Download the new PDF to `docs/sources/`
2. Update `_MOCK_FEES` in `bfa_client.py`
3. Update `DATA_SOURCES.md` with the new date
4. Update `CHANGELOG.md`
5. Commit

When Taxa BNA changes materially:
1. Update `TAXA_BNA_PCT` in `products.py`
2. Update `CHANGELOG.md`

When product catalogue changes (rare):
1. Update the relevant list in `products.py`
2. Add a test case for the new product
3. Update `CHANGELOG.md`

## Honesty contract

If a user asks "is this the real BFA rate?", the tool should respond with:
- The source cited above
- The date of that source
- A note that live rates may differ and to confirm with BFA's official channels

This is enforced in the `bfa_macro_context` tool and in every simulator's `note` field.

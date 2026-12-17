# Flexible Income & Expense Template Parser

## Presentation & Demo Video
- **Presentation Slides:** https://docs.google.com/presentation/d/123JHQREB7UB89Yl1TfAWKwkxw_eXjQtb/edit?usp=sharing&ouid=117681976793205243152&rtpof=true&sd=true
- **Video Walkthrough:** https://drive.google.com/file/d/1u5ABxkbNjHzImyApLGSZ8JEuFX6ElVdx/view?usp=sharing

## Overview
- **Design:** A modular CLI parser built in Python 3 using only standard libraries (`re`, `os`). The architecture follows the single-responsibility principle, separating file I/O, regular expression extraction, currency normalization, transaction classification, custom template parsing, and report formatting into 13 independent functions.
- **Challenges Solved:**
  - Extracting numbers and currencies attached directly to each other (`-4.50$`, `8500с.`, `2500 som`) regardless of word order.
  - Handling thousand separators (`1,500` and `1 500`) without confusing them with decimal points or dates (`On 12.05 paid 300 KGS`).
  - Preserving meaningful nouns (`salary`, `bonus`, `bill`) inside transaction notes while stripping directional verbs (`Paid`, `spent`, `Received`).
  - Gracefully flagging incomplete or corrupted records (`[UNKNOWN]`, `Uncategorized`, `[Warning: ...]`) instead of crashing.
- **Future Improvements:**
  - Real-time exchange rate updates via external banking APIs.
  - Exporting financial summaries to `.csv`, `.xlsx`, and `.json` formats.
  - Interactive command-line arguments (`argparse`) for custom input/output file paths.

## Algorithms & Data Structures
- **Hash Maps (`dict`) — $O(1)$ Lookup:** Used in `EXCHANGE_RATES` and `CURRENCY_ALIASES` to normalize currency symbols/codes (`$ -> USD`, `с. -> KGS`, `som -> KGS`) and retrieve conversion multipliers in constant time.
- **Hash Sets (`set`) — $O(1)$ Membership:** Used in `INCOME_KEYWORDS`, `EXPENSE_KEYWORDS`, and `CONNECTOR_WORDS` to classify transaction direction and strip stop-words without linear list scans.
- **Subtraction-Based Regex Pipeline — $O(N)$ per line:** `AMOUNT_RE` locates signed numbers and currency tokens, prioritizing numbers paired with a currency over standalone dates. Matched tokens are sliced out of the string so the remaining words form a clean note.

## Test Cases (`tests/`)
- **`tests/input_1.txt` & `tests/output_1.txt` (12 cases):** Covers standard multi-currency transactions, attached symbols, thousand separators, dates before amounts, missing notes (`Uncategorized`), and malformed rows (`[UNKNOWN]`).
- **`tests/input_2_custom_template.txt` & `tests/output_2_custom_template.txt` (3 cases):** Verifies custom pattern parsing defined via the `TEMPLATE: [TYPE] [AMOUNT] [CURRENCY] - [NOTE]` header.

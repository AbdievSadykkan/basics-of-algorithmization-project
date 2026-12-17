import os
import re

EXCHANGE_RATES = {
    "KGS": 1.0,
    "USD": 87.0,
    "EUR": 95.0,
    "RUB": 1.05,
}

CURRENCY_ALIASES = {
    "$": "USD",
    "usd": "USD",
    "€": "EUR",
    "eur": "EUR",
    "₽": "RUB",
    "rub": "RUB",
    "с.": "KGS",
    "с": "KGS",
    "сом": "KGS",
    "сома": "KGS",
    "сомов": "KGS",
    "som": "KGS",
    "kgs": "KGS",
}

INCOME_KEYWORDS = {"received", "salary", "bonus", "income", "earned", "refund", "deposit", "freelance"}
EXPENSE_KEYWORDS = {"paid", "spent", "bought", "expense", "purchase", "bill", "fee"}
CONNECTOR_WORDS = {"for", "from", "to", "on", "at", "in", "a", "an", "the"}
KEEP_IN_NOTE_KEYWORDS = {"salary", "bonus", "freelance", "bill", "fee"}

CUR_PATTERN = r"[$€₽]|USD|EUR|RUB|KGS|(?:сомов|сома|сом|som|с\.|с)(?!\w)"
NUM_PATTERN = r"\d{1,3}(?:[ ,]\d{3})+(?!\d)(?:\.\d+)?|\d+(?:[.,]\d+)?"
AMOUNT_RE = re.compile(
    rf"(?P<sign1>[+-])?\s*(?P<curr1>{CUR_PATTERN})?\s*(?P<sign2>[+-])?"
    rf"(?P<num>{NUM_PATTERN})\s*(?P<curr2>{CUR_PATTERN})?(?!\w|[.,]\d)",
    re.IGNORECASE,
)


def to_float(num: str) -> float:
    """Преобразует строку с числом (включая разделители тысяч) во float."""
    if re.fullmatch(r"\d{1,3}(?:[ ,]\d{3})+(?:\.\d+)?", num):
        return float(re.sub(r"[ ,]", "", num))
    return float(num.replace(",", "."))


def get_exchange_rates() -> dict:
    """Возвращает словарь курсов валют к базовой валюте (KGS)."""
    return EXCHANGE_RATES.copy()


def read_input_lines(filepath: str) -> list:
    """Читает непустые строки из входного файла."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Файл не найден: {filepath}")
    with open(filepath, "r", encoding="utf-8") as file:
        return [line.strip() for line in file if line.strip()]


def parse_custom_template_header(line: str) -> list | None:
    """Проверяет строку шаблона вида TEMPLATE: [TYPE] [AMOUNT] [CURRENCY] - [NOTE]."""
    if not line.upper().startswith("TEMPLATE:"):
        return None
    pattern_part = line.split(":", 1)[1].strip()
    tokens = re.findall(r"\[([A-Z]+)\]", pattern_part.upper())
    return tokens if tokens else None


def normalize_currency_token(token: str) -> str | None:
    """Приводит символ или код валюты к стандартному 3-буквенному коду."""
    cleaned = token.strip().lower()
    if cleaned != "с." and cleaned.endswith("."):
        cleaned = cleaned[:-1]
    return CURRENCY_ALIASES.get(cleaned)


def extract_amount_and_currency(text: str) -> tuple:
    """Извлекает знак (+/-), числовое значение и валюту с приоритетом чисел с валютой."""
    sign = None
    amount = None
    currency = None

    cleaned_text = text
    matches = list(AMOUNT_RE.finditer(text))
    match = next(
        (m for m in matches if m["curr1"] or m["curr2"]),
        matches[0] if matches else None,
    )

    if match:
        raw_sign = match.group("sign1") or match.group("sign2")
        if raw_sign:
            sign = raw_sign
        amount = to_float(match.group("num"))
        raw_curr = match.group("curr1") or match.group("curr2")
        if raw_curr:
            currency = normalize_currency_token(raw_curr)
        cleaned_text = text[:match.start()] + " " + text[match.end():]

    if currency is None:
        words = cleaned_text.split()
        remaining_words = []
        for word in words:
            stripped = word.strip(",;:()")
            norm = normalize_currency_token(stripped)
            if norm and currency is None:
                currency = norm
            else:
                remaining_words.append(word)
        cleaned_text = " ".join(remaining_words)

    return sign, amount, currency, cleaned_text.strip()
def classify_transaction_type(text: str, explicit_sign: str | None) -> tuple:
    """Определяет тип операции (INCOME, EXPENSE, UNKNOWN) и возвращает очищенный текст."""
    detected_type = None
    if explicit_sign == "+":
        detected_type = "INCOME"
    elif explicit_sign == "-":
        detected_type = "EXPENSE"

    words = text.split()
    filtered_words = []

    for word in words:
        clean_word = re.sub(r"[^\wа-яА-ЯёЁ]", "", word).lower()
        if clean_word in INCOME_KEYWORDS:
            if detected_type is None:
                detected_type = "INCOME"
            if clean_word in KEEP_IN_NOTE_KEYWORDS:
                filtered_words.append(word)
        elif clean_word in EXPENSE_KEYWORDS:
            if detected_type is None:
                detected_type = "EXPENSE"
            if clean_word in KEEP_IN_NOTE_KEYWORDS:
                filtered_words.append(word)
        else:
            filtered_words.append(word)

    return detected_type or "UNKNOWN", " ".join(filtered_words).strip()


def extract_clean_note(remaining_text: str) -> str:
    """Очищает оставшийся текст от лишних предлогов и знаков; ставит Uncategorized, если пусто."""
    words = remaining_text.split()
    while words and words[0].lower().strip(".,:-") in CONNECTOR_WORDS:
        words.pop(0)
    while words and words[-1].lower().strip(".,:-") in CONNECTOR_WORDS:
        words.pop()

    note = " ".join(words).strip(" -.,:")
    return note if note else "Uncategorized"


def convert_to_base_currency(amount: float | None, currency: str | None, rates: dict) -> float | None:
    """Конвертирует сумму в базовую валюту (KGS)."""
    if amount is None or currency is None or currency not in rates:
        return None
    return round(amount * rates[currency], 2)


def build_warnings(amount: float | None, currency: str | None, tx_type: str) -> list:
    """Формирует список предупреждений при отсутствии обязательных полей."""
    issues = []
    if amount is None:
        issues.append("amount")
    if currency is None:
        issues.append("currency")
    if tx_type == "UNKNOWN":
        issues.append("type")
    return issues


def parse_by_custom_template(line: str, template_fields: list, rates: dict) -> dict:
    """Парсит строку строго по заданному пользовательскому шаблону."""
    line = re.sub(rf"(\d)({CUR_PATTERN})", r"\1 \2", line, flags=re.I)
    line = re.sub(rf"({CUR_PATTERN})(\d)", r"\1 \2", line, flags=re.I)

    parts = [p.strip() for p in re.split(r"\s+-\s+|\s+", line)]
    raw_type, amount, currency, note = "UNKNOWN", None, None, "Uncategorized"

    for idx, field in enumerate(template_fields):
        if idx >= len(parts):
            break
        val = parts[idx]
        if field == "TYPE":
            upper_val = val.upper()
            if upper_val in {"INCOME", "+"} or val.lower() in INCOME_KEYWORDS:
                raw_type = "INCOME"
            elif upper_val in {"EXPENSE", "-"} or val.lower() in EXPENSE_KEYWORDS:
                raw_type = "EXPENSE"
        elif field == "AMOUNT":
            num_match = re.search(NUM_PATTERN, val)
            if num_match:
                amount = to_float(num_match.group())
        elif field == "CURRENCY":
            currency = normalize_currency_token(val)
        elif field == "NOTE":
            note = " ".join(parts[idx:]).strip() or "Uncategorized"
            break

    base_amount = convert_to_base_currency(amount, currency, rates)
    warnings = build_warnings(amount, currency, raw_type)
    return {
        "type": raw_type,
        "amount": amount,
        "currency": currency,
        "base_amount": base_amount,
        "note": note,
        "warnings": warnings,
        "is_valid": len(warnings) == 0,
    }


def parse_transaction_line(line: str, rates: dict, custom_template: list | None = None) -> dict:
    """Главная функция разбора одной транзакции (через шаблон или свободным поиском)."""
    if custom_template:
        return parse_by_custom_template(line, custom_template, rates)

    sign, amount, currency, text_no_num = extract_amount_and_currency(line)
    tx_type, text_for_note = classify_transaction_type(text_no_num, sign)
    note = extract_clean_note(text_for_note)
    base_amount = convert_to_base_currency(amount, currency, rates)
    warnings = build_warnings(amount, currency, tx_type)

    return {
        "type": tx_type,
        "amount": amount,
        "currency": currency,
        "base_amount": base_amount,
        "note": note,
        "warnings": warnings,
        "is_valid": len(warnings) == 0,
    }


def format_transaction_row(index: int, tx: dict, base_currency: str = "KGS") -> str:
    """Форматирует одну строку транзакции для выходного отчёта."""
    type_tag = f"[{tx['type']}]".ljust(9)
    amt_str = f"{tx['amount']:7.2f}" if tx["amount"] is not None else "    N/A"
    curr_str = tx["currency"] if tx["currency"] else "???"

    if tx["is_valid"] and tx["base_amount"] is not None:
        base_str = f"{tx['base_amount']:10,.2f} {base_currency}"
    else:
        base_str = "    INVALID   "

    warning_suffix = ""
    if tx["warnings"]:
        warning_suffix = f" [Warning: Missing {' & '.join(tx['warnings'])}]"

    return f"{index}. {type_tag} | Amount: {amt_str} {curr_str} ({base_str}) | Note: {tx['note']}{warning_suffix}"


def generate_report_and_save(input_path: str, output_path: str, base_currency: str = "KGS") -> None:
    """Обрабатывает входной файл, считает итоги и записывает отчёт в выходной файл."""
    rates = get_exchange_rates()
    lines = read_input_lines(input_path)

    custom_template = None
    start_idx = 0
    if lines:
        parsed_header = parse_custom_template_header(lines[0])
        if parsed_header:
            custom_template = parsed_header
            start_idx = 1

    total_income = 0.0
    total_outcome = 0.0
    skipped_count = 0
    output_lines = ["=== PARSED TRANSACTIONS ==="]

    for idx, line in enumerate(lines[start_idx:], start=1):
        tx = parse_transaction_line(line, rates, custom_template)
        output_lines.append(format_transaction_row(idx, tx, base_currency))

        if tx["is_valid"] and tx["base_amount"] is not None:
            if tx["type"] == "INCOME":
                total_income += tx["base_amount"]
            elif tx["type"] == "EXPENSE":
                total_outcome += tx["base_amount"]
        else:
            skipped_count += 1

    net_balance = total_income - total_outcome
    net_sign = "+" if net_balance >= 0 else "-"

    output_lines.extend([
        "",
        f"=== FINANCIAL SUMMARY (Base: {base_currency}) ===",
        f"Total Income:   {total_income:10,.2f} {base_currency}",
        f"Total Outcome:  {total_outcome:10,.2f} {base_currency}",
        f"Net Balance:   {net_sign}{abs(net_balance):10,.2f} {base_currency}",
        f"Skipped/Flagged Entries: {skipped_count}",
    ])

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as out_file:
        out_file.write("\n".join(output_lines) + "\n")


if __name__ == "__main__":
    generate_report_and_save("tests/input_1.txt", "tests/output_1.txt")
    generate_report_and_save("tests/input_2_custom_template.txt", "tests/output_2_custom_template.txt")
    print("Отчёты успешно сгенерированы.")


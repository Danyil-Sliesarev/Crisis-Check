
import re
import unicodedata

from datetime import datetime

from .storage import Storage


STOP_WORDS = {
    "a", "aj", "v", "vo", "na", "do",
    "sa", "je", "su", "o", "pre",
    "ulica", "ulice", "ulici", "ulicu",
    "the", "and", "in", "of", "to"
}


def normalize_text(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def tokens(text: str) -> set[str]:
    words = re.findall(r"\w+", normalize_text(text))

    result = set()

    for word in words:
        if len(word) >= 3 and word not in STOP_WORDS:
            result.add(word)

    return result


def match_alert(message: str, alerts: list[dict]) -> tuple[dict | None, float]:
    message_words = tokens(message)

    if not message_words:
        return None, 0.0

    total_words = len(message_words)
    best_alert = None
    best_score = 0.0

    for alert in alerts:
        title_words = tokens(alert["title"])
        description_words = tokens(alert["description"])

        title_matches = len(message_words & title_words)
        description_matches = len(
            message_words & description_words
        )


        title_score = title_matches / total_words
        description_score = description_matches / total_words

        score = title_score * 0.75 + description_score * 0.25

        if score > best_score:
            best_score = score
            best_alert = dict(alert)

    if best_score >= 0.4:
        return best_alert, best_score

    return None, best_score


def check_message(
    storage: Storage, message: str, *, catalog: list[dict], user_id: int | None = None
) -> tuple[dict | None, float]:
    message = message.strip()

    if not message:
        raise ValueError("Zadajte text správy.")

    if len(message) > 2000:
        raise ValueError(
            "Správa môže mať najviac 2000 znakov."
        )

    matched_alert, score = match_alert(message, catalog)

    if user_id is not None:
        checked_at = datetime.now().astimezone().isoformat(timespec="seconds")
        alert_id = None
        if matched_alert:
            alert_id = storage.remember_alert(matched_alert)
        storage.log_check(message, alert_id, checked_at, user_id)

    return matched_alert, score

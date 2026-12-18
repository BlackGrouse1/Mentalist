import re
from collections import defaultdict

from search.records import key

TOPICS = {
    "Разработка": r"python|javascript|rust|typescript|разработ\w*|developer|программирован\w*",
    "Дизайн": r"дизайн\w*|figma|design\w*|иллюстрат\w*",
    "Спорт": r"теннис\w*|спорт\w*|футбол\w*|плавани\w*|волейбол\w*",
    "Олимпиады": r"олимпиад\w*|olympiad\w*",
    "Музыка": r"music\w*|музык\w*|гитар\w*",
    "Фотография": r"фотограф\w*|photograph\w*",
}


def recurring_phrases(nodes):
    occurrences = defaultdict(set)
    for node in nodes:
        text = key(node.get("description", "")[:1000])
        words = re.findall(r"[^\W\d_]+", text)
        for offset in range(len(words) - 2):
            phrase = " ".join(words[offset:offset + 3])
            if len(phrase) >= 14:
                occurrences[phrase].add(node["id"])
    candidates = [(phrase, ids) for phrase, ids in occurrences.items() if len(ids) > 1]
    candidates.sort(key=lambda pair: (-len(pair[1]), -len(pair[0]), pair[0]))
    selected = []
    for phrase, ids in candidates:
        if any(len(set(phrase.split()) & set(item["text"].split())) >= 2 for item in selected):
            continue
        selected.append({"text": phrase, "ids": sorted(ids)})
        if len(selected) == 5:
            break
    return selected


def summarize(nodes, edges):
    groups = defaultdict(list)
    names = set()
    descriptions = 0
    repeated = defaultdict(list)
    for node in nodes:
        if node.get("image_ref"):
            repeated[("image_ref", node["image_ref"])].append(node["id"])
        if node.get("name"):
            names.add(tuple(sorted(key(node["name"]).split())))
        text = node.get("description", "").strip()
        if not text:
            continue
        descriptions += 1
        repeated[("description", key(text))].append(node["id"])
        for topic, pattern in TOPICS.items():
            hit = re.search(r"\b(?:" + pattern + r")\b", text, re.I)
            if hit:
                groups[topic].append({"id": node["id"], "word": hit.group()})
    photos = [edge for edge in edges if
              {"identical_avatar", "identical_pixels"}.intersection(edge["reasons"])]
    notes = []
    if len(names) > 1:
        notes.append("В источниках разные имена. Проверьте, не смешаны ли несколько людей.")
    if photos:
        notes.append("Одна картинка встречается в нескольких записях. Это может быть общий логотип или стандартная иконка.")
    if descriptions < len(nodes):
        notes.append(f"Без описания — {len(nodes) - descriptions}. Для этих записей недостаточно текста.")
    if any(n.get("online") for n in nodes):
        notes.append("Сайты могут возвращать шаблонный текст или страницу ошибки. Проверьте ссылки вручную.")
    if not any(len(items) > 1 for items in groups.values()) and descriptions > 1:
        notes.append("Среди проверенных тем нет общей для нескольких описаний.")
    duplicates = [{"kind": kind, "ids": ids} for (kind, _), ids in repeated.items()
                  if len(ids) > 1]
    return {"descriptions": descriptions, "photo_pairs": len(photos), "duplicates": duplicates,
            "phrases": recurring_phrases(nodes),
            "topics": dict(groups), "notes": notes}

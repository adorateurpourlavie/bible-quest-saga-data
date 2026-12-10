#!/usr/bin/env python3
"""Validateur complet du contenu de data_repo/ et assets/seed/.

Usage :
  python3 tool/validate_content.py
  python3 tool/validate_content.py --published ~/bible-quest-saga-data

Utilise uniquement la bibliothèque standard Python.
Retourne 0 ("Tout est prêt à publier") ou 1 avec la liste des problèmes en français.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
from pathlib import Path
from typing import Any

REQUIRED_FEEDS = {
    "questions",
    "verses",
    "events",
    "articles",
    "config",
    "chapters",
    "minigames",
}

ALLOWED_CHAPTER_COLORS = {"vert", "soleil", "corail", "ciel", "lavande"}
ALLOWED_MOTIFS = {
    "pluie",
    "arche",
    "animaux",
    "olivier",
    "arc_en_ciel",
    "colombe",
    "soleil",
    "lune",
    "etoiles",
    "vagues",
    "foret",
    "fleur",
    "montagne",
    "tente",
    "feu",
    "puits",
    "livre",
    "coeur",
    "couronne",
    "lampe",
    "pain",
    "poisson",
    "harpe",
    "buisson",
}
ALLOWED_PORTRAITS = {
    "noe",
    "abraham",
    "sara",
    "isaac",
    "jacob",
    "joseph",
    "moise",
    "myriam",
    "josue",
    "ruth",
    "samuel",
    "david",
    "salomon",
    "elie",
    "esther",
    "daniel",
    "jonas",
    "marie",
    "pierre",
    "jean",
    "paul",
    "lydie",
    "marthe",
    "zachee",
    "timothee",
}
ALLOWED_ANIMALS = {
    "colombe",
    "lion",
    "brebis",
    "elephant",
    "girafe",
    "chameau",
    "renard",
    "hibou",
    "cerf",
    "tortue",
    "corbeau",
    "belier",
}
ALLOWED_FRESCOES = {"bon_berger", "creation", "arche", "nativite", "cene"}
ALLOWED_QUESTION_TYPES = {"qcm", "vrai_faux", "curseur", "jauge", "roue", "ordre"}
EXPECTED_MINIGAMES = {
    "tri_sacre",
    "lien_de_foi",
    "arche_animaux",
    "verset_mele",
    "memoire_lumiere",
    "chemin_de_david",
}

SEED_FILE_MAP: dict[str, str] = {
    "manifest.json": "manifest.json",
    "questions/fr.json": "questions_fr.json",
    "questions/en.json": "questions_en.json",
    "verses/verses.json": "verses.json",
    "events/events.json": "events.json",
    "events/noel_2026.json": "event_noel_2026.json",
    "events/paques_2027.json": "event_paques_2027.json",
    "articles/fr.json": "articles_fr.json",
    "articles/en.json": "articles_en.json",
    "config/config.json": "config.json",
    "chapters.json": "chapters.json",
    "minigames/tri_sacre.json": "minigame_tri_sacre.json",
    "minigames/lien_de_foi.json": "minigame_lien_de_foi.json",
    "minigames/arche_animaux.json": "minigame_arche_animaux.json",
    "minigames/verset_mele.json": "minigame_verset_mele.json",
    "minigames/memoire_lumiere.json": "minigame_memoire_lumiere.json",
    "minigames/chemin_de_david.json": "minigame_chemin_de_david.json",
}

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _expected_leap_dates() -> list[str]:
    cursor = datetime.date(2024, 1, 1)
    out: list[str] = []
    for _ in range(366):
        out.append(cursor.strftime("%m-%d"))
        cursor += datetime.timedelta(days=1)
    return out


def _read_json(path: Path, label: str, errors: list[str]) -> Any | None:
    if not path.exists():
        errors.append(f"Fichier manquant : {label} ({path})")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"JSON invalide dans {label} : {exc}")
        return None


def _count_review_recursive(obj: Any) -> int:
    count = 0
    if isinstance(obj, dict):
        if obj.get("review") is True:
            count += 1
        for val in obj.values():
            count += _count_review_recursive(val)
    elif isinstance(obj, list):
        for item in obj:
            count += _count_review_recursive(item)
    return count


def _validate_question_item(
    q: Any,
    *,
    expected_lang: str,
    file_label: str,
    index: int,
    errors: list[str],
    allow_special_level: bool = False,
) -> dict[str, Any] | None:
    ctx = f"{file_label}[{index}]"
    if not isinstance(q, dict):
        errors.append(f"{ctx} : objet question attendu.")
        return None

    for req in ("id", "lang", "chapter", "level", "type", "prompt", "explanation", "reference", "difficulty", "timeLimit", "payload"):
        if req not in q:
            errors.append(f"{ctx} : champ obligatoire '{req}' manquant.")
            return None

    qid = q.get("id")
    if not isinstance(qid, str) or not qid.strip():
        errors.append(f"{ctx} : 'id' doit être une chaîne non vide.")
        return None
    ctx = f"{file_label} ({qid})"

    if q.get("lang") != expected_lang:
        errors.append(f"{ctx} : 'lang' vaut '{q.get('lang')}', attendu '{expected_lang}'.")

    ch = q.get("chapter")
    lvl = q.get("level")
    if not isinstance(ch, int) or isinstance(ch, bool) or ch < 1:
        errors.append(f"{ctx} : 'chapter' invalide ({ch}).")
    if not isinstance(lvl, int) or isinstance(lvl, bool) or lvl < 1:
        errors.append(f"{ctx} : 'level' invalide ({lvl}).")
    elif not allow_special_level and lvl % 5 == 0:
        errors.append(f"{ctx} : le niveau {lvl} est un stage spécial et ne doit pas contenir de question.")

    if not isinstance(q.get("prompt"), str) or not q["prompt"].strip():
        errors.append(f"{ctx} : 'prompt' vide.")
    if not isinstance(q.get("explanation"), str):
        errors.append(f"{ctx} : 'explanation' doit être une chaîne.")
    if not isinstance(q.get("reference"), str):
        errors.append(f"{ctx} : 'reference' doit être une chaîne.")

    diff = q.get("difficulty")
    if not isinstance(diff, int) or isinstance(diff, bool) or diff not in (1, 2, 3):
        errors.append(f"{ctx} : 'difficulty' doit valoir 1, 2 ou 3 ({diff}).")

    tl = q.get("timeLimit")
    if not isinstance(tl, int) or isinstance(tl, bool) or not (5 <= tl <= 120):
        errors.append(f"{ctx} : 'timeLimit' hors bornes [5, 120] ({tl}).")

    qtype = q.get("type")
    if qtype not in ALLOWED_QUESTION_TYPES:
        errors.append(f"{ctx} : type inconnu '{qtype}'.")
        return None

    payload = q.get("payload")
    if not isinstance(payload, dict):
        errors.append(f"{ctx} : 'payload' doit être un objet.")
        return q

    if qtype == "qcm":
        opts = payload.get("options")
        ans = payload.get("answer")
        if not isinstance(opts, list) or not (2 <= len(opts) <= 4) or any(not isinstance(o, str) or not o.strip() for o in opts):
            errors.append(f"{ctx} : payload.options doit contenir 2 à 4 choix non vides.")
        elif not isinstance(ans, int) or isinstance(ans, bool) or not (0 <= ans < len(opts)):
            errors.append(f"{ctx} : payload.answer ({ans}) hors plage des choix [0, {len(opts) - 1}].")
    elif qtype == "vrai_faux":
        if not isinstance(payload.get("answer"), bool):
            errors.append(f"{ctx} : payload.answer doit être un booléen pour vrai_faux.")
    elif qtype in ("curseur", "jauge"):
        mn, mx, step, ans, tol, unit = (
            payload.get("min"),
            payload.get("max"),
            payload.get("step"),
            payload.get("answer"),
            payload.get("tolerance"),
            payload.get("unit"),
        )
        if any(not isinstance(x, (int, float)) or isinstance(x, bool) for x in (mn, mx, step, ans, tol)) or not isinstance(unit, str):
            errors.append(f"{ctx} : payload numérique invalide pour {qtype}.")
        elif mx <= mn or step <= 0 or tol < 0 or ans < mn or ans > mx:
            errors.append(f"{ctx} : bornes/réponse/pas/tolérance incohérents pour {qtype}.")
    elif qtype == "roue":
        opts = payload.get("options")
        ans_id = payload.get("answer")
        if not isinstance(opts, list) or len(opts) < 2 or not isinstance(ans_id, str):
            errors.append(f"{ctx} : payload roue invalide.")
        else:
            opt_ids = {o.get("id") for o in opts if isinstance(o, dict) and o.get("id") and o.get("label")}
            if ans_id not in opt_ids:
                errors.append(f"{ctx} : payload.answer ('{ans_id}') introuvable dans options roue.")
    elif qtype == "ordre":
        items = payload.get("items")
        if not isinstance(items, list) or len(items) < 2 or any(not isinstance(it, str) or not it.strip() for it in items):
            errors.append(f"{ctx} : payload.items doit contenir au moins 2 éléments non vides.")

    return q


def _validate_questions(
    data_dir: Path,
    chapters_data: list[dict[str, Any]] | None,
    errors: list[str],
) -> tuple[int, int]:
    review_count = 0
    needs_translation_count = 0

    parsed_by_lang: dict[str, dict[str, dict[str, Any]]] = {"fr": {}, "en": {}}
    for lang in ("fr", "en"):
        raw = _read_json(data_dir / "questions" / f"{lang}.json", f"questions/{lang}.json", errors)
        if raw is None:
            continue
        if not isinstance(raw, list):
            errors.append(f"questions/{lang}.json : tableau JSON attendu.")
            continue
        for i, item in enumerate(raw):
            q = _validate_question_item(
                item,
                expected_lang=lang,
                file_label=f"questions/{lang}.json",
                index=i,
                errors=errors,
            )
            if q is None:
                continue
            qid = q["id"]
            if qid in parsed_by_lang[lang]:
                errors.append(f"questions/{lang}.json : identifiant en doublon '{qid}'.")
            parsed_by_lang[lang][qid] = q
            if q.get("review") is True:
                review_count += 1
            if q.get("needsTranslation") is True:
                needs_translation_count += 1

    fr_ids = set(parsed_by_lang["fr"].keys())
    en_ids = set(parsed_by_lang["en"].keys())
    only_fr = sorted(fr_ids - en_ids)
    only_en = sorted(en_ids - fr_ids)
    if only_fr:
        errors.append(f"Questions présentes uniquement en FR : {', '.join(only_fr[:10])}")
    if only_en:
        errors.append(f"Questions présentes uniquement en EN : {', '.join(only_en[:10])}")

    for qid in sorted(fr_ids & en_ids):
        fq = parsed_by_lang["fr"][qid]
        eq = parsed_by_lang["en"][qid]
        if (fq.get("chapter"), fq.get("level"), fq.get("type")) != (eq.get("chapter"), eq.get("level"), eq.get("type")):
            errors.append(f"Désaccord FR/EN pour la question '{qid}' (chapitre/niveau/type).")

    # Contrôle >= 4 questions actives (non retirées, non en attente de traduction) par niveau normal
    if isinstance(chapters_data, list):
        for ch in chapters_data:
            cid = ch.get("id")
            levels = ch.get("levels", 15)
            if not isinstance(cid, int) or not isinstance(levels, int):
                continue
            for lvl in range(1, levels + 1):
                if lvl % 5 == 0:
                    continue
                for lang in ("fr", "en"):
                    active_count = sum(
                        1
                        for q in parsed_by_lang[lang].values()
                        if q.get("chapter") == cid
                        and q.get("level") == lvl
                        and q.get("retired") is not True
                        and q.get("needsTranslation") is not True
                    )
                    if active_count < 4:
                        errors.append(
                            f"Chapitre {cid}, niveau {lvl} ({lang}) : seulement {active_count} question(s) active(s) (minimum 4 requis)."
                        )

    return review_count, needs_translation_count


def _validate_verses(data_dir: Path, errors: list[str]) -> int:
    raw = _read_json(data_dir / "verses" / "verses.json", "verses/verses.json", errors)
    if raw is None:
        return 0
    if not isinstance(raw, list):
        errors.append("verses/verses.json : tableau JSON attendu.")
        return 0

    review_count = 0
    expected_dates = _expected_leap_dates()
    if len(raw) != 366:
        errors.append(f"verses/verses.json : {len(raw)} verset(s) trouvé(s), exactement 366 requis.")

    seen_dates: set[str] = set()
    seen_ids: set[str] = set()
    seen_fr_refs: set[str] = set()
    seen_en_refs: set[str] = set()
    by_date: dict[str, dict[str, Any]] = {}

    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            errors.append(f"verses/verses.json[{i}] : objet attendu.")
            continue
        vid = item.get("id")
        date = item.get("date")
        if not isinstance(vid, str) or not vid.strip():
            errors.append(f"verses/verses.json[{i}] : id invalide.")
            continue
        if vid in seen_ids:
            errors.append(f"verses/verses.json : id en doublon '{vid}'.")
        seen_ids.add(vid)

        if not isinstance(date, str):
            errors.append(f"verses/verses.json ({vid}) : date invalide.")
            continue
        if date in seen_dates:
            errors.append(f"verses/verses.json : date en doublon '{date}'.")
        seen_dates.add(date)
        by_date[date] = item

        if item.get("review") is True:
            review_count += 1

        ref = item.get("reference")
        text = item.get("text")
        tr = item.get("translation")
        if not isinstance(tr, dict) or tr.get("fr") != "Louis Segond 1910" or tr.get("en") != "King James Version":
            errors.append(f"Verset {date} ({vid}) : traduction attendue 'Louis Segond 1910' / 'King James Version'.")
        if not isinstance(ref, dict) or not isinstance(ref.get("fr"), str) or not isinstance(ref.get("en"), str):
            errors.append(f"Verset {date} ({vid}) : références fr/en invalides.")
            continue
        fr_ref = ref["fr"].strip()
        en_ref = ref["en"].strip()
        if not fr_ref or not en_ref:
            errors.append(f"Verset {date} ({vid}) : référence vide.")
        if fr_ref in seen_fr_refs:
            errors.append(f"Verset {date} ({vid}) : référence FR en doublon '{fr_ref}'.")
        seen_fr_refs.add(fr_ref)
        if en_ref in seen_en_refs:
            errors.append(f"Verset {date} ({vid}) : référence EN en doublon '{en_ref}'.")
        seen_en_refs.add(en_ref)

        if not isinstance(text, dict) or not isinstance(text.get("fr"), str) or not isinstance(text.get("en"), str):
            errors.append(f"Verset {date} ({vid}) : texte fr/en manquant.")
            continue
        fr_t = text["fr"].strip()
        en_t = text["en"].strip()
        if not fr_t or not en_t:
            errors.append(f"Verset {date} ({vid}) : texte vide.")
            continue
        if len(fr_t.split()) > 25:
            errors.append(f"Verset {date} ({fr_ref}) FR dépasse 25 mots ({len(fr_t.split())}).")
        if len(en_t.split()) > 25:
            errors.append(f"Verset {date} ({en_ref}) EN dépasse 25 mots ({len(en_t.split())}).")
        if fr_t[0].islower():
            errors.append(f"Verset {date} ({fr_ref}) FR commence par une minuscule ('{fr_t[0]}').")
        if en_t[0].islower():
            errors.append(f"Verset {date} ({en_ref}) EN commence par une minuscule ('{en_t[0]}').")
        if fr_t[-1] in ",;:":
            errors.append(f"Verset {date} ({fr_ref}) FR se termine par '{fr_t[-1]}' (phrase incomplète).")
        if date != "12-18" and en_t[-1] in ",;:":
            errors.append(f"Verset {date} ({en_ref}) EN se termine par '{en_t[-1]}' (phrase incomplète).")

    missing_dates = sorted(set(expected_dates) - seen_dates)
    if missing_dates:
        errors.append(f"verses/verses.json : date(s) manquante(s) : {', '.join(missing_dates[:10])}")
    v_christmas = by_date.get("12-25")
    if not v_christmas or (v_christmas.get("reference") or {}).get("fr") != "Luc 2:11":
        errors.append("verses/verses.json : le verset du 12-25 doit être Luc 2:11.")

    return review_count


def _validate_chapters(data_dir: Path, errors: list[str]) -> tuple[list[dict[str, Any]] | None, int]:
    raw = _read_json(data_dir / "chapters.json", "chapters.json", errors)
    if raw is None:
        return None, 0
    if not isinstance(raw, list) or not raw:
        errors.append("chapters.json : tableau non vide attendu.")
        return None, 0

    review_count = _count_review_recursive(raw)
    seen_ids: set[int] = set()
    for i, ch in enumerate(raw):
        if not isinstance(ch, dict):
            errors.append(f"chapters.json[{i}] : objet attendu.")
            continue
        cid = ch.get("id")
        if not isinstance(cid, int) or cid < 1 or cid in seen_ids:
            errors.append(f"chapters.json[{i}] : 'id' invalide ou dupliqué ({cid}).")
            continue
        seen_ids.add(cid)
        if ch.get("color") not in ALLOWED_CHAPTER_COLORS:
            errors.append(f"Chapitre {cid} : couleur inconnue '{ch.get('color')}'.")
        title = ch.get("title")
        if not isinstance(title, dict) or not str(title.get("fr", "")).strip() or not str(title.get("en", "")).strip():
            errors.append(f"Chapitre {cid} : titre fr/en manquant.")
        if not isinstance(ch.get("books"), str) or not ch["books"].strip():
            errors.append(f"Chapitre {cid} : champ 'books' vide.")
        levels = ch.get("levels")
        infos = ch.get("levelInfo")
        if not isinstance(levels, int) or levels < 1:
            errors.append(f"Chapitre {cid} : nombre de niveaux invalide ({levels}).")
        elif not isinstance(infos, list) or len(infos) != levels:
            errors.append(f"Chapitre {cid} : levelInfo doit contenir exactement {levels} entrées.")
        else:
            for lidx, info in enumerate(infos, 1):
                if not isinstance(info, dict):
                    errors.append(f"Chapitre {cid} niveau {lidx} : objet levelInfo attendu.")
                    continue
                lt = info.get("title")
                if not isinstance(lt, dict) or not str(lt.get("fr", "")).strip() or not str(lt.get("en", "")).strip():
                    errors.append(f"Chapitre {cid} niveau {lidx} : titre fr/en manquant.")
                if info.get("motif") not in ALLOWED_MOTIFS:
                    errors.append(f"Chapitre {cid} niveau {lidx} : motif inconnu '{info.get('motif')}'.")

    return raw, review_count


def _validate_minigames(data_dir: Path, errors: list[str]) -> int:
    review_count = 0
    for gid in sorted(EXPECTED_MINIGAMES):
        rel = f"minigames/{gid}.json"
        doc = _read_json(data_dir / rel, rel, errors)
        if doc is None:
            continue
        if not isinstance(doc, dict):
            errors.append(f"{rel} : objet JSON attendu.")
            continue
        if doc.get("gameId") != gid:
            errors.append(f"{rel} : gameId '{doc.get('gameId')}' != '{gid}'.")
        review_count += _count_review_recursive(doc)
        for lang in ("fr", "en"):
            rounds = doc.get(lang)
            if not isinstance(rounds, list) or len(rounds) < 10:
                errors.append(f"{rel} ({lang}) : au moins 10 manches requises.")
                continue
            for r in rounds:
                if not isinstance(r, dict) or not str(r.get("id", "")).strip():
                    errors.append(f"{rel} ({lang}) : manche sans identifiant.")
                    continue
                rid = r["id"]
                if gid == "tri_sacre":
                    for card in r.get("cards", []):
                        p = card.get("portrait")
                        if p is not None and p not in ALLOWED_PORTRAITS:
                            errors.append(f"{rel} ({lang}:{rid}) : portrait invalide '{p}'.")
                        m = card.get("motif")
                        if m is not None and m not in ALLOWED_MOTIFS:
                            errors.append(f"{rel} ({lang}:{rid}) : motif invalide '{m}'.")
                elif gid == "lien_de_foi":
                    for pair in r.get("pairs", []):
                        for key in ("leftPortrait", "rightPortrait"):
                            p = pair.get(key)
                            if p is not None and p not in ALLOWED_PORTRAITS:
                                errors.append(f"{rel} ({lang}:{rid}) : {key} invalide '{p}'.")
                        for key in ("leftMotif", "rightMotif"):
                            m = pair.get(key)
                            if m is not None and m not in ALLOWED_MOTIFS:
                                errors.append(f"{rel} ({lang}:{rid}) : {key} invalide '{m}'.")
                elif gid == "arche_animaux":
                    for pair in r.get("pairs", []):
                        a = pair.get("animal")
                        if a is not None and a not in ALLOWED_ANIMALS:
                            errors.append(f"{rel} ({lang}:{rid}) : animal invalide '{a}'.")
                elif gid == "memoire_lumiere":
                    fresco = r.get("fresco")
                    if fresco is not None and fresco not in ALLOWED_FRESCOES:
                        errors.append(f"{rel} ({lang}:{rid}) : fresque invalide '{fresco}'.")
                    pairs = r.get("pairs", [])
                    if len(pairs) > 6:
                        errors.append(f"{rel} ({lang}:{rid}) : maximum 6 paires en mémoire ({len(pairs)}).")
                elif gid == "chemin_de_david":
                    qs = r.get("questions", [])
                    if len(qs) != 5:
                        errors.append(f"{rel} ({lang}:{rid}) : exactement 5 questions requises pour le chemin de David ({len(qs)}).")
    return review_count


def _validate_events_articles_config(data_dir: Path, errors: list[str]) -> tuple[int, int]:
    review_count = 0
    needs_translation = 0

    events_raw = _read_json(data_dir / "events" / "events.json", "events/events.json", errors)
    if isinstance(events_raw, list):
        review_count += _count_review_recursive(events_raw)
        for i, ev in enumerate(events_raw):
            if not isinstance(ev, dict):
                errors.append(f"events/events.json[{i}] : objet attendu.")
                continue
            for req in ("id", "theme", "start", "end", "title", "subtitle"):
                if req not in ev:
                    errors.append(f"events/events.json[{i}] : champ '{req}' manquant.")
            if not DATE_PATTERN.match(str(ev.get("start", ""))) or not DATE_PATTERN.match(str(ev.get("end", ""))):
                errors.append(f"events/events.json ({ev.get('id')}) : format de date YYYY-MM-DD requis.")
            qfile = ev.get("questionsFile")
            if qfile:
                qpayload = _read_json(data_dir / qfile, qfile, errors)
                if isinstance(qpayload, dict):
                    review_count += _count_review_recursive(qpayload)
                    for lang in ("fr", "en"):
                        for idx, q in enumerate(qpayload.get(lang, [])):
                            parsed = _validate_question_item(
                                q,
                                expected_lang=lang,
                                file_label=qfile,
                                index=idx,
                                errors=errors,
                                allow_special_level=True,
                            )
                            if parsed and parsed.get("needsTranslation") is True:
                                needs_translation += 1

    for lang in ("fr", "en"):
        rel = f"articles/{lang}.json"
        arts = _read_json(data_dir / rel, rel, errors)
        if isinstance(arts, list):
            review_count += _count_review_recursive(arts)
            for i, art in enumerate(arts):
                if not isinstance(art, dict):
                    errors.append(f"{rel}[{i}] : objet attendu.")
                    continue
                for req in ("id", "lang", "title", "excerpt", "url", "readingMinutes", "publishedAt", "blocks"):
                    if req not in art:
                        errors.append(f"{rel}[{i}] : champ '{req}' manquant.")
                if not isinstance(art.get("blocks"), list) or not art["blocks"]:
                    errors.append(f"{rel} ({art.get('id')}) : 'blocks' ne doit pas être vide.")

    cfg = _read_json(data_dir / "config" / "config.json", "config/config.json", errors)
    if isinstance(cfg, dict):
        for req in (
            "grades",
            "prestigeStepXp",
            "difficultyMultipliers",
            "maxLamps",
            "lampRechargeMinutes",
            "shalomLampRechargeMinutes",
            "articleReadXp",
            "adorinoXpBonusRate",
        ):
            if req not in cfg:
                errors.append(f"config/config.json : champ '{req}' manquant.")

    return review_count, needs_translation


def _feed_files(meta: dict[str, Any]) -> list[str]:
    files: list[str] = []
    if isinstance(meta.get("file"), str):
        files.append(meta["file"])
    if isinstance(meta.get("files"), dict):
        files.extend(str(v) for v in meta["files"].values() if isinstance(v, str))
    return files


def _validate_manifest_and_published(
    data_dir: Path,
    seed_dir: Path | None,
    published_dir: Path | None,
    errors: list[str],
    *,
    standalone_root: bool = False,
) -> None:
    manifest = _read_json(data_dir / "manifest.json", "manifest.json", errors)
    if not isinstance(manifest, dict):
        return

    if manifest.get("schema") != 1:
        errors.append(f"manifest.json : 'schema' doit valoir 1 ({manifest.get('schema')}).")

    feeds = manifest.get("feeds")
    if not isinstance(feeds, dict):
        errors.append("manifest.json : objet 'feeds' manquant.")
        return

    missing_feeds = sorted(REQUIRED_FEEDS - set(feeds.keys()))
    if missing_feeds:
        errors.append(f"manifest.json : flux manquant(s) : {', '.join(missing_feeds)}")

    for fname, meta in feeds.items():
        if not isinstance(meta, dict):
            errors.append(f"manifest.json : le flux '{fname}' doit être un objet.")
            continue
        ver = meta.get("version")
        if not isinstance(ver, int) or isinstance(ver, bool) or ver < 1:
            errors.append(f"manifest.json : version invalide pour '{fname}' ({ver}).")
        files = _feed_files(meta)
        if not files:
            errors.append(f"manifest.json : aucun fichier déclaré pour '{fname}'.")
        for rel in files:
            if not (data_dir / rel).exists():
                errors.append(f"manifest.json ({fname}) : fichier introuvable dans data_repo/ : {rel}")

    # Vérifie que assets/seed/ est exactement à jour avec data_repo/ (sauf en mode --root autonome)
    if not standalone_root and seed_dir is not None:
        for data_rel, seed_name in SEED_FILE_MAP.items():
            src_file = data_dir / data_rel
            dst_file = seed_dir / seed_name
            if not src_file.exists():
                continue
            if not dst_file.exists():
                errors.append(f"assets/seed/{seed_name} est manquant (copie attendue depuis data_repo/{data_rel}).")
                continue
            if src_file.read_bytes() != dst_file.read_bytes():
                errors.append(
                    f"assets/seed/{seed_name} n'est pas synchronisé avec data_repo/{data_rel}."
                )

    # Contrôle contre le clone publié (--published), sauté en mode --root autonome
    if not standalone_root and published_dir is not None:
        resolved_pub = published_dir.expanduser()
        if not resolved_pub.exists() or not resolved_pub.is_dir():
            errors.append(f"Dépôt publié introuvable : {resolved_pub}")
            return
        pub_manifest = _read_json(resolved_pub / "manifest.json", f"{resolved_pub}/manifest.json", errors)
        if not isinstance(pub_manifest, dict):
            return
        pub_feeds = pub_manifest.get("feeds", {})
        for fname, local_meta in feeds.items():
            if not isinstance(local_meta, dict):
                continue
            pub_meta = pub_feeds.get(fname)
            if not isinstance(pub_meta, dict):
                continue
            local_ver = int(local_meta.get("version", 0))
            pub_ver = int(pub_meta.get("version", 0))
            local_files = _feed_files(local_meta)
            pub_files = _feed_files(pub_meta)
            changed = set(local_files) != set(pub_files)
            if not changed:
                for rel in local_files:
                    lf = data_dir / rel
                    pf = resolved_pub / rel
                    if lf.exists() and (not pf.exists() or lf.read_bytes() != pf.read_bytes()):
                        changed = True
                        break
            if changed and local_ver <= pub_ver:
                errors.append(
                    f"Version oubliée dans manifest.json pour le flux '{fname}' : "
                    f"contenu modifié par rapport au dépôt publié mais version locale ({local_ver}) <= version publiée ({pub_ver})."
                )


def validate_all(
    *,
    data_dir: Path,
    seed_dir: Path | None = None,
    published_dir: Path | None = None,
    standalone_root: bool = False,
) -> dict[str, Any]:
    """Exécute tous les contrôles de cohérence et retourne le résultat structuré."""
    errors: list[str] = []

    chapters_data, ch_review = _validate_chapters(data_dir, errors)
    q_review, q_nt = _validate_questions(data_dir, chapters_data, errors)
    v_review = _validate_verses(data_dir, errors)
    mg_review = _validate_minigames(data_dir, errors)
    ev_art_review, ev_nt = _validate_events_articles_config(data_dir, errors)
    _validate_manifest_and_published(
        data_dir,
        seed_dir,
        published_dir,
        errors,
        standalone_root=standalone_root,
    )

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "review_count": ch_review + q_review + v_review + mg_review + ev_art_review,
        "needs_translation_count": q_nt + ev_nt,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Valide tout le contenu de data_repo/ et sa synchronisation avec assets/seed/."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Valide un dépôt de contenu autonome (ignore assets/seed et --published).",
    )
    parser.add_argument(
        "--published",
        type=Path,
        default=None,
        help="Chemin du clone local publié (ex: ~/bible-quest-saga-data) pour vérifier les versions.",
    )
    parser.add_argument("--data-dir", type=Path, default=Path("data_repo"))
    parser.add_argument("--seed-dir", type=Path, default=Path("assets/seed"))
    args = parser.parse_args()

    standalone = args.root is not None
    effective_data_dir = args.root if standalone else args.data_dir
    pub = None if standalone or args.published is None else Path(os.path.expanduser(str(args.published)))
    result = validate_all(
        data_dir=effective_data_dir,
        seed_dir=None if standalone else args.seed_dir,
        published_dir=pub,
        standalone_root=standalone,
    )

    print(
        f"ℹ️  Fiches encore en relecture (review: true) : {result['review_count']}"
    )
    print(
        f"ℹ️  Questions en attente de traduction (needsTranslation: true) : {result['needs_translation_count']}"
    )

    if result["ok"]:
        print("Tout est prêt à publier")
        return 0

    print(f"❌ {len(result['errors'])} problème(s) détecté(s) :")
    for err in result["errors"]:
        print(f"  - {err}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

# Guide de contribution — Contenu Bible Quest Saga

Bienvenue dans le dépôt de contenu de **Bible Quest Saga** (`adorateurpourlavie/bible-quest-saga-data`).
Ce dépôt contient uniquement des fichiers texte au format **JSON** : les questions, les versets du jour, les événements de fêtes, les articles et les réglages du jeu.

L'application lit ces fichiers depuis GitHub lorsqu'une connexion Internet est disponible, **et** fonctionne hors ligne grâce aux données embarquées.

---

## Règle d'or : toujours augmenter le numéro de version !

Dans le fichier `manifest.json`, chaque rubrique (`questions`, `verses`, `events`, `articles`, `config`) possède un champ `"version"` (un nombre entier : `1`, `2`, `3`, etc.).

**À chaque modification d'un fichier, vous DEVEZ augmenter de +1 le `"version"` correspondant dans `manifest.json`.**
Sans cela, l'application ne saura pas qu'il y a du nouveau contenu à télécharger.

Exemple : si vous ajoutez 5 questions dans `questions/fr.json`, passez `"questions": { "version": 1, ... }` à `"version": 2`.

---

## 1. Comment ajouter une question

Ouvrez `questions/fr.json` (et ajoutez la traduction dans `questions/en.json` avec le même `id`).
Chaque question est un bloc `{ ... }` dans la liste `[ ... ]` :

```json
{
  "id": "ch1_l1_q01",
  "lang": "fr",
  "chapter": 1,
  "level": 1,
  "type": "qcm",
  "prompt": "Qui a construit l'arche ?",
  "explanation": "Dieu a demandé à Noé de bâtir une arche en bois de gopher.",
  "reference": "Genèse 6:14",
  "difficulty": 1,
  "timeLimit": 25,
  "contributor": "Votre prénom ou null",
  "review": false,
  "payload": {
    "options": ["Moïse", "Noé", "Abraham", "David"],
    "answer": 1
  }
}
```

### Les 6 types de questions disponibles

1. **`qcm`** (Choix multiple) : `payload` contient `"options"` (2 à 4 réponses) et `"answer"` (position de la bonne réponse en commençant par `0` : `0` = 1ʳᵉ, `1` = 2ᵉ, `2` = 3ᵉ, `3` = 4ᵉ).
2. **`vrai_faux`** (Vrai ou Faux) : `payload` contient `"answer": true` (Vrai) ou `"answer": false` (Faux).
3. **`curseur`** (Curseur horizontal pour un nombre) : `payload` contient `"min"`, `"max"`, `"step"` (pas), `"answer"` (bonne réponse), `"tolerance"` (marge acceptée, ex. `0` ou `5`), `"unit"` (ex. `"jours"`).
4. **`jauge`** (Jauge verticale pour une mesure/hauteur) : même format que `curseur`.
5. **`roue`** (Roue à tourner) : `payload` contient `"options"` (liste de `{"id": "...", "label": "...", "avatar": "..."}`) et `"answer"` (l'`id` de la bonne option).
6. **`ordre`** (Remettre dans l'ordre) : `payload` contient `"items"` écrits **dans le bon ordre** (le jeu les mélangera automatiquement).

### Astuces importantes
- N'oubliez pas la virgule `,` entre deux blocs `{ ... }, { ... }`, mais **jamais** après le dernier bloc avant `]`.
- Vérifiez toujours la référence biblique (`Genèse 7:12`, etc.).
- Tant qu'une question n'a pas été relue par l'équipe, laissez `"review": true`. Une fois validée, mettez `"review": false` (ou supprimez la ligne).
- Augmentez `"version"` de `"questions"` dans `manifest.json`.

---

## 2. Comment ajouter un événement de fête

1. Ajoutez une entrée dans `events/events.json` avec :
   - `"id"` unique (ex. `"pentecote-2027"`)
   - `"theme"` (`"noel"`, `"paques"`, `"pentecote"`, `"avent"`, `"careme"`)
   - `"start"` et `"end"` au format `"AAAA-MM-JJ"`
   - `"title"` et `"subtitle"` en `"fr"` et `"en"`
   - `"questionsFile"` : chemin vers le fichier de questions de l'événement (ex. `"events/pentecote_2027.json"`)
   - `"verses"` : liste de références bibliques associées
   - `"rewardItem"` (facultatif) : identifiant d'un objet de l'Atelier (ex. `"scarf_noel"`, `"flowers_paques"`, `"flame_pentecote"`).
2. Créez le fichier de questions correspondant (ex. `events/pentecote_2027.json`) avec la structure `{"fr": [...], "en": [...]}` ou une liste plate avec `"lang": "fr"` / `"en"`.
3. Augmentez `"version"` de `"events"` dans `manifest.json`.

---

## 3. Comment ajouter un article

1. Ouvrez `articles/fr.json` (et `articles/en.json` pour la version anglaise).
2. Ajoutez un objet avec un `"id"` unique (ex. `"foi-de-noe"`), `"title"`, `"excerpt"`, `"url"` (lien sur `adorateurpourlavie.com`), `"image"` (`null` ou URL), `"readingMinutes"`, `"publishedAt"` (date ISO), et `"blocks"`.
3. Chaque élément de `"blocks"` a un `"type"` parmi :
   - `"p"` : paragraphe normal
   - `"h2"` : sous-titre
   - `"quote"` : citation ou verset (avec `"reference"` facultatif)
4. Augmentez `"version"` de `"articles"` dans `manifest.json`.

---

## 4. Comment ajouter ou corriger un verset du jour

Ouvrez `verses/verses.json`. Chaque entrée possède :
- `"id"` : ex. `"verse_01_01"`
- `"date"` : `"MM-JJ"` (ex. `"01-15"` pour le 15 janvier)
- `"reference"` : `"fr"` et `"en"` (ou texte commun)
- `"text"` : `{"fr": "...", "en": "..."}`
- `"translation"` : `{"fr": "Louis Segond 1910", "en": "King James Version"}`

Augmentez `"version"` de `"verses"` dans `manifest.json` après modification.

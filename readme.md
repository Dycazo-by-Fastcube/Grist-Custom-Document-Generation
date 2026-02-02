# Dynamic Template Rendering Engine  
# Moteur de rendu de templates dynamiques

---

## 🇫🇷 Français

### Présentation

Ce dépôt contient plusieurs **versions d’un moteur de rendu de templates**
écrit en Python pour **Grist**. 

Chaque version est fournie dans un **fichier distinct** et propose un niveau
de fonctionnalités différent.

Le moteur transforme des balises dynamiques en rendu **Markdown** et **HTML**
à partir de données métier.

---

### Concepts clés

Les templates supportent notamment :

- Valeur simple : `{{Champ}}`
- Liste : `{{Liste}}`
- Accès à un champ : `{{Liste}}.champ`
- Accès imbriqué : `{{Liste}}.champ(sous_champ)`
- Tableaux Markdown : `{{Liste}}.[col;col(sub)|Label]`
- Images HTML : `{{Image}}.img(...)`
- **Dates et datetimes formatées** : `{{Date}}.date(...)`, `{{Date}}.dt(...)`
- **Rendu inline des listes** : suffixe `.inline`

Les valeurs sont résolues depuis :
1. L’enregistrement courant (`rec`)
2. L’objet global `$Template`

---

### Version 1 — Rendu de base

**Fichier :** `template_render_v1.py`

#### Fonctionnalités

✅ Remplacement de balises simples  
✅ Rendu des listes en puces Markdown  
✅ Génération de tableaux Markdown  
✅ Support des images via `.img(...)`  
✅ Accès aux champs imbriqués  
✅ HTML sécurisé pour les images  

#### Syntaxes supportées

| Fonction | Exemple |
|-------|--------|
| Valeur simple | `{{Titre}}` |
| Liste (puces) | `{{Auteurs}}` |
| Champ de liste | `{{Auteurs}}.nom` |
| Tableau | `{{Produits}}.[nom;prix]` |

#### Limitations

- Pas de rendu inline (`A, B`)
- Listes en tableau limitées
- Expressions complexes non supportées dans les cellules
- Pas de suffixe `.inline`

---

### Version 2 — Rendu avancé

**Fichier :** `template_render_v2.py`

#### Fonctionnalités supplémentaires

🚀 Rendu inline des listes avec `.inline`  
🚀 `.inline` utilisable à tous les niveaux (y compris tableaux)  
🚀 Expressions complètes dans les cellules de tableau  
🚀 Rendu contrôlé des listes dans les tableaux  
🚀 Pré-traitement avancé des suffixes  
🚀 Plus grande flexibilité de mise en forme  

#### Nouvelles syntaxes

| Fonction | Exemple |
|-------|--------|
| Liste inline | `{{Tags}}.inline` |
| Champ inline | `{{Items}}.label.inline` |
| Inline en tableau | `{{Items}}.[tags.inline]` |

#### Règles de rendu

- **Hors tableau**
  - Liste → puces
  - `.inline` → `A, B`

- **Dans un tableau**
  - Liste → `["A","B"]`
  - `.inline` → `A, B`

---

### Choisir une version

| Besoin | Version |
|-----|--------|
| Documents simples | V1 |
| Tableaux riches | V2 |
| Compatibilité simple | V1 |
| Mise en forme fine | V2 |
| Formatage des dates | 2.1

---

---

### Version 2.1 — Dates & Datetimes

**Fichier :** `template_render_v2.1.py`

Cette version étend V2 avec un moteur complet de formatage des dates et datetimes,
localisé par langue.

#### Nouvelles fonctionnalités

🗓️ Support des suffixes `.date(...)` et `.dt(...)`  
🗓️ Conversion automatique depuis `date`, `datetime`, chaînes ISO  
🗓️ Aliases de formats prédéfinis  
🗓️ Patterns personnalisés (`YYYY`, `DD`, `MMMM`, `dddd`, etc.)  
🗓️ Localisation par langue (`FR`, `EN`, `DE`, `ES`, `IT`, `PT`)  
🗓️ Utilisable partout (texte, listes, tableaux)  
🗓️ Support des listes de dates  

#### Syntaxes
| Fonction | Exemple |
|---------|---------|
| Date courte | `{{StartDate}}.date(@short)` |
| Date longue | `{{StartDate}}.date(@long)` |
| Date complète | `{{StartDate}}.date(@full|FR)` |
| ISO date | `{{StartDate}}.date(@iso)` |
| Datetime ISO | `{{StartDate}}.dt(@iso_dt)` |
| Pattern libre | `{{StartDate}}.date(dddd DD MMMM YYYY|EN)` |

```md
| Date complète | `{{StartDate}}.date(@full|FR)` |
| Pattern libre | `{{StartDate}}.date(dddd DD MMMM YYYY|EN)` |
```

#### Aliases disponibles

| Alias | Résultat |
|------|----------|
| `@short` | `DD/MM/YY` |
| `@medium` | `DD MMM YYYY` |
| `@long` | `DD MMMM YYYY` |
| `@full` | `dddd DD MMMM YYYY` |
| `@iso` | `YYYY-MM-DD` |
| `@iso_dt` | `YYYY-MM-DD HH:mm` |
| `@iso_dt_s` | `YYYY-MM-DD HH:mm:ss` |

Les dates peuvent également être utilisées dans les tableaux :

```md
{{Orders}}.[created_at.date(@medium)|Date; total|Total]
```

---

## 🇬🇧 English

### Overview

This repository contains multiple **versions of a Python-based template
rendering engine**.  
Each version is delivered as a **separate file** and provides a different
feature set.

The engine converts dynamic placeholders into **Markdown** and **HTML**
output using business data.

---

### Core Concepts

Templates support:

- Simple values: `{{Field}}`
- Lists: `{{List}}`
- Field access: `{{List}}.field`
- Nested access: `{{List}}.field(subfield)`
- Markdown tables: `{{List}}.[col;col(sub)|Label]`
- HTML images: `{{Image}}.img(...)`

Values are resolved from:
1. The current record (`rec`)
2. The global `$Template` object

---

### Version 1 — Core Rendering

**File:** `template_render_v1.py`

#### Features

✅ Simple placeholder replacement  
✅ Markdown bullet lists  
✅ Markdown table generation  
✅ Image rendering via `.img(...)`  
✅ Nested field access  
✅ Safe HTML output  

#### Supported Syntax

| Feature | Example |
|------|-------|
| Simple value | `{{Title}}` |
| Bullet list | `{{Authors}}` |
| List field | `{{Authors}}.name` |
| Table | `{{Items}}.[name;price]` |

#### Limitations

- No inline list rendering
- Limited list handling inside tables
- No advanced cell expressions
- No `.inline` suffix

---

### Version 2 — Advanced Rendering

**File:** `template_render_v2.py`

#### Additional Features

🚀 Inline list rendering via `.inline`  
🚀 Inline rendering supported everywhere  
🚀 Full expressions inside table cells  
🚀 Controlled list rendering in tables  
🚀 Advanced pre-processing pipeline  

#### Additional Syntax

| Feature | Example |
|------|-------|
| Inline list | `{{Tags}}.inline` |
| Inline field | `{{Items}}.label.inline` |
| Inline in tables | `{{Items}}.[tags.inline]` |

#### Rendering Rules

- **Outside tables**
  - Lists → bullets
  - `.inline` → `A, B`

- **Inside tables**
  - Lists → `["A","B"]`
  - `.inline` → `A, B`

---

### Version Selection

| Need | Version |
|----|-------|
| Simple documents | V1 |
| Advanced tables | V2 |
| Lightweight usage | V1 |
| Fine-grained formatting | V2 |
| Date formatting | 2.1

---

### Version 2.1 — Dates & Datetimes

**File:** `template_render_v2.1.py`

This version extends V2 with a full-featured, multilingual date and datetime
formatting engine.

#### New Features

🗓️ `.date(...)` and `.dt(...)` suffixes  
🗓️ Automatic conversion from `date`, `datetime`, and ISO strings  
🗓️ Built-in format aliases  
🗓️ Custom patterns (`YYYY`, `DD`, `MMMM`, `dddd`, etc.)  
🗓️ Language localization (`FR`, `EN`, `DE`, `ES`, `IT`, `PT`)  
🗓️ Usable everywhere (text, lists, tables)  
🗓️ List-aware date rendering  

#### Syntax

| Feature | Example |
|--------|---------|
| Short date | `{{StartDate}}.date(@short)` |
| Long date | `{{StartDate}}.date(@long)` |
| Full date | ```{{StartDate}}.date(@full`|`)` |
| ISO date | `{{StartDate}}.date(@iso)` |
| ISO datetime | `{{StartDate}}.dt(@iso_dt)` |
| Custom pattern | `{{StartDate}}.date(dddd DD MMMM YYYY|EN)` |

```md
| Full date | `{{StartDate}}.date(@full|FR)` |
| Custom pattern | `{{StartDate}}.date(dddd DD MMMM YYYY|EN)` |
```

#### Available Aliases

| Alias | Output |
|------|--------|
| `@short` | `DD/MM/YY` |
| `@medium` | `DD MMM YYYY` |
| `@long` | `DD MMMM YYYY` |
| `@full` | `dddd DD MMMM YYYY` |
| `@iso` | `YYYY-MM-DD` |
| `@iso_dt` | `YYYY-MM-DD HH:mm` |
| `@iso_dt_s` | `YYYY-MM-DD HH:mm:ss` |

Dates can also be used inside tables:

```md
{{Orders}}.[created_at.date(@medium)|Date; total|Total]
```

---
## Notes

- Each version is self-contained
- No external dependencies
- HTML output is intentionally restricted for safety

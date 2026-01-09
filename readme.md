# Dynamic Template Rendering Engine  
# Moteur de rendu de templates dynamiques

---

## 🇫🇷 Français

### Présentation

Ce dépôt contient plusieurs **versions d’un moteur de rendu de templates**
écrit en Python pour Grist.  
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
| Image | `{{Couverture}}.img(w=200;fit=cover)` |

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
| Image en tableau | `{{Items}}.[{{image}}.img(w=80)]` |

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
| Image | `{{Cover}}.img(w=200;fit=cover)` |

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
| Image in table | `{{Items}}.[{{image}}.img(w=80)]` |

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

---

## Notes

- Each version is self-contained
- No external dependencies
- HTML output is intentionally restricted for safety

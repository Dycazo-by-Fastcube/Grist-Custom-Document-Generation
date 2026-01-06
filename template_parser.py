import re

text = $Template.Template_contenu or ""

# 1) Balises tableau : {{X}}.[...]
table_re = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}\.\[(.*?)\]", re.DOTALL)

# 2) Balises simples/liste : {{X}} ou {{X}}.champ ou {{X}}.champ(sub)
simple_re = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}(?:\.([A-Za-z0-9_]+)(?:\(([^)]+)\))?)?")

# token dans spec tableau: colId ou colId(subFieldId)
tok_re = re.compile(r"^([A-Za-z0-9_]+)(?:\(([^)]+)\))?$")

def to_str(v):
  return "" if v is None else str(v)

def esc_md_cell(s):
  return (s or "").replace("|", r"\|")

def bullets(values):
  values = [to_str(v) for v in (values or []) if to_str(v) != ""]
  return "\n".join([f"- {v}" for v in values]) or ""

def is_list(v):
  if v is None or isinstance(v, (str, bytes)):
    return False
  try:
    iter(v)
    return True
  except Exception:
    return False

def resolve_value(col_id):
  v = getattr(rec, col_id, None)
  if v is not None:
    return v
  tmpl = $Template
  if tmpl:
    return getattr(tmpl, col_id, None)
  return None

def parse_img_args(arg_str):
  """
  arg_str:
  - "" / None
  - "320" -> w=320
  - "w=320;h=180;fit=cover;radius=12;shadow=...;border=..."
  IMPORTANT: split uniquement sur ';' (rgba() contient des virgules)
  """
  opts = {}
  s = (arg_str or "").strip()
  if not s:
    return opts
  if s.isdigit():
    opts["w"] = s
    return opts

  parts = [p.strip() for p in s.split(";") if p.strip()]
  for p in parts:
    if "=" in p:
      k, v = p.split("=", 1)
      opts[k.strip()] = v.strip()
    else:
      if p.isdigit():
        opts["w"] = p
  return opts

def img_html(url, arg_str):
  url = (url or "").strip()
  if not url:
    return ""

  # sécurité simple
  if not (url.startswith("http://") or url.startswith("https://")):
    return ""

  opts = parse_img_args(arg_str)

  styles = [
    "height:auto",
    "display:block",
    "max-width:100%",
  ]

  w = opts.get("w")
  h = opts.get("h")
  if w and w.isdigit():
    styles.append(f"width:{w}px")
  if h and h.isdigit():
    styles.append(f"height:{h}px")

  fit = (opts.get("fit") or "").strip().lower()
  if fit in ("cover", "contain"):
    styles.append(f"object-fit:{fit}")

  radius = opts.get("radius")
  if radius and radius.isdigit():
    styles.append(f"border-radius:{radius}px")

  border = opts.get("border")
  if border:
    styles.append(f"border:{border}")

  shadow = opts.get("shadow")
  if shadow:
    styles.append(f"box-shadow:{shadow}")

  style_attr = "; ".join(styles)
  return f'<img src="{url}" style="{style_attr}" />'

def replace_img_tags(s):
  """
  Remplace les occurrences:
    {{ColId}}.img
    {{ColId}}.img(...)
  en gérant correctement les parenthèses imbriquées (ex: rgba(...)).
  """
  out = []
  i = 0
  n = len(s)

  while i < n:
    start = s.find("{{", i)
    if start == -1:
      out.append(s[i:])
      break

    out.append(s[i:start])

    end = s.find("}}", start + 2)
    if end == -1:
      out.append(s[start:])
      break

    col_id = s[start+2:end].strip()

    j = end + 2
    # doit être suivi de ".img"
    if not s.startswith(".img", j):
      out.append(s[start:end+2])
      i = end + 2
      continue

    j += 4  # après ".img"

    # args optionnels (...)
    args = None
    if j < n and s[j] == "(":
      depth = 1
      k = j + 1
      while k < n and depth > 0:
        ch = s[k]
        if ch == "(":
          depth += 1
        elif ch == ")":
          depth -= 1
        k += 1

      if depth == 0:
        # contenu entre j+1 et k-1
        args = s[j+1:k-1]
        i = k
      else:
        # parenthèses non fermées -> on laisse tel quel
        out.append(s[start:end+2])
        i = end + 2
        continue
    else:
      i = j

    # Résolution valeur + génération HTML
    val = resolve_value(col_id)
    if is_list(val):
      out.append("")  # pas géré pour liste ici
    else:
      out.append(img_html(to_str(val), args))

  return "".join(out)

def render_table(records, spec):
  tokens = []
  for part in (spec or "").split(";"):
    for tok in part.split(","):
      tok = tok.strip()
      if tok:
        tokens.append(tok)

  if not tokens:
    return bullets(records)

  def parse_token(t):
    parts = [p.strip() for p in t.split("|", 1)]
    key = parts[0]
    explicit_label = parts[1] if len(parts) == 2 and parts[1] else None

    m = tok_re.match(key)
    if not m:
      col_id = key
      sub_id = None
    else:
      col_id = m.group(1)
      sub_id = m.group(2)

    label = explicit_label if explicit_label else col_id
    return (col_id, sub_id, label)

  headers, cols = [], []
  for t in tokens:
    col_id, sub_id, label = parse_token(t)
    headers.append(label)
    cols.append((col_id, sub_id))

  header = "| " + " | ".join(headers) + " |\n|" + "|".join(["---"] * len(headers)) + "|"

  body_lines = []
  for r in (records or []):
    row_cells = []
    for col_id, sub_id in cols:
      v = getattr(r, col_id, None)
      if sub_id:
        v = getattr(v, sub_id, None) if v else None

      cell = to_str(v)
      row_cells.append(esc_md_cell(cell) if cell != "" else "&nbsp;")

    body_lines.append("| " + " | ".join(row_cells) + " |")

  return header + "\n" + "\n".join(body_lines)

def replace_table(m):
  col_id = m.group(1)
  spec   = m.group(2)

  val = resolve_value(col_id)

  if not is_list(val):
    return to_str(val)

  return render_table(val or [], spec)

def replace_simple(m):
  col_id = m.group(1)
  field  = m.group(2)
  sub    = m.group(3)

  val = resolve_value(col_id)

  # Pas une liste -> remplacement simple
  if not is_list(val):
    return to_str(val)

  records = val or []

  # Cas A : {{Liste}} -> bullets display value
  if not field:
    return bullets(records)

  # Cas B/C : {{Liste}}.field ou {{Liste}}.field(sub)
  out = []
  for r in records:
    v = getattr(r, field, None)
    if sub:
      v = getattr(v, sub, None) if v else None
    out.append(v)

  return bullets(out)

# Ordre : images (parser) -> tableaux -> reste
text = replace_img_tags(text)
text = table_re.sub(replace_table, text)
text = simple_re.sub(replace_simple, text)

return text

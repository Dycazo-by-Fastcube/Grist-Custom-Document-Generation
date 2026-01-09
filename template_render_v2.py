import re

text = $Template.Template_contenu or ""

# 1) Table tag : {{X}}.[...]
table_re = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}\.\[(.*?)\]", re.DOTALL)

# 2) Simple/list tag  : {{X}} or {{X}}.field or {{X}}.field(sub)
# NOTE: we keep the regex for the simple use case (.img are managed differently)
simple_re = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}(?:\.([A-Za-z0-9_]+)(?:\(([^)]+)\))?)?")

# token in table spec : colId or colId(subFieldId)
tok_re = re.compile(r"^([A-Za-z0-9_]+)(?:\(([^)]+)\))?$")

def to_str(v):
  return "" if v is None else str(v)

def esc_md_cell(s):
  return (s or "").replace("|", r"\|")

def is_list(v):
  if v is None or isinstance(v, (str, bytes)):
    return False
  try:
    iter(v)
    return True
  except Exception:
    return False

# ---------- LIST FORMATTING (bullets vs inline "A, B") ----------

def list_repr(values):
  # Default display : [] and ""
  vals = [to_str(v) for v in (values or []) if to_str(v) != ""]
  return "[" + ", ".join([repr(v) for v in vals]) + "]"

def join_inline(values):
  vals = [to_str(v) for v in (values or []) if to_str(v) != ""]
  return ", ".join(vals)

def bullets(values):
  vals = [to_str(v) for v in (values or []) if to_str(v) != ""]
  return "\n".join([f"- {v}" for v in vals]) or ""

def render_list(values, mode):
  # mode: "bullets" (default) or "inline"
  return join_inline(values) if mode == "inline" else bullets(values)

def should_inline(field, sub):
  """
  Convention:

    - If you add `.inline` as the suffix, it will display as "A, B" instead of bullets.
    Examples:
    `{{Affectations_en_cours}}.inline`
    `{{Affectations_en_cours}}.date_affectation.inline`
    `{{Affectations_en_cours}}.Ressource(libelle).inline`

    Implementation Notes:
    - For `{{Liste}}.inline`: `field == "inline"`
    - For `{{Liste}}.X.inline`: the ".inline" part is not included in `simple_re`.

    Therefore, this use case is handled via preprocessing (see `replace_inline_tags()`).
  """
  return field == "inline"

# ---------- VALUE RESOLUTION ----------

def resolve_value(col_id):
  v = getattr(rec, col_id, None)
  if v is not None:
    return v
  tmpl = $Template
  if tmpl:
    return getattr(tmpl, col_id, None)
  return None

# ---------- IMAGES: {{ColId}}.img(...) -> <img ...> ----------
# Support HTML + style via options w/h/fit/radius/padding/border/shadow etc.

def parse_img_args(arg_str):
  """
  arg_str:
  - "" / None
  - "320" -> w=320
  - "w=320;h=180;fit=cover;radius=12;padding=8;shadow=...;border=..."
  IMPORTANT: split only on ';' (rgba() contains comas)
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

  padding = opts.get("padding")
  if padding:
    # accepte "12" ou "8px 12px"
    if padding.isdigit():
      styles.append(f"padding:{padding}px")
    else:
      styles.append(f"padding:{padding}")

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
  Replace occurrencies:
    {{ColId}}.img
    {{ColId}}.img(...)
  by correctly handling nested parentheses (ex: rgba(...)).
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
    if not s.startswith(".img", j):
      out.append(s[start:end+2])
      i = end + 2
      continue

    j += 4  # after ".img"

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
        args = s[j+1:k-1]
        i = k
      else:
        out.append(s[start:end+2])
        i = end + 2
        continue
    else:
      i = j

    val = resolve_value(col_id)
    if is_list(val):
      out.append("")  # not handled for lists
    else:
      out.append(img_html(to_str(val), args))

  return "".join(out)

# ---------- INLINE LIST SUFFIX: ... .inline ----------
# We add a pre-processor to support suffix ".inline" at ANY level without changing simple_re.
#
# Supported:
#   {{Liste}}.inline
#   {{Liste}}.date_affectation.inline
#   {{Liste}}.Ressource(libelle).inline
#
# Internally we rewrite:
#   {{X}}.<selector>.inline  =>  {{X}}.<selector_inline>(...)
# but instead of complicating the main regex, we directly render those patterns here.

_inline_pat = re.compile(
  r"\{\{([A-Za-z0-9_]+)\}\}"                  # base colId
  r"(?:\.([A-Za-z0-9_]+)(?:\(([^)]*)\))?)?"   # optional selector + optional (sub)
  r"\.inline"                                 # suffix
)

def replace_inline_tags(s):
  def _rep(m):
    col_id = m.group(1)
    field = m.group(2)   # may be None
    sub = m.group(3)     # may be None

    val = resolve_value(col_id)

    # if not a list, just return the scalar as-is (inline doesn't apply)
    if not is_list(val):
      return to_str(val)

    records = val or []

    # {{Liste}}.inline -> display values joined by ", "
    if not field:
      return render_list(records, "inline")

    # {{Liste}}.field.inline or {{Liste}}.field(sub).inline
    out = []
    for r in records:
      v = getattr(r, field, None)
      if sub:
        v = getattr(v, sub, None) if v else None
      out.append(v)

    return render_list(out, "inline")

  return _inline_pat.sub(_rep, s)

# ---------- TABLE RENDERING ----------

def render_table(records, spec):
  # IMPORTANT: in the table spec, use ';' as unique separator
  tokens = [t.strip() for t in (spec or "").split(";") if t.strip()]

  if not tokens:
    return bullets(records)

  def split_label(token):
    parts = [p.strip() for p in token.split("|", 1)]
    key = parts[0]
    label = parts[1] if len(parts) == 2 and parts[1] else None
    return key, label

  def default_label_from_key(key):
    # colId(sub) -> "colId"
    m = tok_re.match(key)
    if m:
      return m.group(1)
    # expression {{...}}... -> empty label (or " " to prevent empty cell)
    if key.strip().startswith("{{"):
      return ""
    return key

  def eval_cell(key, row):
    """
    Interprets a cell in the context of the record 'row' (row of the table).
    Support:
      - {{col}}.img(...)
      - {{col}} (simple)
      - colId / colId(sub)
      - suffix .inline (on a key)
    Rule asked :
      - in a table, if list AND not .inline => raw rendering ["A","B"]
    """
    k = (key or "").strip()

    # .inline (goes on any key)
    inline_mode = False
    if k.endswith(".inline"):
      inline_mode = True
      k = k[:-7].strip()

    # --- expressions type {{...}}...
    if k.startswith("{{"):
      end = k.find("}}")
      if end == -1:
        return ""

      col_id = k[2:end].strip()
      suffix = k[end+2:].strip()  # ex: .img(w=150;fit=cover) or empty

      v = getattr(row, col_id, None)

      # {{col}}.img(...) -> HTML <img ...>
      if suffix.startswith(".img"):
        # parser args with nested parenthesis 
        args = None
        j = len(".img")
        if len(suffix) > j and suffix[j] == "(":
          depth = 1
          p = j + 1
          while p < len(suffix) and depth > 0:
            ch = suffix[p]
            if ch == "(":
              depth += 1
            elif ch == ")":
              depth -= 1
            p += 1
          if depth == 0:
            args = suffix[j+1:p-1]

        if is_list(v):
          return ""
        return img_html(to_str(v), args)

      # {{col}} (or another unhandled suffix)
      if is_list(v):
        return join_inline(v) if inline_mode else list_repr(v)
      return to_str(v)

    # --- tokens type colId / colId(sub)
    m = tok_re.match(k)
    if not m:
      # fallback texte brut
      return to_str(k)

    col_id, sub_id = m.group(1), m.group(2)
    v = getattr(row, col_id, None)

    # colId(sub): v can be a unique ref or a lis of refs 
    if sub_id:
      if is_list(v):
        extracted = []
        for it in (v or []):
          extracted.append(getattr(it, sub_id, None) if it else None)
        return join_inline(extracted) if inline_mode else list_repr(extracted)
      else:
        v = getattr(v, sub_id, None) if v else None

    # v can also be a list (ex : relation col directly)
    if is_list(v):
      return join_inline(v) if inline_mode else list_repr(v)

    return to_str(v)

  # headers
  headers = []
  keys = []
  for raw in tokens:
    key, label = split_label(raw)
    headers.append(label if label is not None else default_label_from_key(key))
    keys.append(key)

  header = "| " + " | ".join([h if h != "" else "&nbsp;" for h in headers]) + " |\n|" + "|".join(["---"] * len(headers)) + "|"

  body_lines = []
  for r in (records or []):
    row_cells = []
    for key in keys:
      cell = to_str(eval_cell(key, r))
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

# ---------- DEFAULT SIMPLE/LIST REPLACEMENT ----------

def replace_simple(m):
  col_id = m.group(1)
  field  = m.group(2)
  sub    = m.group(3)

  val = resolve_value(col_id)

  # Not a list ->  simple replacement
  if not is_list(val):
    return to_str(val)

  records = val or []

  # Use case A : {{List}} -> bullets display value
  if not field:
    return bullets(records)

  # Use case - special : {{List}}.inline (captured by simple_re)
  if should_inline(field, sub):
    return render_list(records, "inline")

  # Use case B/C : {{List}}.field or {{List}}.field(sub) -> bullets
  out = []
  for r in records:
    v = getattr(r, field, None)
    if sub:
      v = getattr(v, sub, None) if v else None
    out.append(v)

  return bullets(out)

# ---------- PIPELINE ORDER ----------
# 1) images (parser)
# 2) inline suffix (parser)
# 3) table
# 4) others
text = replace_img_tags(text)
text = replace_inline_tags(text)
text = table_re.sub(replace_table, text)
text = simple_re.sub(replace_simple, text)

return text

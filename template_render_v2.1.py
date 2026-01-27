import re
import datetime

text = $Template.Template_contenu or ""

# 1) Table tag : {{X}}.[...]
table_re = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}\.\[(.*?)\]", re.DOTALL)

# 2) Simple/list tag : {{X}} or {{X}}.field or {{X}}.field(sub)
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
  vals = [to_str(v) for v in (values or []) if to_str(v) != ""]
  return "[" + ", ".join([repr(v) for v in vals]) + "]"

def join_inline(values):
  vals = [to_str(v) for v in (values or []) if to_str(v) != ""]
  return ", ".join(vals)

def bullets(values):
  vals = [to_str(v) for v in (values or []) if to_str(v) != ""]
  return "\n".join([f"- {v}" for v in vals]) or ""

def render_list(values, mode):
  return join_inline(values) if mode == "inline" else bullets(values)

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

def parse_img_args(arg_str):
  """
  arg_str:
  - "" / None
  - "320" -> w=320
  - "w=320;h=180;fit=cover;radius=12;padding=8;shadow=...;border=..."
  IMPORTANT: split only on ';' (rgba() contains commas)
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
  Replace:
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

# ---------- DATETIME ----------

def _parse_iso_datetime(s):
  """
  Parse:
  - YYYY-MM-DD
  - YYYY-MM-DD HH:MM[:SS]
  - YYYY-MM-DDTHH:MM[:SS]
  - YYYY-MM-DDTHH:MM[:SS].mmm
  Ignore timezone if present (Z / +hh:mm).
  """
  s = (s or "").strip()
  if not s:
    return None

  s = re.sub(r"(Z|[+-]\d{2}:\d{2})$", "", s)

  fmts = [
    "%Y-%m-%d",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S.%f",
  ]
  for f in fmts:
    try:
      return datetime.datetime.strptime(s, f)
    except Exception:
      pass
  return None

def _coerce_date_or_dt(v):
  """
  Retourne (date_obj, time_obj|None).
  """
  if v is None:
    return None, None

  if isinstance(v, datetime.datetime):
    return v.date(), v.time()
  if isinstance(v, datetime.date):
    return v, None

  try:
    y = v.year; m = v.month; d = v.day
    hh = getattr(v, "hour", None)
    mm = getattr(v, "minute", None)
    ss = getattr(v, "second", None)
    if hh is not None and mm is not None and ss is not None:
      return datetime.date(y, m, d), datetime.time(hh, mm, ss)
    return datetime.date(y, m, d), None
  except Exception:
    pass

  s = to_str(v).strip()
  dt = _parse_iso_datetime(s)
  if dt:
    return dt.date(), dt.time() if (dt.hour or dt.minute or dt.second or dt.microsecond) else None

  return None, None

def _norm_lang(locale):
  s = (locale or "FR").strip().replace("-", "_")
  if "_" in s:
    s = s.split("_", 1)[0]
  s = s.upper()
  if s in ("FR","EN","DE","ES","IT","PT"):
    return s
  return "FR"

_LANG = {
  "FR": {
    "months": ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"],
    "months_s": ["janv.","févr.","mars","avr.","mai","juin","juil.","août","sept.","oct.","nov.","déc."],
    "days": ["lundi","mardi","mercredi","jeudi","vendredi","samedi","dimanche"],
    "days_s": ["lun.","mar.","mer.","jeu.","ven.","sam.","dim."],
  },
  "EN": {
    "months": ["January","February","March","April","May","June","July","August","September","October","November","December"],
    "months_s": ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"],
    "days": ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"],
    "days_s": ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],
  },
  "DE": {
    "months": ["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"],
    "months_s": ["Jan.","Feb.","Mär.","Apr.","Mai","Jun.","Jul.","Aug.","Sep.","Okt.","Nov.","Dez."],
    "days": ["Montag","Dienstag","Mittwoch","Donnerstag","Freitag","Samstag","Sonntag"],
    "days_s": ["Mo.","Di.","Mi.","Do.","Fr.","Sa.","So."],
  },
  "ES": {
    "months": ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"],
    "months_s": ["ene.","feb.","mar.","abr.","may.","jun.","jul.","ago.","sep.","oct.","nov.","dic."],
    "days": ["lunes","martes","miércoles","jueves","viernes","sábado","domingo"],
    "days_s": ["lun.","mar.","mié.","jue.","vie.","sáb.","dom."],
  },
  "IT": {
    "months": ["gennaio","febbraio","marzo","aprile","maggio","giugno","luglio","agosto","settembre","ottobre","novembre","dicembre"],
    "months_s": ["gen.","feb.","mar.","apr.","mag.","giu.","lug.","ago.","set.","ott.","nov.","dic."],
    "days": ["lunedì","martedì","mercoledì","giovedì","venerdì","sabato","domenica"],
    "days_s": ["lun.","mar.","mer.","gio.","ven.","sab.","dom."],
  },
  "PT": {
    "months": ["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"],
    "months_s": ["jan.","fev.","mar.","abr.","mai.","jun.","jul.","ago.","set.","out.","nov.","dez."],
    "days": ["segunda-feira","terça-feira","quarta-feira","quinta-feira","sexta-feira","sábado","domingo"],
    "days_s": ["seg.","ter.","qua.","qui.","sex.","sáb.","dom."],
  },
}

def _split_dt_payload(payload):
  """
  payload examples:
    "@long|EN"
    "dddd DD MMMM YYYY|FR"
    "@iso_dt_s|EN"
    "YYYY-MM-DD HH:mm:ss|DE"
  Returns: (pattern, lang)
  """
  p = (payload or "").strip()
  if "|" in p:
    pat, lang = [x.strip() for x in p.split("|", 1)]
  elif "," in p:
    pat, lang = [x.strip() for x in p.split(",", 1)]
  else:
    pat, lang = p, "FR"
  if not pat:
    pat = "@medium"
  return pat, _norm_lang(lang)

def format_datetime_value(v, payload, default_lang="FR"):
  """
  payload = "<pattern or alias>|<lang>"
  Aliases:
    @short      -> DD/MM/YY
    @medium     -> DD MMM YYYY
    @long       -> DD MMMM YYYY
    @full       -> dddd DD MMMM YYYY
    @iso        -> YYYY-MM-DD
    @iso_dt     -> YYYY-MM-DD HH:mm
    @iso_dt_s   -> YYYY-MM-DD HH:mm:ss
  """
  pat, lang = _split_dt_payload(payload)
  if not lang:
    lang = _norm_lang(default_lang)

  d, t = _coerce_date_or_dt(v)
  if d is None:
    return to_str(v)

  data = _LANG.get(lang, _LANG["FR"])
  wd = d.weekday()  # 0=lundi

  YYYY = str(d.year)
  YY = YYYY[2:4]
  MM = str(d.month).zfill(2)
  DD = str(d.day).zfill(2)

  MMMM = data["months"][d.month-1]
  MMM  = data["months_s"][d.month-1]
  dddd = data["days"][wd]
  ddd  = data["days_s"][wd]

  HH = H = mm = ss = ""
  has_time = (t is not None) and (t.hour or t.minute or t.second)
  if t is not None:
    HH = str(t.hour).zfill(2)
    H  = str(t.hour)
    mm = str(t.minute).zfill(2)
    ss = str(t.second).zfill(2)

  aliases = {
    "@short":    "DD/MM/YY",
    "@medium":   "DD MMM YYYY",
    "@long":     "DD MMMM YYYY",
    "@full":     "dddd DD MMMM YYYY",
    "@iso":      "YYYY-MM-DD",
    "@iso_dt":   "YYYY-MM-DD HH:mm",
    "@iso_dt_s": "YYYY-MM-DD HH:mm:ss",
  }
  if pat in aliases:
    pat = aliases[pat]

  out = pat
  out = out.replace("dddd", dddd).replace("ddd", ddd)
  out = out.replace("MMMM", MMMM).replace("MMM", MMM)
  out = out.replace("YYYY", YYYY).replace("YY", YY).replace("MM", MM).replace("DD", DD)
  out = out.replace("HH", HH).replace("H", H).replace("mm", mm).replace("ss", ss)

  if not has_time:
    out = re.sub(r"\s{2,}", " ", out).strip()
    out = re.sub(r"[:\-\/]\s*$", "", out).strip()
    out = re.sub(r"(\s*[:]\s*)$", "", out).strip()

  return out

_date_pat = re.compile(r"\{\{([A-Za-z0-9_]+)\}\}\.(date|dt)\((.*?)\)")

def replace_date_tags(s):
  def _rep(m):
    col_id = m.group(1)
    payload = m.group(3)
    val = resolve_value(col_id)

    if is_list(val):
      return list_repr([format_datetime_value(x, payload, default_lang="FR") for x in (val or [])])

    return format_datetime_value(val, payload, default_lang="FR")
  return _date_pat.sub(_rep, s)

# ---------- INLINE LIST SUFFIX: ... .inline ----------

_inline_pat = re.compile(
  r"\{\{([A-Za-z0-9_]+)\}\}"
  r"(?:\.([A-Za-z0-9_]+)(?:\(([^)]*)\))?)?"
  r"\.inline"
)

def replace_inline_tags(s):
  def _rep(m):
    col_id = m.group(1)
    field = m.group(2)
    sub = m.group(3)

    val = resolve_value(col_id)

    if not is_list(val):
      return to_str(val)

    records = val or []

    if not field:
      return render_list(records, "inline")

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
  tokens = [t.strip() for t in (spec or "").split(";") if t.strip()]
  if not tokens:
    return bullets(records)

  def split_label(token):
    """
    Split 'key|label' ONLY if '|' is top-level (not inside (...) or quotes).
    """
    s = (token or "").strip()
    depth = 0
    in_quotes = False
    quote_char = None

    for i, ch in enumerate(s):
      if ch in ('"', "'"):
        if not in_quotes:
          in_quotes = True
          quote_char = ch
        elif quote_char == ch:
          in_quotes = False
          quote_char = None

      if not in_quotes:
        if ch == "(":
          depth += 1
        elif ch == ")":
          depth = max(0, depth - 1)

        if ch == "|" and depth == 0:
          key = s[:i].strip()
          label = s[i+1:].strip()
          return key, (label if label != "" else None)

    return s, None

  def default_label_from_key(key):
    m = tok_re.match(key)
    if m:
      return m.group(1)
    if key.strip().startswith("{{"):
      return ""
    return key

  def eval_cell(key, row):
    k = (key or "").strip()

    inline_mode = False
    if k.endswith(".inline"):
      inline_mode = True
      k = k[:-7].strip()

    date_fmt = None
    mdt = re.search(r"\.(date|dt)\((.*?)\)$", k)
    if mdt:
      date_fmt = mdt.group(2)
      k = k[:mdt.start()].strip()

    m = tok_re.match(k)
    if not m:
      return to_str(k)

    col_id, sub_id = m.group(1), m.group(2)
    v = getattr(row, col_id, None)

    if sub_id:
      if is_list(v):
        extracted = []
        for it in (v or []):
          val = getattr(it, sub_id, None) if it else None
          if date_fmt:
            val = format_datetime_value(val, date_fmt, default_lang="FR")
          extracted.append(val)
        return join_inline(extracted) if inline_mode else list_repr(extracted)
      else:
        v = getattr(v, sub_id, None) if v else None

    if date_fmt and not is_list(v):
      return format_datetime_value(v, date_fmt, default_lang="FR")

    if is_list(v):
      return join_inline(v) if inline_mode else list_repr(v)

    return to_str(v)

  headers, keys = [], []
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
  spec = m.group(2)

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

  if not is_list(val):
    return to_str(val)

  records = val or []

  if not field:
    return bullets(records)

  out = []
  for r in records:
    v = getattr(r, field, None)
    if sub:
      v = getattr(v, sub, None) if v else None
    out.append(v)

  return bullets(out)

# ---------- PIPELINE ORDER ----------
text = replace_img_tags(text)
text = replace_inline_tags(text)
text = replace_date_tags(text)
text = table_re.sub(replace_table, text)
text = simple_re.sub(replace_simple, text)

return text

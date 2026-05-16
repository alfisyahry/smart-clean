from __future__ import annotations
import ast, csv, html, json, math, re
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any

VERSION = "0.1.0"

def redact(value: str, keep: int = 4) -> str:
    return "[redacted]" if len(value) <= keep * 2 else f"{value[:keep]}...[redacted]...{value[-keep:]}"

def read_rows(path: Path) -> list[dict[str, str]]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            return [dict(row) for row in csv.DictReader(handle)]
    try:
        import polars as pl  # type: ignore
    except Exception as exc:
        raise RuntimeError("Install optional dataframe dependencies to read Excel or Parquet files.") from exc
    frame = pl.read_excel(path) if suffix in {".xlsx", ".xls"} else pl.read_parquet(path) if suffix == ".parquet" else None
    if frame is None:
        raise RuntimeError(f"Unsupported file type: {suffix}")
    return [{k: "" if v is None else str(v) for k, v in row.items()} for row in frame.to_dicts()]

def write_json(data: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def write_html(title: str, data: Any, path: Path) -> None:
    body = html.escape(json.dumps(data, indent=2, ensure_ascii=False))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>{html.escape(title)}</title><style>body{{font-family:Arial,sans-serif;margin:2rem}}pre{{background:#f6f8fa;padding:1rem;overflow:auto}}</style></head><body><h1>{html.escape(title)}</h1><pre>{body}</pre></body></html>", encoding="utf-8")

def write_csv(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); fields = sorted({k for r in rows for k in r.keys()}) or ["value"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader(); writer.writerows(rows)

def infer_columns(rows: list[dict[str, str]]) -> dict[str, str]:
    cols = sorted({k for r in rows for k in r.keys()}); out = {}
    for col in cols:
        vals = [r.get(col, "") for r in rows if r.get(col, "") != ""]; nums = 0
        for val in vals:
            try: float(val); nums += 1
            except ValueError: pass
        out[col] = "numeric" if vals and nums / len(vals) >= .8 else "text"
    return out

def numeric_values(rows: list[dict[str, str]], col: str) -> list[float]:
    vals = []
    for row in rows:
        try: vals.append(float(row.get(col, "")))
        except ValueError: pass
    return vals

def profile(rows: list[dict[str, str]]) -> dict[str, Any]:
    cols = sorted({k for r in rows for k in r.keys()}); types = infer_columns(rows)
    missing = {c: sum(1 for r in rows if r.get(c, "") in {"", "NA", "null", "None"}) for c in cols}; summary = {}
    for c in cols:
        nums = numeric_values(rows, c)
        if nums: summary[c] = {"min": min(nums), "max": max(nums), "mean": mean(nums)}
        else: summary[c] = {"top_values": Counter(r.get(c, "") for r in rows if r.get(c, "")).most_common(5)}
    return {"row_count": len(rows), "columns": cols, "column_types": types, "missing_values": missing, "summary": summary}

def data_chat(path: Path, question: str | None) -> dict[str, Any]:
    p = profile(read_rows(path)); q = (question or "summary statistics").lower()
    if "row" in q and "count" in q: res = {"operation": "row_count", "result": p["row_count"]}
    elif "column" in q: res = {"operation": "column_list", "result": p["columns"]}
    elif "missing" in q: res = {"operation": "missing_values", "result": p["missing_values"]}
    elif "top" in q:
        col = p["columns"][0] if p["columns"] else ""; res = {"operation": "top_values", "column": col, "result": p["summary"].get(col, {})}
    else: res = {"operation": "summary_statistics", "result": p["summary"]}
    res["safety"] = "Question mapped to predefined local operations only."; return res

def auto_profile(path: Path) -> dict[str, Any]:
    rows = read_rows(path); p = profile(rows); p["duplicate_rows"] = len(rows) - len({tuple(sorted(r.items())) for r in rows})
    p["insights"] = ["Review columns with high missing counts before analysis.", "Check duplicates before publishing downstream reports."]; return p

def clean_data(path: Path, output: Path | None, write: bool) -> dict[str, Any]:
    rows = read_rows(path); seen = set(); cleaned = []; actions = []
    for row in rows:
        new = {k: v.strip() for k, v in row.items()}; key = tuple(sorted(new.items()))
        if key in seen: actions.append({"type":"duplicate_row","action":"drop","reason":"Exact duplicate row detected."}); continue
        seen.add(key); cleaned.append(new)
    for col in sorted({k for r in rows for k in r.keys()}):
        miss = sum(1 for r in rows if r.get(col, "") == ""); ws = sum(1 for r in rows if r.get(col, "") != r.get(col, "").strip())
        if miss: actions.append({"type":"missing_values","column":col,"count":miss,"action":"review"})
        if ws: actions.append({"type":"whitespace","column":col,"count":ws,"action":"trim"})
    if write and output: write_csv(cleaned, output)
    return {"source_rows":len(rows),"cleaned_rows":len(cleaned),"actions":actions,"output_written":bool(write and output)}

def forge_features(path: Path, target: str | None, one_hot: bool) -> dict[str, Any]:
    rows = read_rows(path); types = infer_columns(rows); freqs = {c: Counter(r.get(c, "") for r in rows) for c,t in types.items() if t == "text"}; out=[]
    for row in rows:
        new = dict(row)
        for c,t in types.items():
            v = row.get(c, "")
            if t == "numeric":
                try: n=float(v); new[f"{c}_log1p"] = math.log1p(max(n, 0)); new[f"{c}_missing"] = 0
                except ValueError: new[f"{c}_missing"] = 1
            else: new[f"{c}_freq"] = freqs[c].get(v,0); new[f"{c}_char_count"] = len(v); new[f"{c}_word_count"] = len(v.split())
        out.append(new)
    gen = sorted({k for r in out for k in r.keys()} - {k for r in rows for k in r.keys()})
    return {"row_count":len(rows),"generated_features":gen,"target":target,"warnings":["Validate target-based features on a held-out split to reduce leakage risk."] if target else [],"rows":out[:10]}

def iter_files(path: Path, suffixes: tuple[str,...] | None = None) -> list[Path]:
    if path.is_file(): return [path]
    return [p for p in path.rglob("*") if p.is_file() and ".git" not in p.parts and (suffixes is None or p.suffix.lower() in suffixes)]

def secret_scan(path: Path) -> dict[str, Any]:
    pats = {"private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "token": re.compile(r"(?i)(token|secret|api[_-]?key|access[_-]?key)\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{16,})"), "database_url": re.compile(r"(?i)(postgres|mysql|mongodb)://[^\s'\"]+")}; findings=[]
    for f in iter_files(path):
        txt = f.read_text(encoding="utf-8", errors="ignore")
        for name, pat in pats.items():
            for m in pat.finditer(txt): findings.append({"file":str(f),"line":txt.count("\n",0,m.start())+1,"type":name,"risk":"Critical" if name == "private_key" else "High","value":redact(m.group(0)),"remediation":"Rotate the exposed value and load replacements from protected runtime configuration."})
    return {"finding_count":len(findings),"findings":findings,"safety":"Values are redacted and no network submission is performed."}

def phish_analyze(value: str) -> dict[str, Any]:
    p=Path(value); text = p.read_text(encoding="utf-8", errors="ignore") if p.exists() else value; indicators=[]
    for url in re.findall(r"https?://[^\s<>'\"]+", text):
        if len(url)>120: indicators.append({"type":"long_url","evidence":redact(url,12),"risk":"Medium"})
        if "xn--" in url: indicators.append({"type":"punycode","evidence":redact(url,12),"risk":"High"})
        if re.search(r"(?i)(login|verify|secure).*(paypal|microsoft|google|bank)", url): indicators.append({"type":"brand_impersonation_hint","evidence":redact(url,12),"risk":"Medium"})
    urgent = re.findall(r"(?i)\b(urgent|verify now|password expires|account locked|immediate action)\b", text)
    if urgent: indicators.append({"type":"urgent_language","count":len(urgent),"risk":"Low"})
    score = min(100, sum({"Low":10,"Medium":25,"High":40}.get(i["risk"],10) for i in indicators)); return {"risk_score":score,"indicators":indicators,"mode":"offline","safety":"Remote URLs are not fetched by default."}

def luhn(value: str) -> bool:
    d=[int(c) for c in value if c.isdigit()]; total=0; parity=len(d)%2
    if len(d)<13: return False
    for i,n in enumerate(d):
        if i%2==parity: n=n*2-9 if n*2>9 else n*2
        total += n
    return total%10==0

def privacy_scan(path: Path, mask_output: Path | None) -> dict[str, Any]:
    pats={"email":re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),"phone":re.compile(r"(?<!\d)(?:\+62|62|0)8\d{8,12}(?!\d)"),"nik_like":re.compile(r"(?<!\d)\d{16}(?!\d)"),"config_secret":re.compile(r"(?i)(api[_-]?key|token|secret)\s*[:=]\s*['\"]?([A-Za-z0-9_\-]{12,})")}; findings=[]; masked=[]
    for f in iter_files(path, ('.txt','.csv','.json','.env','.md')):
        txt=f.read_text(encoding='utf-8', errors='ignore'); out=txt
        for name,pat in pats.items():
            for m in pat.finditer(txt): findings.append({"file":str(f),"line":txt.count('\n',0,m.start())+1,"type":name,"value":redact(m.group(0)),"recommendation":"Mask or remove this value before sharing the file."}); out=out.replace(m.group(0), redact(m.group(0)))
        for cc in re.findall(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)", txt):
            compact=re.sub(r"\D","",cc)
            if luhn(compact): findings.append({"file":str(f),"type":"credit_card_like","value":redact(compact),"recommendation":"Mask payment-like identifiers."}); out=out.replace(cc, redact(compact))
        if mask_output and out != txt:
            target=mask_output/f.name; target.parent.mkdir(parents=True, exist_ok=True); target.write_text(out, encoding='utf-8'); masked.append(str(target))
    return {"finding_count":len(findings),"findings":findings,"masked_files":masked,"summary":"Report redacts detected values."}

def python_audit(path: Path) -> dict[str, Any]:
    findings=[]
    for f in iter_files(path, ('.py',)):
        try: tree=ast.parse(f.read_text(encoding='utf-8', errors='ignore'))
        except SyntaxError as e: findings.append({"file":str(f),"line":e.lineno,"rule":"syntax_error","risk":"Low","message":"File could not be parsed."}); continue
        for n in ast.walk(tree):
            line=getattr(n,'lineno',0)
            if isinstance(n, ast.Call):
                func=n.func; name=func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ''
                if name in {'eval','exec'}: findings.append({"file":str(f),"line":line,"rule":f"unsafe_{name}","risk":"High","message":f"Avoid {name}; use constrained parsing."})
                if name in {'run','Popen','call'}:
                    for kw in n.keywords:
                        if kw.arg == 'shell' and isinstance(kw.value, ast.Constant) and kw.value.value is True: findings.append({"file":str(f),"line":line,"rule":"subprocess_shell_true","risk":"High","message":"Pass argument lists and keep shell disabled."})
    return {"finding_count":len(findings),"findings":findings,"safety":"The auditor reports examples only and does not modify code."}

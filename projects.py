"""A portable project document. Operations produce new documents, never change live drafts."""
import json
import re
from uuid import uuid4
from calculation_data import validate

SCHEMA = "engineering-calculators/project/1"
KINDS = ("coil_cg", "tube_load", "shipping_frame")
MAX_BYTES = 25_000_000
MAX_NAME = 100


def clean_name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Enter a name.")
    name = value.strip()
    if len(name) > MAX_NAME or not name.isprintable():
        raise ValueError("Use a single line of up to 100 printable characters.")
    return name


def new_project(name):
    return dict(schema=SCHEMA, name=clean_name(name), calculations=[])


def get_record(project, ident):
    for row in project["calculations"]:
        if row["id"] == ident:
            return row
    raise ValueError("This calculation is no longer in the project.")


def suggest_copy(project, record):
    names = {r["name"].casefold() for r in project["calculations"] if r["kind"]==record["kind"]}
    i = 1
    while True:
        suffix = " (copy)" if i==1 else f" (copy {i})"
        name = record["name"][:MAX_NAME-len(suffix)].rstrip()+suffix
        if name.casefold() not in names:
            return name
        i += 1


def put(project, kind, name, data, ident=None):
    """Return (new project, saved ID). No implicit overwrite based on a filename."""
    name = clean_name(name)
    if kind not in KINDS:
        raise ValueError("Unknown calculation type.")
    if ident is not None and get_record(project, ident)["kind"] != kind:
        raise ValueError("A calculation cannot change calculator type.")
    if any(r["kind"]==kind and r["id"]!=ident and r["name"].casefold()==name.casefold()
           for r in project["calculations"]):
        raise ValueError("That name is already used in this calculator. Choose a different name.")
    record = dict(id=ident or uuid4().hex, name=name, kind=kind, inputs=validate(kind, data))
    rows = [record if r["id"]==ident else r for r in project["calculations"]]
    if ident is None:
        rows.append(record)
    updated = dict(project, calculations=rows)
    encode(updated)  # a project must remain downloadable after any change
    return updated, record["id"]


def delete(project, ident):
    get_record(project, ident)
    return dict(project, calculations=[r for r in project["calculations"] if r["id"]!=ident])


def encode(project):
    raw = json.dumps(project, ensure_ascii=False, allow_nan=False, separators=(",",":")).encode("utf-8")
    if len(raw)>MAX_BYTES:
        raise ValueError("This project exceeds 25 MB. Save large designs in separate projects.")
    return raw


def filename(project):
    stem = re.sub(r'[<>:"/\\|?*]', "_", project["name"]).strip(" .")
    return (stem or "Assembly")+".project.json"


def _unique(pairs):
    result = {}
    for k,v in pairs:
        if k in result:
            raise ValueError("The project contains duplicate JSON fields.")
        result[k]=v
    return result


def _bad_number(value):
    raise ValueError("The project contains an invalid number.")


def decode(raw):
    """Validate every calculation before making any change to the session."""
    if not raw or len(raw)>MAX_BYTES:
        raise ValueError("Select a non-empty project file up to 25 MB.")
    try:
        src=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_unique,parse_constant=_bad_number)
        if not isinstance(src,dict) or src.get('schema')!=SCHEMA:
            if isinstance(src,dict) and src.get('schema')=='frame-load-analyzer/1':
                raise ValueError("This is a single frame design. Create a project and open Shipping Frame Load Analyzer, then upload it under Saved designs.")
            raise ValueError("Choose an Engineering Calculators project file created by Download project.")
        if set(src)!={"schema","name","calculations"} or not isinstance(src["calculations"],list):
            raise ValueError("Invalid project structure.")
        project=new_project(src["name"])
        ids=set()
        names=set()
        for i,r in enumerate(src["calculations"],1):
            if not isinstance(r,dict) or set(r)!={"id","name","kind","inputs"}:
                raise ValueError(f"Calculation {i} has missing or unexpected fields.")
            name,kind,ident=clean_name(r["name"]),r["kind"],r["id"]
            if kind not in KINDS or not isinstance(ident,str) or not re.fullmatch(r"[a-f0-9]{32}",ident):
                raise ValueError(f"Calculation {i} has an invalid type or ID.")
            if ident in ids or (kind,name.casefold()) in names:
                raise ValueError("Two calculations share an ID or a name within the same calculator.")
            ids.add(ident)
            names.add((kind,name.casefold()))
            try:
                inputs=validate(kind,r["inputs"])
            except ValueError as exc:
                raise ValueError(f"Calculation {i} cannot be opened. {exc}") from exc
            project["calculations"].append(dict(id=ident,kind=kind,name=name,inputs=inputs))
        encode(project)
        return project
    except (UnicodeError,json.JSONDecodeError,ArithmeticError,RecursionError,TypeError,KeyError,IndexError,AttributeError) as exc:
        raise ValueError("The project file is malformed. Choose an intact downloaded copy.") from exc

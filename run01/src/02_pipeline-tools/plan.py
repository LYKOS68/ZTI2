"""plan.py - Zulaessige naechste Aufgaben aus projects.csv berechnen.

Leitgedanke: keine Modelle erfinden. Die funktionierende Technik ist die
topologische Readiness-Rechnung ueber einen Abhaengigkeits-DAG. Hier nur
herausgeloest auf genau diese CSV.

Aufruf:  python plan.py [pfad-zur-csv]
"""

import csv
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeline import lies_text  # B1-Kern, eine Quelle (REMOVE: Dublette beseitigt)

# --- Status: vorerst fest verdrahtet (keine Persistenz, s. Schritt-Definition) ---
# Werte: OFFEN | LAEUFT | FERTIG. Nicht genannte IDs gelten als OFFEN.
STATUS = {
    "P1": "FERTIG",
}

WURZEL_MARKER = "Start"
ERWARTETE_SPALTEN = {"ID", "Aufgabe", "Abhängigkeit"}


def parse_deps(feld):
    """'P1.3/P1.4' -> ['P1.3','P1.4'];  'Start' -> []."""
    teile = [t.strip() for t in feld.split("/") if t.strip()]
    return [t for t in teile if t != WURZEL_MARKER]


def parse_zeilen(text):
    """B2. Text -> Liste[dict]. Leer-/Trennzeilen raus. ValueError bei fehlendem Kopf oder keinen Datenzeilen."""
    leser = csv.DictReader(io.StringIO(text))
    vorhanden = set(leser.fieldnames or [])
    fehlend = ERWARTETE_SPALTEN - vorhanden
    if fehlend:
        raise ValueError(
            f"CSV-Kopf unvollstaendig, fehlt: {', '.join(sorted(fehlend))}. Gefunden: {leser.fieldnames}"
        )
    zeilen = []
    for roh in leser:
        wid = (roh.get("ID") or "").strip()
        if not wid:  # Trennzeile in der CSV
            continue
        zeilen.append({
            "id": wid,
            "aufgabe": (roh.get("Aufgabe") or "").strip(),
            "deps": parse_deps(roh.get("Abhängigkeit") or ""),
        })
    if not zeilen:
        raise ValueError("keine Aufgaben gelesen - CSV leer oder Format falsch")
    return zeilen


def lade_zeilen(pfad):
    """Integration B1 -> B2."""
    return parse_zeilen(lies_text(pfad))


def pruefe_graph(zeilen):
    """-> Liste von Problemtexten (leer = ok)."""
    probleme = []
    ids = {z["id"] for z in zeilen}
    dep_map = {z["id"]: z["deps"] for z in zeilen}

    # 1. Jede Abhaengigkeit muss eine echte ID sein
    for z in zeilen:
        for d in z["deps"]:
            if d not in ids:
                probleme.append(f"{z['id']}: Abhaengigkeit '{d}' existiert nicht")

    # 2. Zyklen (DFS-Faerbung: WEISS=0, GRAU=1, SCHWARZ=2)
    farbe = {i: 0 for i in ids}

    def besuch(knoten, pfad):
        farbe[knoten] = 1
        for d in dep_map.get(knoten, []):
            if d not in farbe:
                continue  # fehlende ID schon oben gemeldet
            if farbe[d] == 1:
                probleme.append("Zyklus: " + " -> ".join(pfad + [knoten, d]))
            elif farbe[d] == 0:
                besuch(d, pfad + [knoten])
        farbe[knoten] = 2

    for i in sorted(ids):
        if farbe[i] == 0:
            besuch(i, [])
    return probleme


def warnungen(zeilen):
    """Nicht-blockierende Hinweise auf mehrdeutige Abhaengigkeiten."""
    ids = {z["id"] for z in zeilen}
    hat_kinder = {i for i in ids if any(j.startswith(i + ".") for j in ids)}
    hinweise = []
    for z in zeilen:
        for d in z["deps"]:
            if d in hat_kinder and not z["id"].startswith(d + "."):
                hinweise.append(
                    f"{z['id']} haengt an '{d}', das Unteraufgaben hat - gemeint ist die Task '{d}', "
                    f"nicht der ganze Teilbaum {d}.x"
                )
    return hinweise


def status_von(wid):
    return STATUS.get(wid, "OFFEN")


def ready_und_blockiert(zeilen):
    """-> (ready: Liste[dict], blockiert: Liste[(dict, [fehlende_deps])]). Reihenfolge = CSV-Reihenfolge."""
    ready, blockiert = [], []
    for z in zeilen:
        if status_von(z["id"]) != "OFFEN":
            continue
        fehlend = [d for d in z["deps"] if status_von(d) != "FERTIG"]
        (blockiert.append((z, fehlend)) if fehlend else ready.append(z))
    return ready, blockiert


def main():
    pfad = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("projects.csv")

    print(f"[1/4] Lese {pfad}")
    try:
        zeilen = lade_zeilen(pfad)
    except (ValueError, OSError) as e:
        print(f"      FEHLER: {e}")
        sys.exit(1)
    print(f"      {len(zeilen)} Aufgaben geladen")

    print("[2/4] Pruefe Abhaengigkeits-Graph")
    probleme = pruefe_graph(zeilen)
    if probleme:
        for p in probleme:
            print(f"      FEHLER: {p}")
        print("      -> Graph kaputt, keine Berechnung.")
        sys.exit(2)
    print("      ok: alle Abhaengigkeiten aufloesbar, keine Zyklen")
    for h in warnungen(zeilen):
        print(f"      HINWEIS: {h}")

    print("[3/4] Status (fest verdrahtet, alle nicht genannten = OFFEN):")
    for wid, st in sorted(STATUS.items()):
        print(f"      {wid} = {st}")

    print("[4/4] Berechne zulaessige naechste Aufgaben")
    ready, blockiert = ready_und_blockiert(zeilen)

    print()
    print(f"ZULAESSIG ({len(ready)}):")
    for z in ready:
        print(f"  {z['id']:6}  {z['aufgabe']}")
    print()
    print(f"BLOCKIERT ({len(blockiert)}):")
    for z, fehlend in blockiert:
        print(f"  {z['id']:6}  <- wartet auf {', '.join(fehlend)}")


if __name__ == "__main__":
    main()

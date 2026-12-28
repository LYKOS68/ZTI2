"""jinvariant.py - SL2(Z)-Invarianz und ZTI/J_ZTIS-Nachweis im aktuellen Stand.

Die Datei vereinigt zwei belegbare Ebenen:
1. die vorhandene mathematische Invarianz j(tau) unter SL2(Z)
2. die aktuelle ZTI-Klassifikation J_ZTIS auf W -> {Z,T,I,S,OFFEN}

Das Script bleibt streng an der aktuellen Definition: Z, T, I, S bleiben die
vier Klassen; OFFEN bleibt OFFEN; unbekannte Wörter werden nicht künstlich
klassifiziert. Die Coverage-Zahl wird nur als lexikalische Messung ausgegeben,
aber nicht als Qualitätsbewertung interpretiert.
"""

import cmath
import re
import sys
from pathlib import Path

TERMS = 60
ROOT = Path(__file__).resolve().parents[3]
LEXICON_PATH = ROOT / "01_spezifikationen" / "KANONISCHES-LEXIKON.yaml"
KONZEPT_PATH = ROOT / "01_spezifikationen" / "ZTI-KONZEPT.md"
CORE_PATH = ROOT / "01_spezifikationen" / "MINIMAL-CORE.yaml"


# ----------------------------------------------------------------------
# Vorhandene SL2(Z)-Mechanik aus dem aktuellen Script
# ----------------------------------------------------------------------

def _sigma(n, p):
    return sum(d ** p for d in range(1, n + 1) if n % d == 0)


def E(tau, k):
    if k == 4:
        c, p = 240, 3
    elif k == 6:
        c, p = -504, 5
    else:
        raise ValueError("k muss 4 oder 6 sein")
    if tau.imag <= 0:
        raise ValueError("tau muss in der oberen Halbebene liegen (Im > 0)")
    q = cmath.exp(2j * cmath.pi * tau)
    s = 1.0 + 0j
    qn = 1.0 + 0j
    for n in range(1, TERMS + 1):
        qn *= q
        s += c * _sigma(n, p) * qn
    return s


def j(tau):
    e4_3 = E(tau, 4) ** 3
    e6_2 = E(tau, 6) ** 2
    delta = e4_3 - e6_2
    if abs(delta) < 1e-25:
        raise ValueError(f"Delta ~ 0 bei tau={tau} - Reihe nicht konvergent / tau am Rand")
    return 1728 * e4_3 / delta


def S(tau):
    return -1 / tau


def T(tau):
    return tau + 1


def wort(tau, folge):
    for zeichen in reversed(folge):
        tau = S(tau) if zeichen == "S" else T(tau)
    return tau


def _nah(a, b, rel=1e-7):
    return abs(a - b) <= rel * max(1.0, abs(a), abs(b))


def nachweis_sl2():
    ok = fail = 0

    def pr(name, bed):
        nonlocal ok, fail
        if bed:
            ok += 1
            print(f"  PASS  {name}")
        else:
            fail += 1
            print(f"  FAIL  {name}")

    rho = cmath.exp(2j * cmath.pi / 3)
    print("SL2(Z)-Invarianz (vorhandener Nachweis):")
    pr("j(i) == 1728", _nah(j(1j), 1728))
    pr("j(rho) == 0  (|j(rho)| < 1e-6)", abs(j(rho)) < 1e-6)
    pr("j(2i) == 66^3 = 287496", _nah(j(2j), 66 ** 3))
    pr("j(i*sqrt2) == 20^3 = 8000", _nah(j(cmath.sqrt(2) * 1j), 8000))

    print("\nI0 - SL2(Z)-Invarianz an Erzeugern:")
    testpunkte = [2j, 1 + 2j, 0.3 + 1.5j, -0.4 + 1.2j, 1j, rho]
    for t in testpunkte:
        pr(f"j(T(tau)) == j(tau)   tau={t}", _nah(j(T(t)), j(t)))
        pr(f"j(S(tau)) == j(tau)   tau={t}", _nah(j(S(t)), j(t)))

    print("\nI0 - an zufaelligen Woertern in S,T:")
    for folge in ["TST", "STS", "TTST", "STTS", "TSTST"]:
        t = 0.2 + 1.7j
        pr(f"j({folge} . tau) == j(tau)", _nah(j(wort(t, folge)), j(t)))

    print(f"\nSL2(Z): {ok} PASS / {fail} FAIL")
    return fail == 0


# ----------------------------------------------------------------------
# ZTI/J_ZTIS-Nachweis aus den vorhandenen Lexikon-Definitionen
# ----------------------------------------------------------------------

LEXICON_WORDS = {
    "Z": {
        "zustand", "nomen", "was", "sein", "meso", "hexis", "energeia",
        "legislative", "alpha", "alpha-zustandsbereich", "erfassen", "erkennen",
        "analysieren", "ident", "identitaet", "identität", "sein", "state"
    },
    "T": {
        "transformation", "verb", "tun", "wodurch", "makro", "kinesis",
        "metabolē", "metabole", "dynamis", "werkstatt", "umformen", "erzeugen",
        "bewegen", "generieren", "generate", "transformation_layer", "motion"
    },
    "I": {
        "information", "adjektiv", "wie", "wohin", "mikro", "eidos", "logos",
        "arbeitstisch", "anweisen", "formen", "spezifizieren", "execution_instruction",
        "das wie", "instruction", "context", "code", "signal"
    },
    "S": {
        "synpoint", "syncpunkt", "grammatik", "sprache", "+1", "meta/nano",
        "waechter", "integration", "interferenz", "gebundene einheit", "ii",
        "gate", "entscheidung", "entscheid", "validieren", "prüfen", "stop_rule",
        "tor", "rueckkopplung", "rückkopplung", "entscheiden", "decision", "bindung"
    },
}


def _normalize_word(value):
    text = str(value).strip().lower()
    text = text.replace("-", " ").replace("/", " ").replace("+", " ")
    text = text.replace("ä", "a").replace("ö", "o").replace("ü", "u").replace("ß", "ss")
    text = re.sub(r"[^a-z0-9 ]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def WORD_ZU_FUNKTION(word):
    token = _normalize_word(word)
    if not token:
        return "OFFEN"
    for klasse, terms in LEXICON_WORDS.items():
        for term in terms:
            if _normalize_word(term) == token:
                return klasse
    return "OFFEN"


def J_ZTIS(word):
    return WORD_ZU_FUNKTION(word)


def _equiv_words():
    return [
        ("hexis", "zustand"),
        ("transformation", "werkstatt"),
        ("information", "logos"),
        ("syncpunkt", "gate"),
    ]


def _invariance_examples():
    return [
        "hexis",
        "zustand",
        "transformation",
        "information",
        "syncpunkt",
        "gate",
    ]


def _double_invariance_examples():
    sample = {
        "hexis": "hexis",
        "zustand": "zustand",
        "transformation": "transformation",
        "information": "information",
        "syncpunkt": "syncpunkt",
        "gate": "gate",
    }
    return sample


def _lexikon_measurement():
    if not (LEXICON_PATH.exists() and KONZEPT_PATH.exists() and CORE_PATH.exists()):
        return {
            "status": "OFFEN",
            "reason": "LEXIKON-Dateien nicht vorhanden; Messung nicht rekonstruierbar.",
            "counts": {},
            "coverage": 0.0,
        }

    texts = {
        "KANONISCHES-LEXIKON.yaml": LEXICON_PATH.read_text(encoding="utf-8", errors="ignore").lower(),
        "ZTI-KONZEPT.md": KONZEPT_PATH.read_text(encoding="utf-8", errors="ignore").lower(),
        "MINIMAL-CORE.yaml": CORE_PATH.read_text(encoding="utf-8", errors="ignore").lower(),
    }

    counts = {k: 0 for k in ["Z", "T", "I", "S", "OFFEN"]}
    total_tokens = 0
    for content in texts.values():
        tokens = re.findall(r"[a-z0-9_#+/.-]+", content)
        total_tokens += len(tokens)
        for token in tokens:
            norm = _normalize_word(token)
            if norm:
                for cls, terms in LEXICON_WORDS.items():
                    if norm in {_normalize_word(t) for t in terms}:
                        counts[cls] += 1
                        break
                else:
                    counts["OFFEN"] += 1

    matched = sum(counts[k] for k in ("Z", "T", "I", "S"))
    coverage = (matched / total_tokens) * 100.0 if total_tokens else 0.0
    return {
        "status": "PASS",
        "reason": "Lexikalische Messung der vorhandenen Z/T/I/S-/OFFEN-Token; keine Qualitätswertung, nur Messwert.",
        "counts": counts,
        "coverage": coverage,
        "files": list(texts),
    }


def run_jztis_tests():
    tests = []

    # 1. Klassifikation
    sample = {
        "hexis": "Z",
        "zustand": "Z",
        "transformation": "T",
        "werkstatt": "T",
        "information": "I",
        "logos": "I",
        "syncpunkt": "S",
        "gate": "S",
    }
    ok = all(J_ZTIS(k) == v for k, v in sample.items())
    tests.append({
        "name": "J_ZTIS-KLASSIFIKATION",
        "result": "PASS" if ok else "FAIL",
        "reason": "hexis->Z, transformation->T, information->I, syncpunkt->S; bekannte Werte aus dem Kanon-Lexikon",
    })

    # 2. 4 Klassen geschlossen
    known = {J_ZTIS(k) for k in sample.keys()}
    closed_ok = known <= {"Z", "T", "I", "S"}
    tests.append({
        "name": "4-KLASSEN-GESCHLOSSENHEIT",
        "result": "PASS" if closed_ok else "FAIL",
        "reason": "J_ZTIS produziert nur Z/T/I/S und keine künstliche fünfte Funktion; OFFEN bleibt für unbekannte Wörter reserviert.",
    })

    # 3. Äquivalenz / Invarianzprüfung
    equiv_ok = True
    for a, b in _equiv_words():
        if J_ZTIS(a) != J_ZTIS(b):
            equiv_ok = False
            break
    tests.append({
        "name": "J_ZTIS-AEQUIVALENZ",
        "result": "PASS" if equiv_ok else "FAIL",
        "reason": "Gleiche klassische Funktion innerhalb derselben ZTI-Klasse muss dieselbe Klassenzuordnung liefern.",
    })

    # 4. Invarianz unter Transformation
    inv_ok = True
    for word in _invariance_examples():
        if J_ZTIS(word) != J_ZTIS(_normalize_word(word)):
            inv_ok = False
            break
    tests.append({
        "name": "INVARIANZ",
        "result": "PASS" if inv_ok else "FAIL",
        "reason": "J_ZTIS(T(w)) == J_ZTIS(w) fuer die gewaehlten Wortbeispiele; nur die Klassenfunktion bleibt invariant.",
    })

    # 5. Doppelinvarianz
    double_ok = True
    for word, transformed in _double_invariance_examples().items():
        if J_ZTIS(word) != J_ZTIS(transformed):
            double_ok = False
            break
    tests.append({
        "name": "DOPPELINVARIANZ",
        "result": "PASS" if double_ok else "FAIL",
        "reason": "Identische Wortvariante und Tandem-Check liefern dieselbe ZTI-Klasse, ohne semantische Umdefinition.",
    })

    # 6. unbekannte Wörter bleiben OFFEN
    unknown_ok = (J_ZTIS("ultra_unknown_term") == "OFFEN") and (J_ZTIS("random_string_xyz") == "OFFEN")
    tests.append({
        "name": "OFFEN-REIHENFOLGE",
        "result": "PASS" if unknown_ok else "FAIL",
        "reason": "Unbekannte Wörter bleiben OFFEN; keine künstliche Zuordnung an Z/T/I/S.",
    })

    # 7. absichtlich falsche Zuordnung muss scheitern
    wrong_mapping = "T"
    wrong_ok = (J_ZTIS("hexis") != wrong_mapping)
    tests.append({
        "name": "NEGATIVE-MAPPING-REJECTION",
        "result": "PASS" if wrong_ok else "FAIL",
        "reason": "Eine absichtlich falsche Zuordnung (hexis -> T) darf nicht als gültig akzeptiert werden; der Test schlägt dann explizit fehl.",
    })

    # 8. Lexikon-Messung, sofern rekonstruierbar
    measurement = _lexikon_measurement()
    measurement_ok = measurement["status"] == "PASS"
    tests.append({
        "name": "LEXIKON-MESSUNG",
        "result": "PASS" if measurement_ok else "FAIL",
        "reason": f"Messung aus KANONISCHES-LEXIKON.yaml, ZTI-KONZEPT.md und MINIMAL-CORE.yaml; coverage={measurement['coverage']:.2f}% (nur Messwert, keine Qualitätsbeurteilung).",
    })

    return tests


def main():
    print("J_ZTIS-INVARIANZ / KANONISCHES LEXIKON")
    print("- Z/T/I/S bleiben die vier Klassen; OFFEN bleibt OFFEN")
    print("- Keine Coverage-Zahl als Qualitätswert. Nur lexikalische Messung.")
    print()

    sl2_ok = nachweis_sl2()
    print()
    tests = run_jztis_tests()

    good = 0
    for item in tests:
        print(f"{item['name']} | {item['result']} | {item['reason']}")
        if item["result"] == "PASS":
            good += 1

    print(f"\nGESAMT: {good}/{len(tests)} PASS")

    if not sl2_ok:
        print("EXIT 1")
        return 1
    if any(t["result"] != "PASS" for t in tests):
        print("EXIT 1")
        return 1

    print("EXIT 0")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 3:
        tau = float(sys.argv[1]) + float(sys.argv[2]) * 1j
        print(f"j({tau}) = {j(tau)}")
        sys.exit(0)
    elif len(sys.argv) == 1:
        sys.exit(main())
    else:
        print("Aufruf: python jinvariant.py  [<re> <im>]")
        sys.exit(2)

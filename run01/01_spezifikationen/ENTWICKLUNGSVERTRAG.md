# ZTI-Entwicklungsvertrag

Status: verbindliche Arbeitsregel für neue und geänderte ZTI-Bausteine.

## Kleinster Arbeitszyklus

Jeder Baustein wird in dieser Reihenfolge gebaut:

```text
zentraler Zustand
→ kleinste eindeutige Funktion
→ direkte Zuordnung
→ echte Ausführung
→ sichtbares Ergebnis
→ gegen die Invariante prüfen
→ Stand einfrieren
→ erst dann die nächste Funktion
```

„Architektur“ ist dabei keine Vorab-Struktur. Sie entsteht nur aus einem ausgeführten
Ablauf und einem nachgewiesenen Bedarf.

## Schritt-Definition

Vor jedem Bauschritt werden schriftlich festgelegt:

1. Ziel
2. Mindestkriterien
3. Qualitätskriterien
4. erlaubte Mittel
5. erwartetes Ergebnis
6. Prüfverfahren
7. Fehlerbedingungen
8. Verbote

Ohne diese acht Punkte wird kein neuer Baustein begonnen.

## Funktion vor Struktur

Eine Funktion ist erst eindeutig, wenn ihre sechs Grenzen benannt sind:

- Aufgabe
- Eingabe
- gelesener und geschriebener Zustand
- Wirkung
- Abhängigkeiten
- Prüfung

Ein neues Modul oder eine neue Abstraktion braucht zusätzlich einen konkreten Auslöser:

```text
BAUSTEIN: <name> | AUSLÖSER: a/b/c | BELEG: <Zahl oder Datei:Zeile> |
INVARIANTE: <boolesches Prädikat>
```

## Entwicklungsstände

| Stand | Bedeutung |
|---|---|
| **ENTWURF** | beschrieben, aber nicht ausgeführt |
| **AUSGEFÜHRT** | mindestens einmal mit echter Eingabe gelaufen |
| **BEWIESEN** | Schnittstelle, Fehlerfälle und Invariante geprüft |
| **EINGEFROREN** | Stand und Beweisartefakte sind Referenz; Änderungen nur mit Auslöser und Regression |

„Fertig“ bedeutet mindestens **BEWIESEN**, nicht nur beschrieben.

## Sichtbares Ergebnis

Jeder ausführbare Schritt muss mindestens eines erzeugen:

- Exit-Code und sichtbare Meldung,
- messbaren Zustand vorher/nachher,
- Hash/Readback,
- oder ein JSON-Beweisprotokoll.

Behauptungen ohne ausgeführten Prüfpfad gelten als ENTWURF.

## Verhältnis zu ZTIS

Die Methode ist selbst eine ZTIS-Instanz:

- **Z:** zentraler Ist-Zustand,
- **T:** kleinste Änderung,
- **I:** sichtbares Prüfresultat,
- **S:** Invariante, Freigabe oder Rückkopplung.

Keine zusätzliche Säule wird aus der Methode abgeleitet.

"""stange.py - Lemma: x-y ist vollstaendige Invariante unter simultaner Translation.

Dies ist ein SATZ, kein getestetes Verhalten. Der Lauf unten ist Tippfehlerschutz,
kein Beleg fuer die Invarianz (die folgt aus der Definition).

Bezug zur Engine: die Engine benutzt NICHT diese Operation. x-y = const ist der
Fehlermodus (Kontext waechst mit der Bibliothek). Die Engine-Invariante ist
y <= K_MAX; die Folge daraus ist x-y -> unendlich (= die Ersparnis).
"""


def T(pair, z):
    """Erlaubte Operation: beide Enden um z verschieben."""
    x, y = pair
    return (x + z, y + z)


def I(pair):
    """Invariante: gerichtete Laenge."""
    x, y = pair
    return x - y


def nachweis(p0, zs):
    print(f"Start: {p0}, I = {I(p0)}  (= Laenge der Stange)")
    p = p0
    for z in zs:
        p_next = T(p, z)
        x, y = p
        xp, yp = p_next
        assert xp - yp == (x + z) - (y + z) == x - y
        assert I(p_next) == I(p)
        print(f"  +{z}: {p} -> {p_next}, I: {I(p)} -> {I(p_next)}  ok")
        p = p_next
    return p


if __name__ == "__main__":
    end = nachweis((2.0, 5.0), [10, -4, 100])
    print(f"Ende: {end}, I konstant = {I(end)}")

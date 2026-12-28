import sys

# --- Die reine Index-Dispatch-Mechanik (MyOS main.c/message.h-Stil) ---
# handler_table[MSG_COUNT] mit Bounds+Praesenz-Gate vor Aufruf, DISPATCH-Makro:
#   if ((msg).type < MSG_COUNT && (table)[(msg).type]) (table)[(msg).type](...)
# Kein Switch, keine lineare Suche - Index adressiert die Funktion direkt.
class DispatchTable:
    def __init__(self, size):
        self._table = [None] * size
        self._size = size

    def register(self, index, handler):
        if not (0 <= index < self._size):
            raise ValueError(f"Index {index} ausserhalb des Dispatch-Raums (0..{self._size - 1})")
        self._table[index] = handler

    def dispatch(self, index, *args):
        """S-Gate: Bounds- und Praesenz-Pruefung vor Aufruf, O(1), keine Suche."""
        if not (0 <= index < self._size):
            return False
        handler = self._table[index]
        if handler is None:
            return False
        handler(*args)
        return True


# --- Testhandler: je Index eine eindeutig unterscheidbare Wirkung ---
aufrufe = []

def on_key_down(payload):
    aufrufe.append(("KEY_DOWN", payload))

def on_key_up(payload):
    aufrufe.append(("KEY_UP", payload))

def on_mouse_move(payload):
    aufrufe.append(("MOUSE_MOVE", payload))

def on_quit(payload):
    aufrufe.append(("QUIT", payload))


MSG_KEY_DOWN, MSG_KEY_UP, MSG_MOUSE_MOVE, MSG_SYS_QUIT = 0, 1, 2, 3
MSG_COUNT = 4


def test_jeder_index_trifft_seinen_handler():
    print("[1] Vier registrierte Indizes -> jeder muss genau seinen eigenen Handler treffen...")
    table = DispatchTable(MSG_COUNT)
    table.register(MSG_KEY_DOWN, on_key_down)
    table.register(MSG_KEY_UP, on_key_up)
    table.register(MSG_MOUSE_MOVE, on_mouse_move)
    table.register(MSG_SYS_QUIT, on_quit)

    aufrufe.clear()
    for idx, payload in [(MSG_KEY_DOWN, "A"), (MSG_MOUSE_MOVE, (10, 20)), (MSG_KEY_UP, "A"), (MSG_SYS_QUIT, None)]:
        ok = table.dispatch(idx, payload)
        assert ok is True, f"dispatch({idx}) haette True liefern muessen"

    erwartet = [("KEY_DOWN", "A"), ("MOUSE_MOVE", (10, 20)), ("KEY_UP", "A"), ("QUIT", None)]
    assert aufrufe == erwartet, f"Reihenfolge/Zuordnung falsch: {aufrufe}"
    print(f"    -> OK: 4/4 Indizes trafen exakt ihren eigenen Handler: {aufrufe}")
    return table


def test_kein_switch_keine_suche(table):
    print("[2] Beweis: dispatch() enthaelt keine Iteration ueber die Tabelle (Konstruktionsbeweis)...")
    import inspect
    quelltext = inspect.getsource(DispatchTable.dispatch)
    assert "for " not in quelltext and "while " not in quelltext, \
        "dispatch() enthaelt eine Schleife -> keine direkte Adressierung"
    print("    -> OK: dispatch() besteht nur aus Bounds-Check + direktem Index-Zugriff, keine Schleife")


def test_ungueltiger_index_kontrolliert_behandelt():
    print("[3] Ungueltiger Index (out-of-bounds und unregistriert) -> kontrolliert False, kein Crash...")
    table = DispatchTable(MSG_COUNT)
    table.register(MSG_KEY_DOWN, on_key_down)

    assert table.dispatch(99, "x") is False, "Out-of-bounds haette False liefern muessen"
    assert table.dispatch(-1, "x") is False, "Negativer Index haette False liefern muessen"
    assert table.dispatch(MSG_MOUSE_MOVE, "x") is False, "Unregistrierter, aber gueltiger Index haette False liefern muessen"
    print("    -> OK: out-of-bounds, negativ und unregistriert -> alle kontrolliert False, kein Crash")


def test_dispatcher_wiederverwendbar_fuer_andere_eingaben():
    print("[4] Derselbe Dispatcher -> mehrere unterschiedliche Eingaben nacheinander, deterministisch...")
    table = DispatchTable(MSG_COUNT)
    table.register(MSG_KEY_DOWN, on_key_down)
    aufrufe.clear()
    for i in range(5):
        assert table.dispatch(MSG_KEY_DOWN, f"taste-{i}") is True
    assert aufrufe == [("KEY_DOWN", f"taste-{i}") for i in range(5)]
    print(f"    -> OK: 5/5 Aufrufe deterministisch demselben Handler zugeordnet")


def main():
    print("=== ZTI INDEX-DISPATCH SMOKE TEST (MyOS main.c/message.h-Vertrag, Input-Service) ===")
    table = test_jeder_index_trifft_seinen_handler()
    test_kein_switch_keine_suche(table)
    test_ungueltiger_index_kontrolliert_behandelt()
    test_dispatcher_wiederverwendbar_fuer_andere_eingaben()
    print("=== ALLE PRUEFUNGEN BESTANDEN ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())

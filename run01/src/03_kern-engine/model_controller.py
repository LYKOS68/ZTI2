"""model_controller.py - Controller+Handles fuer Modell-Backends (Slice 1, C-Umbau).

Domaene: modell_fn(prompt: str) -> str. Ein Controller, Handles registrieren
sich dynamisch, kein if/else-Dispatch. Bestehende Backends werden gewrappt,
nicht ersetzt: `engine.py` und `ollama_adapter.py` bleiben byte-identisch.

Referenz: controller-handle-architecture (SKILL.md Core Digest + core-workflow.md).
Nur Stdlib. Keine Netzwerkaufrufe beim Importieren oder Registrieren.
"""

import sys
from pathlib import Path
from typing import Callable, Dict, Protocol

sys.path.insert(0, str(Path(__file__).resolve().parent))

from engine import stub_modell
from ollama_adapter import (
    DEFAULT_MODEL,
    DEFAULT_OLLAMA_URL,
    DEFAULT_TIMEOUT,
    make_ollama_fn,
)


class ModellHandle(Protocol):
    """Vertrag jedes Modell-Backends: stabile ID + auflösbare modell_fn."""

    def get_id(self) -> str:
        ...

    def resolve(self) -> Callable[[str], str]:
        ...


class ModellController:
    """Registry genau einer Domaene (Modell-Backends). Keine Fachlogik hier."""

    def __init__(self):
        self._handles: Dict[str, ModellHandle] = {}

    def register(self, handle: ModellHandle) -> None:
        """Neues Backend aufnehmen. Duplikat -> ValueError (laut, nie still)."""
        kennung = handle.get_id()
        if kennung in self._handles:
            raise ValueError(f"Handle-ID bereits registriert: {kennung}")
        self._handles[kennung] = handle

    def has_handle(self, kennung: str) -> bool:
        return kennung in self._handles

    def get_handle(self, kennung: str) -> ModellHandle:
        """Backend per ID holen. Unbekannt -> KeyError (laut, nie None)."""
        try:
            return self._handles[kennung]
        except KeyError:
            raise KeyError(f"Unbekanntes Modell-Backend: {kennung}") from None

    def ids(self):
        """Registrierte IDs in Registrierungsreihenfolge (deterministisch)."""
        return list(self._handles.keys())

    def primaer(self) -> ModellHandle:
        """Erstes registriertes Backend. Leer -> KeyError."""
        if not self._handles:
            raise KeyError("Kein Modell-Backend registriert")
        return self._handles[self.ids()[0]]


class StubHandle:
    """Deterministischer Offline-Platzhalter (wrapp engine.stub_modell)."""

    def get_id(self) -> str:
        return "stub"

    def resolve(self) -> Callable[[str], str]:
        return stub_modell


class OllamaHandle:
    """Echtes HTTP-Backend (wrapp ollama_adapter.make_ollama_fn)."""

    def __init__(self, url=DEFAULT_OLLAMA_URL, model=DEFAULT_MODEL,
                 timeout=DEFAULT_TIMEOUT):
        self._url, self._model, self._timeout = url, model, timeout

    def get_id(self) -> str:
        return "ollama"

    def resolve(self) -> Callable[[str], str]:
        return make_ollama_fn(url=self._url, model=self._model,
                              timeout=self._timeout)


_controller = None


def init_modell_controller() -> ModellController:
    """Composition Root: genau einmal verdrahten, danach wiederverwenden."""
    global _controller
    if _controller is not None:
        return _controller
    _controller = ModellController()
    _controller.register(StubHandle())
    _controller.register(OllamaHandle())
    return _controller


def reset_modell_controller() -> None:
    """Nur für Tests: Verdrahtung verwerfen (nächster init baut neu)."""
    global _controller
    _controller = None

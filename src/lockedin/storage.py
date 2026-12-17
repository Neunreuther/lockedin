"""Keep each session in its own local folder: one JSON file and its photos."""

import json
import re
import shutil
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from lockedin.session import Distraction, Session, Span, State

VERSION = 1
ID_FORMAT = "%Y-%m-%d_%H-%M-%S"
ID_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}")


class StorageError(Exception):
    """A session is missing, damaged or badly named."""


class SessionStore:
    def __init__(self, root: Path) -> None:
        self.root = root

    def create(self, started_at: datetime) -> str:
        """Make the folder of a new session and return its id."""
        session_id = started_at.strftime(ID_FORMAT)
        try:
            self._folder(session_id).mkdir(parents=True)
        except FileExistsError as error:
            raise StorageError(f"La session {session_id} existe déjà.") from error
        return session_id

    def photo_path(self, session_id: str, index: int) -> Path:
        """Return where the photo of the index-th distraction lives."""
        return self._folder(session_id) / f"{index + 1:03}.jpg"

    def save(self, session_id: str, session: Session) -> None:
        path = self._folder(session_id) / "session.json"
        temporary = path.with_suffix(".tmp")
        data = {"version": VERSION, **asdict(session)}
        temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
        temporary.replace(path)  # never leaves a half-written session behind

    def load(self, session_id: str) -> Session:
        path = self._folder(session_id) / "session.json"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data["version"] != VERSION:
                raise ValueError(f"version {data['version']}")
            return Session(
                duration_s=float(data["duration_s"]),
                distractions=tuple(
                    Distraction(State(d["kind"]), float(d["start_s"]), float(d["end_s"]))
                    for d in data["distractions"]
                ),
                unknown=tuple(
                    Span(float(u["start_s"]), float(u["end_s"])) for u in data["unknown"]
                ),
            )
        except FileNotFoundError as error:
            raise StorageError(f"Session introuvable : {session_id}") from error
        except (ValueError, KeyError, TypeError) as error:
            raise StorageError(f"Session illisible : {session_id} ({error})") from error

    def ids(self) -> list[str]:
        """Return the finished sessions, oldest first."""
        return sorted(
            path.parent.name
            for path in self.root.glob("*/session.json")
            if ID_PATTERN.fullmatch(path.parent.name)
        )

    def load_all(self) -> list[Session]:
        """Return every readable session, oldest first."""
        sessions = []
        for session_id in self.ids():
            try:
                sessions.append(self.load(session_id))
            except StorageError:
                continue
        return sessions

    def delete(self, session_id: str) -> None:
        """Delete a session and its photos."""
        folder = self._folder(session_id)
        if not folder.is_dir():
            raise StorageError(f"Session introuvable : {session_id}")
        shutil.rmtree(folder)

    def _folder(self, session_id: str) -> Path:
        if not ID_PATTERN.fullmatch(session_id):
            raise StorageError(f"Identifiant de session invalide : {session_id!r}")
        return self.root / session_id

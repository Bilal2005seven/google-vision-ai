from __future__ import annotations

from typing import Any


class FirestoreReportStore:
    """
    Placeholder for the Firebase/Firestore implementation.

    The local MVP stores reports on disk. This class exists to provide
    a stable interface when you later add Firestore persistence.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        pass

    def save_report(self, *, report_id: str, data: dict[str, Any]) -> None:
        raise NotImplementedError("Firestore store not implemented in MVP yet.")


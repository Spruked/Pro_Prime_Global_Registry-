import json
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict

from app.core.config import get_settings
from app.models.batch import BatchRecord, BatchStatus
from app.models.dispute import DisputeRecord
from app.models.object import ObjectState, ProPrimeObject, transition_state
from app.models.operator import OperatorRecord, OperatorStatus, OperatorView
from app.models.session import SessionRecord


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class AppendEvent(BaseModel):
    event_id: str
    event_type: str
    created_at: datetime
    payload: dict[str, Any]

    model_config = ConfigDict(extra="forbid")


class AppendOnlyDatabase:
    """
    Append-only event store.
    No in-place update or delete operations are exposed.
    """

    def __init__(
        self,
        *,
        event_log_path: str | None,
        seed_demo_data: bool,
    ) -> None:
        self._events: list[AppendEvent] = []
        self._event_log_path = Path(event_log_path) if event_log_path else None
        self._lock = threading.RLock()

        self._load_from_disk()
        if not self._events and seed_demo_data:
            self._seed_defaults()

    def _events_snapshot(self) -> list[AppendEvent]:
        with self._lock:
            return list(self._events)

    def _append(self, *, event_type: str, payload: dict[str, Any]) -> AppendEvent:
        event = AppendEvent(
            event_id=str(uuid4()),
            event_type=event_type,
            created_at=utc_now(),
            payload=payload,
        )
        with self._lock:
            self._events.append(event)
            self._persist_event(event)
        return event

    def _persist_event(self, event: AppendEvent) -> None:
        if self._event_log_path is None:
            return
        self._event_log_path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event.model_dump(mode="json"), separators=(",", ":"))
        with self._event_log_path.open("a", encoding="utf-8") as handle:
            handle.write(line)
            handle.write("\n")

    def _load_from_disk(self) -> None:
        if self._event_log_path is None or not self._event_log_path.exists():
            return

        loaded: list[AppendEvent] = []
        with self._event_log_path.open("r", encoding="utf-8") as handle:
            for line_number, raw_line in enumerate(handle, start=1):
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    payload = json.loads(line)
                    loaded.append(AppendEvent.model_validate(payload))
                except Exception as exc:
                    raise ValueError(
                        f"invalid event log entry at line {line_number}"
                    ) from exc

        with self._lock:
            self._events = loaded

    def _seed_defaults(self) -> None:
        operator = OperatorRecord(
            operator_id="operator_demo_001",
            license_id="LIC-DEMO-001",
            status=OperatorStatus.ACTIVE,
            public_key="MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY=",
        )
        test_operator = OperatorRecord(
            operator_id="test",
            license_id="test",
            status=OperatorStatus.ACTIVE,
            public_key="QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVoxMjM0NTY=",
        )
        self.append_operator_registered(operator)
        self.append_operator_registered(test_operator)

    def append_operator_registered(self, operator: OperatorRecord) -> AppendEvent:
        return self._append(
            event_type="operator_registered",
            payload=operator.model_dump(mode="json"),
        )

    def append_session_issued(self, session: SessionRecord) -> AppendEvent:
        return self._append(
            event_type="session_issued",
            payload=session.model_dump(mode="json"),
        )

    def append_batch_submitted(self, batch: BatchRecord) -> AppendEvent:
        return self._append(
            event_type="batch_submitted",
            payload=batch.model_dump(mode="json"),
        )

    def append_batch_evaluated(
        self,
        *,
        batch_id: str,
        status: BatchStatus,
        verified_at: datetime,
        discrepancy_log: list[dict[str, Any]] | None,
    ) -> AppendEvent:
        return self._append(
            event_type="batch_evaluated",
            payload={
                "batch_id": batch_id,
                "status": status.value,
                "verified_at": verified_at.isoformat(),
                "discrepancy_log": discrepancy_log,
            },
        )

    def append_object_written(self, obj: ProPrimeObject) -> AppendEvent:
        return self._append(
            event_type="object_written",
            payload=obj.model_dump(mode="json"),
        )

    def append_object_state_transition(
        self,
        *,
        object_id: str,
        new_state: ObjectState,
        transitioned_at: datetime | None = None,
    ) -> AppendEvent:
        return self._append(
            event_type="object_state_transition",
            payload={
                "object_id": object_id,
                "new_state": new_state.value,
                "transitioned_at": (transitioned_at or utc_now()).isoformat(),
            },
        )

    def append_dispute_record(self, record: DisputeRecord) -> AppendEvent:
        return self._append(
            event_type="dispute_recorded",
            payload=record.model_dump(mode="json"),
        )

    def append_epoch_flagged_for_investigation(
        self,
        *,
        dispute_id: str,
        epoch_hint: str,
        reason: str,
    ) -> AppendEvent:
        return self._append(
            event_type="epoch_flagged_for_investigation",
            payload={
                "dispute_id": dispute_id,
                "epoch_hint": epoch_hint,
                "reason": reason,
            },
        )

    def append_session_revoked(
        self,
        *,
        session_id: str,
        revoked_at: datetime | None = None,
    ) -> AppendEvent:
        payload = {
            "session_id": session_id,
            "revoked_at": (revoked_at or utc_now()).isoformat(),
        }
        return self._append(event_type="session_revoked", payload=payload)

    def append_token_revoked(self, *, token: str) -> AppendEvent:
        return self._append(event_type="token_revoked", payload={"token": token})

    def list_events(self) -> list[AppendEvent]:
        return self._events_snapshot()

    def count_objects(self) -> int:
        events = self._events_snapshot()
        return len(
            {
                event.payload.get("object_id")
                for event in events
                if event.event_type == "object_written" and event.payload.get("object_id")
            }
        )

    def count_batches(self) -> int:
        events = self._events_snapshot()
        return len(
            {
                event.payload.get("batch_id")
                for event in events
                if event.event_type == "batch_submitted" and event.payload.get("batch_id")
            }
        )

    def count_disputes(self) -> int:
        events = self._events_snapshot()
        return len([event for event in events if event.event_type == "dispute_recorded"])

    def get_operator(self, operator_id: str) -> OperatorRecord | None:
        events = self._events_snapshot()
        matched = [
            event
            for event in events
            if event.event_type == "operator_registered"
            and event.payload.get("operator_id") == operator_id
        ]
        if not matched:
            return None
        return OperatorRecord.model_validate(matched[-1].payload)

    def get_operator_view(self, operator_id: str) -> OperatorView | None:
        record = self.get_operator(operator_id=operator_id)
        if record is None:
            return None
        return OperatorView(
            operator_id=record.operator_id,
            license_id=record.license_id,
            status=record.status,
            created_at=record.created_at,
        )

    def get_session(self, session_id: str) -> SessionRecord | None:
        events = self._events_snapshot()
        matched = [
            event
            for event in events
            if event.event_type == "session_issued"
            and event.payload.get("session_id") == session_id
        ]
        if not matched:
            return None
        return SessionRecord.model_validate(matched[-1].payload)

    def get_batch(self, batch_id: str) -> BatchRecord | None:
        events = self._events_snapshot()
        submitted = [
            event
            for event in events
            if event.event_type == "batch_submitted" and event.payload.get("batch_id") == batch_id
        ]
        if not submitted:
            return None

        record = BatchRecord.model_validate(submitted[-1].payload)
        evaluations = [
            event
            for event in events
            if event.event_type == "batch_evaluated" and event.payload.get("batch_id") == batch_id
        ]
        if not evaluations:
            return record

        latest = evaluations[-1].payload
        return record.model_copy(
            update={
                "status": BatchStatus(latest["status"]),
                "verified_at": datetime.fromisoformat(latest["verified_at"]),
                "discrepancy_log": latest.get("discrepancy_log"),
            }
        )

    def list_batches_by_operator(self, operator_id: str) -> list[BatchRecord]:
        events = self._events_snapshot()
        batch_ids: list[str] = []
        for event in events:
            if event.event_type != "batch_submitted":
                continue
            if event.payload.get("operator_id") != operator_id:
                continue
            batch_id = event.payload.get("batch_id")
            if isinstance(batch_id, str):
                batch_ids.append(batch_id)
        return [record for bid in batch_ids if (record := self.get_batch(bid))]

    def get_operator_batch_count(self, operator_id: str, window_hours: int = 24) -> int:
        events = self._events_snapshot()
        threshold = utc_now() - timedelta(hours=window_hours)
        count = 0
        for event in events:
            if event.event_type != "batch_submitted":
                continue
            if event.payload.get("operator_id") != operator_id:
                continue
            submitted_at_raw = event.payload.get("submitted_at")
            if isinstance(submitted_at_raw, str):
                submitted_at = datetime.fromisoformat(submitted_at_raw)
            elif isinstance(submitted_at_raw, datetime):
                submitted_at = submitted_at_raw
            else:
                continue
            if submitted_at.tzinfo is None:
                submitted_at = submitted_at.replace(tzinfo=timezone.utc)
            if submitted_at >= threshold:
                count += 1
        return count

    def flag_anomaly(self, operator_id: str, reason: str) -> None:
        self._append(
            event_type="anomaly_flagged",
            payload={
                "operator_id": operator_id,
                "reason": reason,
                "flagged_at": utc_now().isoformat(),
            },
        )

    def get_anomaly_log(self) -> list[dict[str, Any]]:
        events = self._events_snapshot()
        return [
            {"event_id": event.event_id, "created_at": event.created_at, **event.payload}
            for event in events
            if event.event_type == "anomaly_flagged"
        ]

    def get_object(self, object_id: str) -> ProPrimeObject | None:
        events = self._events_snapshot()
        writes = [
            event
            for event in events
            if event.event_type == "object_written" and event.payload.get("object_id") == object_id
        ]
        if not writes:
            return None

        obj = ProPrimeObject.model_validate(writes[-1].payload)
        transitions = [
            event
            for event in events
            if event.event_type == "object_state_transition"
            and event.payload.get("object_id") == object_id
        ]
        for event in transitions:
            new_state = ObjectState(event.payload["new_state"])
            obj = transition_state(obj, new_state)
        return obj

    def get_dispute(self, dispute_id: str) -> DisputeRecord | None:
        events = self._events_snapshot()
        matches = [
            event
            for event in events
            if event.event_type == "dispute_recorded"
            and event.payload.get("dispute_id") == dispute_id
        ]
        if not matches:
            return None
        return DisputeRecord.model_validate(matches[-1].payload)

    def list_disputes(self) -> list[DisputeRecord]:
        events = self._events_snapshot()
        return [
            DisputeRecord.model_validate(event.payload)
            for event in events
            if event.event_type == "dispute_recorded"
        ]

    def is_session_revoked(self, session_id: str) -> bool:
        events = self._events_snapshot()
        return any(
            event.event_type == "session_revoked" and event.payload.get("session_id") == session_id
            for event in events
        )

    def get_session_revocation_time(self, session_id: str) -> datetime | None:
        events = self._events_snapshot()
        matched = [
            event
            for event in events
            if event.event_type == "session_revoked"
            and event.payload.get("session_id") == session_id
        ]
        if not matched:
            return None
        return datetime.fromisoformat(matched[-1].payload["revoked_at"])

    def is_token_revoked(self, token: str) -> bool:
        events = self._events_snapshot()
        return any(
            event.event_type == "token_revoked" and event.payload.get("token") == token
            for event in events
        )

    def find_active_epoch_session(
        self,
        *,
        operator_id: str,
        license_id: str,
        now: datetime,
    ) -> SessionRecord | None:
        events = self._events_snapshot()
        for event in reversed(events):
            if event.event_type != "session_issued":
                continue
            record = SessionRecord.model_validate(event.payload)
            if (
                record.operator_id == operator_id
                and record.license_id == license_id
                and now < record.expires_at
            ):
                return record
        return None


_settings = get_settings()
_database = AppendOnlyDatabase(
    event_log_path=_settings.event_log_path,
    seed_demo_data=_settings.seed_demo_data,
)


def get_database() -> AppendOnlyDatabase:
    return _database

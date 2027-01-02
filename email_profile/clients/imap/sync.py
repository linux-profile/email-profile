# ruff: noqa: ARG001
"""Sync server state into local storage (server -> storage)."""

from __future__ import annotations

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from typing import TYPE_CHECKING, Callable, Optional

from rich.progress import Progress

from email_profile.clients.imap.client import ImapClient
from email_profile.clients.imap.fetch import F, Fetch
from email_profile.clients.imap.mailbox import MailBox
from email_profile.clients.imap.pool import ImapClientPool
from email_profile.core.abc import SyncResult
from email_profile.serializers.raw import RawSerializer

if TYPE_CHECKING:
    from email_profile.core.abc import StorageABC

logger = logging.getLogger(__name__)

CHUNK_FETCH = 100
CHUNK_HEADER = 500


class Sync:
    """Sync server state into local storage (server -> storage)."""

    def __init__(self, session: ImapClient) -> None:
        self._session = session

    def orchestrate(
        self,
        storage: StorageABC,
        mailbox: Optional[str] = None,
        mailbox_names: Optional[list[str]] = None,
        max_workers: int = 3,
        skip_duplicates: bool = True,
    ) -> SyncResult:
        """Sync one or all mailboxes with progress and parallel fetch."""

        names = (
            [mailbox]
            if mailbox
            else mailbox_names or list(self._session.mailboxes)
        )
        combined = SyncResult(mailbox=mailbox or "*")
        lock = Lock()
        progress = Progress()

        def sync_one(name: str, retries: int = 3) -> SyncResult:
            task = None

            for attempt in range(retries):
                try:
                    session = pool.get()
                except Exception as exc:
                    if attempt < retries - 1:
                        time.sleep(2**attempt)
                        continue
                    with lock:
                        progress.console.print(
                            f"  [red]✗[/] {name} — connection failed: {exc}"
                        )
                    return SyncResult(mailbox=name)

                try:
                    box = session.mailboxes[name]
                    server_count = box.where().count()

                    with lock:
                        task = progress.add_task(
                            f"  [cyan]{name}",
                            total=max(server_count, 1),
                            completed=1 if server_count == 0 else 0,
                        )

                    def on_progress(done: int, total: int, _task=task) -> None:
                        with lock:
                            progress.update(_task, completed=done, total=total)

                    result = self.sync(
                        box,
                        storage,
                        on_progress=on_progress,
                        skip_duplicates=skip_duplicates,
                    )

                    with lock:
                        progress.update(task, visible=False)
                        msg = (
                            f"  [green]✓[/] {name} — "
                            f"{result.inserted} new, "
                            f"{result.updated} updated, "
                            f"{result.skipped} skipped"
                        )
                        if result.has_errors:
                            msg += f", [red]{len(result.errors)} errors[/]"
                        progress.console.print(msg)

                    return result
                except Exception as exc:
                    pool.discard()

                    if attempt < retries - 1:
                        time.sleep(2**attempt)
                        continue
                    if task is not None:
                        with lock:
                            progress.update(task, visible=False)
                    with lock:
                        progress.console.print(
                            f"  [red]✗[/] {name} — sync failed: {exc}"
                        )
                    return SyncResult(mailbox=name)

            return SyncResult(mailbox=name)

        with (
            progress,
            ImapClientPool(self._session) as pool,
            ThreadPoolExecutor(
                max_workers=min(max_workers, len(names))
            ) as workers,
        ):
            futures = {workers.submit(sync_one, name): name for name in names}
            for future in as_completed(futures):
                combined = combined.merge(future.result())

        return combined

    def sync(
        self,
        mailbox: MailBox,
        storage: StorageABC,
        on_progress: Optional[Callable[[int, int], None]] = None,
        skip_duplicates: bool = True,
    ) -> SyncResult:
        """Sync one mailbox from IMAP into local storage."""

        result = SyncResult(mailbox=mailbox.name)
        server_uids = mailbox.where().uids()
        total = len(server_uids)

        client = mailbox._client
        if client is None:
            return result

        existing_ids: set[str] = set()
        anonymous: set[str] = set()

        if skip_duplicates:
            existing_ids = {mid.strip() for mid in storage.ids(mailbox.name)}
            server_msg_ids = Fetch.fetch_message_ids(client, server_uids)
            anonymous = set(server_uids) - set(server_msg_ids)
            new_uids = [
                uid
                for uid in server_uids
                if server_msg_ids.get(uid) not in existing_ids
            ]
        else:
            new_uids = server_uids

        result.skipped = total - len(new_uids)

        if on_progress is not None:
            on_progress(result.skipped, total)

        if not new_uids:
            return result

        done = result.skipped

        fetch = Fetch(
            client=client,
            mailbox=mailbox,
            spec=F.rfc822() + F.flags(),
            chunk_size=CHUNK_FETCH,
        )

        for entry in fetch.parsed(new_uids):
            done += 1

            if entry.uid in anonymous and entry.message_id in existing_ids:
                result.skipped += 1

                if on_progress is not None:
                    on_progress(done, total)

                continue

            raw = RawSerializer(
                message_id=entry.message_id,
                uid=entry.uid,
                mailbox=mailbox.name,
                flags=entry.flags,
                file=entry.raw(),
            )

            try:
                if storage.save(raw):
                    result.inserted += 1
                else:
                    result.updated += 1
            except Exception as exc:
                logger.error("Failed to save %s: %s", raw.message_id, exc)
                result.errors.append(f"{raw.message_id}: {exc}")

            if on_progress is not None:
                on_progress(done, total)

        return result

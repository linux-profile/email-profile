"""One IMAP connection per worker thread, reused across mailboxes."""

from __future__ import annotations

import contextlib
from threading import Lock, local

from email_profile.clients.imap.client import ImapClient


class ImapClientPool:
    """Open connections lazily and keep one for each thread that asks."""

    def __init__(self, template: ImapClient) -> None:
        self._template = template
        self._local = local()
        self._lock = Lock()
        self._clients: set[ImapClient] = set()

    def get(self) -> ImapClient:
        """Return the connected client of the current thread."""
        client = getattr(self._local, "client", None)

        if client is not None:
            return client

        client = ImapClient(
            server=self._template.server,
            user=self._template.user,
            password=self._template.password,
            port=self._template.port,
            ssl=self._template.ssl,
        )
        client.connect()

        self._local.client = client

        with self._lock:
            self._clients.add(client)

        return client

    def discard(self) -> None:
        """Drop the current thread's client, so the next get() reconnects."""
        client = getattr(self._local, "client", None)

        if client is None:
            return

        self._local.client = None

        with self._lock:
            self._clients.discard(client)

        _close(client)

    def close(self) -> None:
        with self._lock:
            clients, self._clients = self._clients, set()

        for client in clients:
            _close(client)

    def __enter__(self) -> ImapClientPool:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


def _close(client: ImapClient) -> None:
    with contextlib.suppress(Exception):
        client.close()

"""Every known provider and MX hint resolves to its documented host."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest

from email_profile.providers import (
    KNOWN_PROVIDERS,
    KNOWN_SMTP_PROVIDERS,
    MX_HINTS,
    SMTP_MX_HINTS,
    _lookup_mx,
    _lookup_smtp_mx,
    _lookup_srv,
    resolve_imap_host,
    resolve_smtp_host,
)

FREEMAIL = "mail.freecustomdomain.email"

IMAP = {
    "gmail.com": "imap.gmail.com",
    "googlemail.com": "imap.gmail.com",
    "outlook.com": "outlook.office365.com",
    "hotmail.com": "outlook.office365.com",
    "live.com": "outlook.office365.com",
    "msn.com": "outlook.office365.com",
    "office365.com": "outlook.office365.com",
    "icloud.com": "imap.mail.me.com",
    "me.com": "imap.mail.me.com",
    "mac.com": "imap.mail.me.com",
    "yahoo.com": "imap.mail.yahoo.com",
    "ymail.com": "imap.mail.yahoo.com",
    "zoho.com": "imap.zoho.com",
    "hostinger.com": "imap.hostinger.com",
    "fastmail.com": "imap.fastmail.com",
    FREEMAIL: FREEMAIL,
    "protonmail.com": "127.0.0.1",
    "pm.me": "127.0.0.1",
    "aol.com": "imap.aol.com",
    "yandex.com": "imap.yandex.com",
    "yandex.ru": "imap.yandex.com",
    "mail.ru": "imap.mail.ru",
    "gmx.com": "imap.gmx.com",
    "gmx.net": "imap.gmx.net",
    "mail.com": "imap.mail.com",
    "titan.email": "imap.titan.email",
    "privateemail.com": "mail.privateemail.com",
    "secureserver.net": "imap.secureserver.net",
    "gandi.net": "mail.gandi.net",
    "ovh.net": "ssl0.ovh.net",
    "ionos.com": "imap.ionos.com",
    "locaweb.com.br": "imap.locaweb.com.br",
    "kinghost.net": "imap.kinghost.net",
    "uol.com.br": "imap.uol.com.br",
    "bol.com.br": "imap.uol.com.br",
    "terra.com.br": "imap.terra.com.br",
    "rackspace.com": "secure.emailsrvr.com",
}

SSL_465 = (465, True, False)
STARTTLS_587 = (587, False, True)

SMTP = {
    FREEMAIL: (FREEMAIL, SSL_465),
    "gmail.com": ("smtp.gmail.com", SSL_465),
    "googlemail.com": ("smtp.gmail.com", SSL_465),
    "outlook.com": ("smtp.office365.com", STARTTLS_587),
    "hotmail.com": ("smtp.office365.com", STARTTLS_587),
    "live.com": ("smtp.office365.com", STARTTLS_587),
    "msn.com": ("smtp.office365.com", STARTTLS_587),
    "office365.com": ("smtp.office365.com", STARTTLS_587),
    "icloud.com": ("smtp.mail.me.com", STARTTLS_587),
    "me.com": ("smtp.mail.me.com", STARTTLS_587),
    "mac.com": ("smtp.mail.me.com", STARTTLS_587),
    "yahoo.com": ("smtp.mail.yahoo.com", SSL_465),
    "ymail.com": ("smtp.mail.yahoo.com", SSL_465),
    "zoho.com": ("smtp.zoho.com", SSL_465),
    "hostinger.com": ("smtp.hostinger.com", SSL_465),
    "fastmail.com": ("smtp.fastmail.com", SSL_465),
    "aol.com": ("smtp.aol.com", SSL_465),
}


def _mx(host):
    answer = SimpleNamespace(preference=10, exchange=host)

    return patch(
        "email_profile.providers.dns.resolver.resolve", return_value=[answer]
    )


def test_tables_cover_every_known_provider():
    assert set(IMAP) == set(KNOWN_PROVIDERS)
    assert set(SMTP) == set(KNOWN_SMTP_PROVIDERS)


@pytest.mark.parametrize("domain,server", IMAP.items())
def test_imap_provider(domain, server):
    host = resolve_imap_host(f"user@{domain.upper()}")

    expected = (1143, False) if server == "127.0.0.1" else (993, True)
    assert (host.host, host.port, host.ssl) == (server, *expected)


@pytest.mark.parametrize("domain,expected", SMTP.items())
def test_smtp_provider(domain, expected):
    host = resolve_smtp_host(f"user@{domain}")

    assert (host.host, (host.port, host.ssl, host.starttls)) == expected


@pytest.mark.parametrize("hint,expected", MX_HINTS)
def test_imap_mx_hint(hint, expected):
    with _mx(f"mx1.{hint}.example."):
        found = _lookup_mx("example.com")

    assert found == expected


@pytest.mark.parametrize("hint,expected", SMTP_MX_HINTS)
def test_smtp_mx_hint(hint, expected):
    with _mx(f"mx1.{hint}.example."):
        found = _lookup_smtp_mx("example.com")

    assert found == expected


def test_imap_srv_uses_best_priority():
    answers = [
        SimpleNamespace(priority=20, weight=1, target="b.example.", port=993),
        SimpleNamespace(priority=10, weight=1, target="a.example.", port=1993),
    ]

    with patch(
        "email_profile.providers.dns.resolver.resolve", return_value=answers
    ):
        host = _lookup_srv("example.com")

    assert (host.host, host.port) == ("a.example", 1993)

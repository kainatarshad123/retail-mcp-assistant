import asyncio
from unittest.mock import AsyncMock, call

import pytest

import app.model_retry as retry


class TemporaryConnectionError(Exception):
    pass


@pytest.fixture
def retry_environment(monkeypatch):
    monkeypatch.setattr(
        retry,
        "RETRYABLE_ERRORS",
        (TemporaryConnectionError,)
    )

    sleep = AsyncMock()

    monkeypatch.setattr(
        retry.asyncio,
        "sleep",
        sleep
    )

    return sleep


def test_success_without_retry(retry_environment):
    generate = AsyncMock(return_value="success")

    result = asyncio.run(
        retry.generate_content_with_retry(generate)
    )

    assert result == "success"
    assert generate.await_count == 1
    retry_environment.assert_not_awaited()


def test_retry_after_connection_error(retry_environment):
    generate = AsyncMock(
        side_effect=[
            TemporaryConnectionError(),
            "success"
        ]
    )

    result = asyncio.run(
        retry.generate_content_with_retry(generate)
    )

    assert result == "success"
    assert generate.await_count == 2
    retry_environment.assert_awaited_once_with(2)


def test_exponential_backoff(retry_environment):
    generate = AsyncMock(
        side_effect=[
            TemporaryConnectionError(),
            TemporaryConnectionError(),
            "success"
        ]
    )

    result = asyncio.run(
        retry.generate_content_with_retry(generate)
    )

    assert result == "success"
    assert generate.await_count == 3

    assert retry_environment.await_args_list == [
        call(2),
        call(4)
    ]


def test_retry_limit(retry_environment):
    generate = AsyncMock(
        side_effect=TemporaryConnectionError()
    )

    with pytest.raises(TemporaryConnectionError):
        asyncio.run(
            retry.generate_content_with_retry(generate)
        )

    assert generate.await_count == 3
    assert retry_environment.await_count == 2


def test_non_retryable_error_propagates(retry_environment):
    generate = AsyncMock(
        side_effect=ValueError("Invalid request")
    )

    with pytest.raises(ValueError):
        asyncio.run(
            retry.generate_content_with_retry(generate)
        )

    assert generate.await_count == 1
    retry_environment.assert_not_awaited()
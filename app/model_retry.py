import asyncio
import sys
from importlib import import_module


def get_retryable_errors():
    error_types = []

    for module_name in ("httpx", "httpx2"):
        try:
            module = import_module(module_name)
        except ImportError:
            continue

        for name in ("ConnectError", "ConnectTimeout"):
            error_type = getattr(module, name, None)

            if isinstance(error_type, type):
                error_types.append(error_type)

    return tuple(error_types)


RETRYABLE_ERRORS = get_retryable_errors()


async def generate_content_with_retry(
    generate_content,
    **kwargs,
):
    max_attempts = 3

    for attempt in range(1, max_attempts + 1):
        try:
            return await generate_content(**kwargs)

        except RETRYABLE_ERRORS as exc:
            if attempt == max_attempts:
                raise

            delay = 2 ** attempt

            print(
                f"[Retry] {type(exc).__name__}. "
                f"Retrying in {delay}s.",
                file=sys.stderr,
            )

            await asyncio.sleep(delay)
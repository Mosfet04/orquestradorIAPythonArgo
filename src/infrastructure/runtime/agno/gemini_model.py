"""Gemini do agno com o erro da API preservado quando ele chega no meio do stream.

No agno 3.1.12, ``Gemini.ainvoke_stream`` monta a mensagem do ``ModelProviderError`` com
``e.response.text`` ou, sem esse atributo, ``str(e.response)``. Depois que o stream abriu, o
``google-genai`` 1.75.0 põe em ``e.response`` o ``HttpResponse`` dele, que não tem ``text``: a mensagem vira
``<google.genai._api_client.HttpResponse object at 0x...>`` e o ``RunError`` perde código e status
(503, 429...). Aqui ela volta a ser o corpo do erro em JSON, o mesmo formato da falha antes do stream.

Só o caminho async, o que o AgentOS usa. Remover quando o agno corrigir.
"""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import aclosing
from typing import Any, cast

from agno.exceptions import ModelProviderError
from agno.models.google.gemini import Gemini
from agno.models.response import ModelResponse
from google.genai.errors import APIError


class StreamErrorGemini(Gemini):
    """``Gemini`` cujo erro de API no meio do stream leva o corpo do erro, não o repr do SDK."""

    async def ainvoke_stream(self, *args: Any, **kwargs: Any) -> AsyncIterator[ModelResponse]:
        """Repassa o stream do agno e refaz só a mensagem que ele perdeu."""
        # O agno anota AsyncIterator, mas o método é um async generator (tem aclose).
        inner = cast(AsyncGenerator[ModelResponse, None], super().ainvoke_stream(*args, **kwargs))
        try:
            # aclosing: cancelar o run fecha também o stream de dentro, sem esperar o coletor de lixo.
            async with aclosing(inner) as stream:
                async for chunk in stream:
                    yield chunk
        except ModelProviderError as exc:
            cause = exc.__cause__
            if not isinstance(cause, APIError) or hasattr(cause.response, "text"):
                raise
            raise ModelProviderError(
                message=json.dumps(cause.details, ensure_ascii=False, default=str),
                status_code=exc.status_code,
                model_name=exc.model_name,
                model_id=exc.model_id,
            ) from cause

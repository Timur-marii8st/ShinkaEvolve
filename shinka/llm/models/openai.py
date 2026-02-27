import backoff
import openai
from .pricing import OPENAI_MODELS
from .result import QueryResult
import logging

logger = logging.getLogger(__name__)


def backoff_handler(details):
    exc = details.get("exception")
    if exc:
        logger.warning(
            f"OpenAI - Retry {details['tries']} due to error: {exc}. Waiting {details['wait']:0.1f}s..."
        )


@backoff.on_exception(
    backoff.expo,
    (
        openai.APIConnectionError,
        openai.APIStatusError,
        openai.RateLimitError,
        openai.APITimeoutError,
    ),
    max_tries=20,
    max_value=20,
    on_backoff=backoff_handler,
)
def query_openai(
    client,
    model,
    msg,
    system_msg,
    msg_history,
    output_model,
    model_posteriors=None,
    **kwargs,
) -> QueryResult:
    """Query OpenAI model."""
    request_kwargs = dict(kwargs)
    request_kwargs.setdefault("timeout", 120)
    new_msg_history = msg_history + [{"role": "user", "content": msg}]
    if output_model is None:
        response = client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": system_msg},
                *new_msg_history,
            ],
            **request_kwargs,
        )
        # Reasoning models prefix output with a system message at index 0;
        # the actual text reply is at index 1. Fall back to index 0 for
        # standard models where there is only one output item.
        if len(response.output) > 1:
            content = response.output[1].content[0].text
        elif len(response.output) == 1:
            content = response.output[0].content[0].text
        else:
            raise ValueError(f"Unexpected empty output from model {model}")
        new_msg_history.append({"role": "assistant", "content": content})
    else:
        response = client.responses.parse(
            model=model,
            input=[
                {"role": "system", "content": system_msg},
                *new_msg_history,
            ],
            text_format=output_model,
            **request_kwargs,
        )
        content = response.output_parsed
        # output_parsed is a Pydantic model instance; convert to a
        # key:value string so it can be stored in msg_history as text.
        if hasattr(content, "model_dump"):
            new_content = "\n".join(
                f"{k}:{v}" for k, v in content.model_dump().items()
            )
        else:
            new_content = str(content)
        new_msg_history.append({"role": "assistant", "content": new_content})

    input_cost = OPENAI_MODELS[model]["input_price"] * response.usage.input_tokens
    output_cost = OPENAI_MODELS[model]["output_price"] * response.usage.output_tokens
    result = QueryResult(
        content=content,
        msg=msg,
        system_msg=system_msg,
        new_msg_history=new_msg_history,
        model_name=model,
        kwargs=request_kwargs,
        input_tokens=response.usage.input_tokens,
        output_tokens=response.usage.output_tokens,
        cost=input_cost + output_cost,
        input_cost=input_cost,
        output_cost=output_cost,
        thought="",
        model_posteriors=model_posteriors,
    )
    return result

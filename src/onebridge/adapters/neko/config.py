from __future__ import annotations

from dataclasses import dataclass, field

from onebridge.endpoint_policy import validate_loopback_http_endpoint


@dataclass(frozen=True, slots=True)
class NekoWorkbenchConfig:
    """Validated local-only connection settings for the Neko MCP service."""

    mcp_url: str
    bearer_token: str = field(repr=False)
    timeout_seconds: float = 120.0

    def __post_init__(self) -> None:
        endpoint = validate_loopback_http_endpoint(
            self.mcp_url,
            required_path="mcp",
        )
        if not endpoint.allowed:
            raise ValueError(
                f"neko_mcp_endpoint_blocked:{endpoint.reason}"
            )

        token = str(self.bearer_token or "")
        if (
            len(token) < 32
            or token.strip() != token
            or any(character.isspace() for character in token)
        ):
            raise ValueError("neko_mcp_bearer_token_invalid")

        try:
            timeout = float(self.timeout_seconds)
        except (TypeError, ValueError) as exc:
            raise ValueError("neko_mcp_timeout_invalid") from exc
        if not 1.0 <= timeout <= 600.0:
            raise ValueError("neko_mcp_timeout_out_of_range")

        object.__setattr__(self, "mcp_url", endpoint.normalized_url)
        object.__setattr__(self, "bearer_token", token)
        object.__setattr__(self, "timeout_seconds", timeout)

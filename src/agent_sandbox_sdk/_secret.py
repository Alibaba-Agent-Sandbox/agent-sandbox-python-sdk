"""Local definitions accepted in sandbox configuration."""

from e2b import Secret as _E2BSecret

from ._models import SandboxIamTokenOptions


class Secret:
    """Format secret references and workload identity declarations locally."""

    @staticmethod
    def fill(secret: str) -> str:
        """Format an E2B secret placeholder for a runtime that resolves it."""
        return _E2BSecret.fill(secret)

    @staticmethod
    def iam_token(*, audience: str, token_type: str) -> SandboxIamTokenOptions:
        """Create a token declaration for Sandbox.create(iam={"tokens": ...})."""
        return {"audience": audience, "token_type": token_type}

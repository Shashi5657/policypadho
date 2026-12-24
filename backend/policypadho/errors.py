"""Errors whose message is safe and useful to show to a user."""


class UserFacingError(Exception):
    pass


class DocumentRejected(UserFacingError):
    """The file is not something PolicyPadho should answer questions about."""


class LLMError(UserFacingError):
    """The AI provider could not give a usable reply."""


class LLMLimitError(LLMError):
    """The AI provider's usage limit is reached. retry_after: seconds until it may work again."""

    def __init__(self, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.retry_after = retry_after

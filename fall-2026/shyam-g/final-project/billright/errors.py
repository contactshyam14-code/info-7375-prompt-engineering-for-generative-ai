"""Exceptions that end a run before the loop starts."""


class Refusal(Exception):
    """Input refused by a code check. `exit` is the exit name recorded in the trace."""

    def __init__(self, exit: str, reason: str):
        super().__init__(f"{exit}: {reason}")
        self.exit = exit
        self.reason = reason

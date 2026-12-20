from enum import IntEnum


class ExitCode(IntEnum):
    SUCCESS = 0
    UNEXPECTED = 1
    USAGE = 2
    SERVER_UNSUPPORTED = 3
    MISMATCH = 4
    INVALID_RUN = 5
    INTEGRITY = 6


class QuantkldError(Exception):
    exit_code: ExitCode = ExitCode.UNEXPECTED


class UsageError(QuantkldError):
    exit_code = ExitCode.USAGE


class ServerUnsupportedError(QuantkldError):
    exit_code = ExitCode.SERVER_UNSUPPORTED


class MismatchError(QuantkldError):
    exit_code = ExitCode.MISMATCH


class InvalidRunError(QuantkldError):
    exit_code = ExitCode.INVALID_RUN


class IntegrityError(QuantkldError):
    exit_code = ExitCode.INTEGRITY

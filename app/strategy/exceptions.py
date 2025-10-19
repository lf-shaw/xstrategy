class StrategyException(Exception):
    pass


class StrategyNotFound(StrategyException):
    pass


class StrategyNotBelongToUser(StrategyException):
    pass


class StrategyMaxRunningCountExceeded(StrategyException):
    pass


class StrategyStatusCannotSave(StrategyException):
    pass


class StrategyStatusCannotFreeze(StrategyException):
    pass


class StrategyStatusCannotSubmit(StrategyException):
    pass


class StrategyIsRunning(StrategyException):
    pass


class StrategyAlreadyExists(StrategyException):
    pass


class StrategySaveFailed(StrategyException):
    pass


class StrategyStatusNotModifialbe(StrategyException):
    pass


class StrategyStatusCannotDowngrade(StrategyException):
    pass


class StrategyModeNotSupported(StrategyException):
    pass


class StrategyCreateFailed(StrategyException):
    pass


class StrategySaveFailed(StrategyException):
    pass


class StrategyReadFailed(StrategyException):
    pass


class StrategyLoadFromDumpFailed(StrategyException):
    pass


class StrategyReadContentFailed(StrategyException):
    pass


class StrategyFetchDefaultMarginParamsFailed(StrategyException):
    pass


class StrategyFetchDefaultCostParamsFailed(StrategyException):
    pass


class StrategyFetchDefaultTradingParamsFailed(StrategyException):
    pass


class StrategyDatasourceTagNotModifiable(StrategyException):
    pass


class StrategyModeNotModifiable(StrategyException):
    pass


class StrategyRunFailed(StrategyException):
    pass


class StrategyResultEmpty(StrategyException):
    pass


class StrategyLoadFailed(StrategyException):
    pass


class StrategyCannotResumeSubmitted(StrategyException):
    pass


class StrategyCannotRunForCurrStatus(StrategyException):
    pass


class StrategySubmittedDeleteForbidden(StrategyException):
    pass

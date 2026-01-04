class SmartSessionException(Exception):
    pass

class SessionNotFound(SmartSessionException):
    pass

class CameraError(SmartSessionException):
    pass

class AnalysisError(SmartSessionException):
    pass
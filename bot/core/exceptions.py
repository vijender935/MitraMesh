class BotError(Exception):
    pass

class ConfigurationError(BotError):
    pass

class AuthenticationError(BotError):
    pass

class AuthorizationError(BotError):
    pass

class RateLimitError(BotError):
    pass

class AIServiceError(BotError):
    pass

class TelegramServiceError(BotError):
    pass

class MediaError(BotError):
    pass

class VaultError(BotError):
    pass

class StorageError(BotError):
    pass

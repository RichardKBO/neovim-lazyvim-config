namespace TaskCrud.Services;

public sealed class TaskValidationException(string message) : Exception(message);

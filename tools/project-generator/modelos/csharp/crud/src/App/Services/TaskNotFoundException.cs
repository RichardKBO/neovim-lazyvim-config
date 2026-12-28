namespace TaskCrud.Services;

public sealed class TaskNotFoundException(int id)
    : Exception($"A tarefa {id} não existe.");

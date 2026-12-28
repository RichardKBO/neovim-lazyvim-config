using StudyApp.Models;

namespace StudyApp.Services;

public static class GreetingService
{
    public static string Greet(Person person) => $"Olá, {person.Name}!";
}

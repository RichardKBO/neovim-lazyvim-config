using StudyApp.Models;
using StudyApp.Services;
using Xunit;

public sealed class GreetingServiceTests
{
    [Fact]
    public void GreetsByName() =>
        Assert.Equal("Olá, Ada!", GreetingService.Greet(new Person("Ada")));
}

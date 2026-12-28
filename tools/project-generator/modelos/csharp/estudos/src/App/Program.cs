using StudyApp.Models;
using StudyApp.Services;

var person = new Person(args.FirstOrDefault() ?? "C#");
Console.WriteLine(GreetingService.Greet(person));

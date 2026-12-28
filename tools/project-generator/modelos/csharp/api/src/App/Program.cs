using StudyApi.Endpoints;

var app = WebApplication.CreateBuilder(args).Build();
app.MapGet("/health", HealthEndpoint.Get);
app.Run();

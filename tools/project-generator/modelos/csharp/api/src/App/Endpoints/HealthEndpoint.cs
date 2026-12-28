using Microsoft.AspNetCore.Http.HttpResults;

namespace StudyApi.Endpoints;

public sealed record HealthStatus(string Status);

public static class HealthEndpoint
{
    public static Ok<HealthStatus> Get() => TypedResults.Ok(new HealthStatus("ok"));
}

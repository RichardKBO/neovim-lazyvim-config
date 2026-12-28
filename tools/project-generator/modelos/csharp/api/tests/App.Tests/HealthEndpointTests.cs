using StudyApi.Endpoints;
using Xunit;

public sealed class HealthEndpointTests
{
    [Fact]
    public void ReturnsHealthyStatus()
    {
        var result = HealthEndpoint.Get();
        Assert.Equal(200, result.StatusCode);
        Assert.NotNull(result.Value);
        Assert.Equal("ok", result.Value.Status);
    }
}

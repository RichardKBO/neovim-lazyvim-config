using SampleLibrary;
using Xunit;

public sealed class ArithmeticTests
{
    [Fact]
    public void SumsEveryNumber() => Assert.Equal(10, Arithmetic.Sum([2, 3, 5]));
}

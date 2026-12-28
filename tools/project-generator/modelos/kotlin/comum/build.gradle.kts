plugins {
    kotlin("jvm") version "2.5.0"
    application
}
repositories {
    mavenCentral()
}
kotlin {
    jvmToolchain(21)
}
dependencies {
    testImplementation(kotlin("test-junit"))
}
application {
    mainClass.set(providers.gradleProperty("mainClass").orElse("estudos.MainKt"))
}
tasks.named<JavaExec>("run") {
    standardInput = System.`in`
}

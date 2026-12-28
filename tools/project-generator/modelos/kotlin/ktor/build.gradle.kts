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
    implementation("io.ktor:ktor-server-netty:3.6.2")
    testImplementation("io.ktor:ktor-server-test-host:3.6.2")
    testImplementation(kotlin("test-junit"))
}

application {
    mainClass.set(providers.gradleProperty("mainClass").orElse("web.MainKt"))
}

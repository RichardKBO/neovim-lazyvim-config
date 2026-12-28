package web

import org.springframework.boot.autoconfigure.SpringBootApplication
import org.springframework.boot.runApplication
import org.springframework.web.bind.annotation.GetMapping
import org.springframework.web.bind.annotation.RestController

@SpringBootApplication
class Server

@RestController
class HealthController {
    @GetMapping("/health")
    fun health() = mapOf("status" to "ok")
}

fun main(args: Array<String>) {
    runApplication<Server>(*args) {
        setDefaultProperties(mapOf("server.address" to "127.0.0.1", "server.port" to (System.getenv("PORT") ?: "8080")))
    }
}

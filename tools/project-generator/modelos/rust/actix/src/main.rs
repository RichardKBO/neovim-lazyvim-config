use actix_web::{App, HttpResponse, HttpServer, web};
use serde_json::json;

async fn health() -> HttpResponse {
    HttpResponse::Ok().json(json!({"status": "ok"}))
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let port = std::env::var("PORT").unwrap_or_else(|_| "8080".to_owned());
    let server = HttpServer::new(|| App::new().route("/health", web::get().to(health)))
        .bind(format!("127.0.0.1:{port}"))?;
    println!("API disponível em http://127.0.0.1:{port}/health");
    server.run().await
}

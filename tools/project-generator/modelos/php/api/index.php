<?php

declare(strict_types=1);

$path = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH);
$healthy = $path === '/health' && ($_SERVER['REQUEST_METHOD'] ?? '') === 'GET';

header('Content-Type: application/json; charset=utf-8');
http_response_code($healthy ? 200 : 404);
echo json_encode($healthy ? ['status' => 'ok'] : ['error' => 'not_found']);

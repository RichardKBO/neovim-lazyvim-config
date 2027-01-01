<?php

use Illuminate\Support\Facades\Route;

Route::get('/', static fn () => view('welcome'));
Route::get('/health', static fn () => response()->json(['status' => 'ok']));

# frozen_string_literal: true

require "minitest/autorun"
require "rack/mock"
require_relative "../src/bin/main"

class HealthTest < Minitest::Test
  def test_health
    response = Rack::MockRequest.new(HealthApp).get("/health", "HTTP_HOST" => "localhost")
    assert_equal 200, response.status
    assert_equal({ "status" => "ok" }, JSON.parse(response.body))
  end
end

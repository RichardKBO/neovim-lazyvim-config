# frozen_string_literal: true

require "test_helper"

class HealthControllerTest < ActionDispatch::IntegrationTest
  test "returns the API status" do
    get "/health"

    assert_response :success
    assert_equal({ "status" => "ok" }, response.parsed_body)
  end
end

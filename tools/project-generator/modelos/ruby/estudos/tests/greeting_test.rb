# frozen_string_literal: true

require "minitest/autorun"
require_relative "../src/greeting"

class GreetingTest < Minitest::Test
  def test_formats_greeting
    assert_equal "Olá, Ruby!", Greeting.message("Ruby")
  end
end

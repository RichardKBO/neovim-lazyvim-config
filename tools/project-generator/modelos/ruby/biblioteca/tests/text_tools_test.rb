# frozen_string_literal: true

require "minitest/autorun"
require_relative "../lib/text_tools"

class TextToolsTest < Minitest::Test
  def test_counts_words
    assert_equal 2, TextTools.word_count("Olá, Ruby!")
    assert_equal 0, TextTools.word_count(" ")
  end
end

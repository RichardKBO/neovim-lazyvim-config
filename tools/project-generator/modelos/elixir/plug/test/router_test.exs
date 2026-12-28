defmodule @MODULE@.RouterTest do
  use ExUnit.Case, async: true
  import Plug.Test

  test "GET /health" do
    response = @MODULE@.Router.call(conn(:get, "/health"), @MODULE@.Router.init([]))
    assert response.status == 200
    assert Jason.decode!(response.resp_body) == %{"status" => "ok"}
  end
end

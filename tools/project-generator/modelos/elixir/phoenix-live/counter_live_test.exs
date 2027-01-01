defmodule @MODULE@Web.CounterLiveTest do
  use @MODULE@Web.ConnCase, async: true
  import Phoenix.LiveViewTest

  test "increments the counter", %{conn: conn} do
    {:ok, view, _html} = live(conn, "/counter")
    assert has_element?(view, "#count", "0")
    view |> element("button", "Incrementar") |> render_click()
    assert has_element?(view, "#count", "1")
  end
end

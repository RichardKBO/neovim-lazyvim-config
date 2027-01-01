defmodule @MODULE@Web.CounterLive do
  use @MODULE@Web, :live_view

  def mount(_params, _session, socket) do
    {:ok, assign(socket, :count, 0)}
  end

  def handle_event("increment", _params, socket) do
    {:noreply, update(socket, :count, &(&1 + 1))}
  end

  def render(assigns) do
    ~H"""
    <main>
      <h1>Contador</h1>
      <p id="count">{@count}</p>
      <button type="button" phx-click="increment">Incrementar</button>
    </main>
    """
  end
end

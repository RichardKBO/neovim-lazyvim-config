
port = System.get_env("PORT", "8080") |> String.to_integer()
{:ok, _pid} = Bandit.start_link(plug: @MODULE@.Router, ip: {127, 0, 0, 1}, port: port)
IO.puts("API disponível em http://127.0.0.1:#{port}/health")
Process.sleep(:infinity)

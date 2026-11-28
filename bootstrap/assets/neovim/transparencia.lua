-- Single transparency implementation: config.transparency (approved T02).
-- Profile selects activation; statusline style never selects T02.
if require("config.machine_profile").t02_enabled() then
  require("config.transparency").setup()
end

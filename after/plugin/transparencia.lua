-- ========================================
-- TRANSPARENCIA GLOBAL DO NEOVIM
-- ========================================
-- Preserva as cores de sintaxe.
-- Aplica transparencia ao editor e terminais.
-- Funciona independentemente da linguagem.

local grupo = vim.api.nvim_create_augroup("TransparenciaTemas", {
    clear = true,
})

local function aplicar_transparencia()
    local grupos = {
        "Normal",
        "NormalNC",
        "EndOfBuffer",
        "SignColumn",
        "LineNr",
        "FoldColumn",
        "StatusLine",
        "StatusLineNC",
        "VertSplit",
        "NormalFloat",
        "FloatBorder",
    }

    for _, nome in ipairs(grupos) do
        vim.cmd(
            "highlight " .. nome .. " guibg=NONE ctermbg=NONE"
        )
    end
end

-- Reaplicar sempre que o tema mudar.
vim.api.nvim_create_autocmd("ColorScheme", {
    group = grupo,
    callback = function()
        vim.schedule(aplicar_transparencia)
    end,
    desc = "Manter transparencia global ao trocar de tema",
})

-- Aplicar ao iniciar o Neovim.
vim.schedule(aplicar_transparencia)

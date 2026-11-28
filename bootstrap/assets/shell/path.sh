# Source explicitly; never edit startup files or activate managers automatically.
if [ -n "${HOME-}" ]; then
  case ":${PATH-}:" in
    *":${HOME}/.local/bin:"*) ;;
    *) PATH="${HOME}/.local/bin${PATH:+:$PATH}" ;;
  esac
  export PATH
fi

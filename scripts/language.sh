# Read the display option without changing the arguments passed to NSS.
nss_language=
nss_read_language() {
  while [ "$#" -gt 0 ]; do
    case "$1" in
      --) break ;;
      --language|--language=*)
        [ -z "$nss_language" ] || { echo "Specify --language only once / --language nur einmal angeben." >&2; exit 2; }
        case "$1" in
          --language) shift; nss_language=${1:-} ;;
          *) nss_language=${1#--language=} ;;
        esac
        case "$nss_language" in
          english|german) ;;
          *) echo "Expected / erwartet: --language german | english." >&2; exit 2 ;;
        esac ;;
    esac
    shift
  done
}
nss_read_language "$@"

nss_message() {
  if [ "$nss_language" = german ]; then printf '%s\n' "$2"; else printf '%s\n' "$1"; fi
}

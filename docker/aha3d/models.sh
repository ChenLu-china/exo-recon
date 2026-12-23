# Sourced from the repository root by the two AHA launchers.
case "${AHA_PI3X:-0}" in
  0) ;;
  1)
    checkpoint=$(realpath -e weights/pi3x/model.safetensors)
    test -s "$checkpoint"
    args+=(-e AHA_PI3X=1 -v "$checkpoint:/models/pi3x/model.safetensors:ro")
    ;;
  *) echo 'AHA_PI3X must be 0 or 1' >&2; exit 2 ;;
esac

case "${AHA_SAM3:-0}" in
  0) ;;
  1)
    checkpoint=$(realpath -e weights/mathes/weights/sam3/sam3.pt)
    test -s "$checkpoint"
    args+=(-e AHA_SAM3=1 --mount "type=bind,src=$checkpoint,dst=/models/sam3/sam3.pt,readonly")
    ;;
  *) echo 'AHA_SAM3 must be 0 or 1' >&2; exit 2 ;;
esac

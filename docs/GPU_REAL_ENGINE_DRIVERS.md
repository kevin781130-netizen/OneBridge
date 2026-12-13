# CI correction

The LM Studio text driver needs a 600-second bounded inference timeout, while
the shared local JSON transport previously capped all operations at 300
seconds. Raise the transport ceiling to 600 seconds (still finite and bounded).
The ComfyUI timeout test now supplies repeated pending history responses to
exercise the deadline path deterministically. No production runtime behavior
or hardware was changed by this correction.

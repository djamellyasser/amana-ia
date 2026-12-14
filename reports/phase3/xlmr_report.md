# E7 and E7d · multilingual token classifiers

The XLM-R and compact DistilBERT checkpoints were both unreachable from the shell. No tokenizer or logits were loaded. The [official XLM-R config](https://huggingface.co/Davlan/xlm-roberta-base-ner-hrl/blob/main/config.json) includes DATE alongside PER, LOC and ORG. Neither generic dates nor organizations map to a birth date or location.

The adapter requires local safetensors, a fast tokenizer and a PER/LOC token classification head. Sliding windows overlap by 96 tokens. For duplicate offsets choose the most central occurrence, then decode BIO, BIOES or BILOU and recover slices from the original string. Report mean token probability as an uncalibrated score. Unit tests covered supplied tags, repeated mentions, accented and Arabic offsets. End-to-end tokenization and long-context performance remain untested.

For comparison, E4+C recovered 1,436/2,025 Arabic-script PERSON mentions. It missed 589. This flag uses Unicode script and includes mixed-language messages. It cannot be interpreted as XLM-R performance. Common-label evaluations use PERSON and LOCATION for systems supporting both. There is no shared label across E1 and the four-class dictionary.

![Language comparison](../../results/phase3/figures/language.png)

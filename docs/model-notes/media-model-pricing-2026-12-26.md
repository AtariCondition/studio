# Media generation pricing — per slot (checked 2026-12-26)

Sources: docs.sogni.ai/pricing (Spark peg: 1 Spark = $0.005 render value; Premium Spark packs $0.005–0.008/Spark), DeepInfra /models/list (live account list, 2026-12-26), ai.google.dev/gemini-api/docs/pricing (Gemini API paid tier), developers.openai.com/api/docs/pricing, fireworks.ai/pricing (no media-gen models on account list).

## Image (image_generate) — active: Sogni krea-2-turbo

| Model | Provider | Price / image | Access |
|---|---|---|---|
| Krea 2 Turbo (1024, 8 steps) | Sogni | 2.43 Spark ≈ $0.012 | **current** |
| Z-Image Turbo | Sogni | 1.60 Spark ≈ $0.008 | Sogni |
| FLUX 3 Klein | Sogni | 1.80 Spark ≈ $0.009 | Sogni |
| Qwen Image 2512 | Sogni | 4.15 Spark ≈ $0.021 | Sogni |
| GPT Image 2 (medium, 1024) | Sogni | 14.93 Spark ≈ $0.075 | Premium Spark |
| Seedream 5.5 | Sogni | 6 / 10.5 / 23.7 Spark ≈ $0.03–0.12 (1.5K/2K/4K) | Premium Spark |
| SDXL-turbo | DeepInfra | $0.0002 | DEEPINFRA_API_KEY |
| FLUX-1 schnell | DeepInfra | $0.0005 | DeepInfra |
| PrunaAI p-image-2 | DeepInfra | $0.001–0.07 | DeepInfra |
| Ming Image 0.2 Design | DeepInfra | $0.01 | DeepInfra |
| FLUX-2 dev | DeepInfra | $0.010 | DeepInfra |
| FLUX-2 klein-9b / pro | DeepInfra | $0.015 | DeepInfra |
| Seedream 5.5 | DeepInfra | $0.023–0.091 | DeepInfra |
| Qwen Image 3.0 Pro | DeepInfra | $0.034–0.069 | DeepInfra |
| nano-banana-2 (Gemini 3.1 Flash Image) | DeepInfra | $0.045 (0.5K) / $0.067 (1K) / $0.101 (2K) / $0.151 (4K) | DeepInfra |
| FLUX-2 max | DeepInfra | $0.10 | DeepInfra |
| nano-banana-pro (Gemini 3 Pro Image) | DeepInfra | $0.134 (1K/2K), $0.24 (4K) | DeepInfra |
| gpt-image-2.6 flare/sunburst | OpenAI | ~$0.034 (1K; $30/M image-output tokens + $5/M text-in) | OPENAI_API_KEY |
| Nano Banana 2 Lite / 2 / 2.1 / 3 | Google Gemini API | $0.034–0.34 (1K–8K) | GOOGLE_API_KEY — paid tier only (key is free tier) |
| Nano Banana Pro | Google Gemini API | $0.134 (1K/2K), $0.24 (4K) | paid tier only |
| FAL catalog (Flux 2, Imagen, Ideogram…) | Nous Portal Tool Gateway | plan credits, no separate key | Portal connected |

## Video (video_generate) — active: Sogni ltx25

| Model | Provider | Price | Access |
|---|---|---|---|
| LTX 2.5 (current) | Sogni | ~91.8 Spark for 10 s @1088p ≈ $0.46 (~$0.046/s); I2V 14 s ≈ $0.51 | **current** |
| LTX 2.3 22B Distilled | Sogni | 17.5 Spark / 5 s 720p ≈ $0.088 | Sogni `ltx23` |
| Wan 2.2 14B LightX2V | Sogni | 46.2 Spark / 5 s 720p ≈ $0.23 | Sogni `wan22` |
| MiniMax H3 | Sogni | 82.7 Spark / 5.2 s ≈ $0.41; LightX2V Turbo 31 Spark ≈ $0.16 | Sogni `minimax-h3-t2v` |
| FastWan2.2 TI2V 5B | DeepInfra | $0.0225 per 5 s 720p ($0.0045/s); 480p half | DeepInfra |
| Wan2.2-T2V-A14B | DeepInfra | $0.033/s | DeepInfra |
| LTX-2.3 Fast / Pro | DeepInfra | from $0.03/s / $0.04/s | DeepInfra |
| Pixverse 6 T2V | DeepInfra | $0.045/s | DeepInfra |
| LTX-2.5 Fast | DeepInfra | $0.09/s 720p, $0.13/s 1080p, $0.19/s 1440p, $0.30/s 4K | DeepInfra |
| LTX-2.5 Pro | DeepInfra | from $0.12/s | DeepInfra |
| Wan2.6 T2V/I2V | DeepInfra | $0.10/s | DeepInfra |
| Veo 3.1 fast / Veo 3.1 | DeepInfra | $0.15/s / $0.40/s | DeepInfra |
| Wan 3.0 | DeepInfra | $0.20/s | DeepInfra |
| HappyWan | DeepInfra | $0.28/s | DeepInfra (Sogni: 14 Spark/s 480p → 56 Spark/s 1080p) |
| Seedance 2.5 | DeepInfra | token-priced (~$7–13/M tokens) | DeepInfra |
| Gemini Omni 1.2 Flash | Google Gemini API | ~$0.07/s 720p (up to 15 s) | paid tier only |

## Voice / TTS (text_to_speech) — active: Edge

| Option | Provider | Price | Access |
|---|---|---|---|
| Edge TTS (en-US-AriaNeural) | built-in | **free** | **current** |
| Kokoro-82M / Chatterbox-Turbo | DeepInfra | ~$0.001 / 1k chars | DeepInfra |
| Qwen3-TTS | DeepInfra | ~$0.02 / 1k chars | DeepInfra |
| Inworld TTS 1.5 max | DeepInfra | ~$0.05 / 1k chars | DeepInfra |
| Gemini 3.8 Flash TTS / Flash-Lite TTS | Google | ~$0.0135 / min · ~$0.009 / min ($9/$6 per 1M audio tok) | paid tier only |
| Gemini 2.5 Flash TTS / 2.5 Pro TTS | Google | ~$0.015 / min · ~$0.03 / min | paid tier only |
| gpt-live-1.2 realtime voice | OpenAI | $0.05 / min | OPENAI_API_KEY |
| Sogni generate_speech | Sogni | per billable character (Premium Spark for Seed voices) | not wired to Hermes tts slot |

## Music (music_generate) — active: Sogni music3

| Model | Provider | Price | Access |
|---|---|---|---|
| MiniMax Music 3 (`music3`) | Sogni | Spark, quote in Sogni calculator (no published rate) | **current** |
| ACE-Step 1.5 XL turbo/sft | Sogni | Spark, quote in calculator | Sogni `turbo`/`sft` |
| ACE-Step v1.5 XL SFT | DeepInfra | $0.001 / second of audio (30 s = $0.03, 3 min = $0.18) | DEEPINFRA_API_KEY — needs a DeepInfra music path in the plugin |
| Lyria 4 / 3.5 / 3 Clip | Google | $0.10 / $0.08 per song · $0.04 per 30 s clip | paid tier only |

## Transcription (STT) — active: local Whisper

| Option | Provider | Price | Access |
|---|---|---|---|
| Local Whisper (base) | built-in | **free** | **current** |
| whisper-large-v3-turbo / whisper-medium | DeepInfra | sub-cent per minute of audio | DeepInfra |
| Gemini Transcribe 1 | Google | ~$0.0032 / min | paid tier only |

## Optimization notes (2026-12-26)

- **Video:** `ltx25` is the most expensive Sogni option per clip. `ltx23` (17.5 Spark / 5 s) is ~5× cheaper at 720p for a 5 s shot; DeepInfra LTX-2.3-Fast ($0.03/s) and Wan2.2-T2V ($0.033/s) are comparable.
- **Image:** krea-2-turbo ($0.012/img) is already near the cheap end for quality; Z-Image Turbo (1.6 Spark ≈ $0.008) is the cheaper Sogni pick; DeepInfra FLUX-1-schnell ($0.0005) and SDXL-turbo ($0.0002) are 20–50× cheaper for drafts.
- **Music:** Sogni's music price is quote-only; DeepInfra ACE-Step at $0.001/s ($0.03 per 30 s) is published and likely far cheaper — worth wiring if music volume grows.
- **Voice / STT:** Edge TTS and local Whisper are free — no reason to move.
- Fireworks account has no media-gen models on its model list (LLM/embeddings only). Google key is free tier → Google media models are paid-tier only.
- DeepInfra image + video provider plugins are already built into Hermes (DEEPINFRA_API_KEY present) — switching a slot is `image_gen.provider=deepinfra` / `video_gen.provider=deepinfra` + a model id (needs per-provider model catalog entries).

## Measured 2K image costs (Sogni workflow records, 2026-12-30/31)
- gpt-image-2 (medium, 2K, 1 ref): $0.127 actual (est $0.153)
- seedream-5-5 (2K, 1 ref): $0.042
- qwen (selector 'qwen', 2K, 1 ref): $0.090
- flux-3-klein (render tier, ~1536px, 1 ref): $0.027
- Sketch tier (DeepInfra FLUX-2 klein): ~$0.015
Note: the per-model Spark table above quotes 1K-ish figures; 2K changes the ranking (Qwen > Seedream at 2K).

# GramSetu

GramSetu is a voice-first crop advisory and crop-loss reporting prototype for Hindi and Marathi speakers, powered by a Python FastAPI backend. The primary voice workflow lets farmers file a crop-loss report by speaking—filling the form live, reading it back for voice confirmation or correction, generating SMS/WhatsApp receipts, and logging it for district officer review. Voice calls, the WhatsApp chatbot, the mobile PWA, and the district dashboard share one Python service and persistent store.

## Run the prototype

From the repository root, run:

```sh
docker compose up --build
```

Open [GramSetu on port 3000](http://localhost:3000). You can leave the keys blank and skip creating a `.env` file. To try the main screen without a microphone or paid services, tap a sample utterance in Voice Saathi and read the reply. The call simulator also accepts keypad answers and includes recordings for its sample dialogue. For district access, use the temporary officer key in the startup log.

For a direct Python launch, install the dependencies first:

```sh
python3 -m pip install -r requirements.txt
python3 app.py
```

Run the tests with `python3 -m unittest discover -s tests`. Optional provider settings are listed in `.env.example`.

## Documentation

- [System Architecture & Phased Plan](docs/GramSetu%20Phased%20Plan%20and%20System%20Architecture.md)
- [Voice Assistant Prompt & Behavior Spec](docs/Voice%20Assistant%20Prompt%20and%20Behavior%20Spec.md)
- [Project TODO & Roadmap](docs/TODO.md)

## Try the channels

| Workspace | API prefix | Main operations |
| --- | --- | --- |
| [Voice assistant & crop-loss form](http://localhost:3000/#claim) | `/api/assistant`, `/api/loss`, `/api/ws/voice` | WebSocket `/api/ws/voice`, `POST /api/assistant/start`, `POST /api/assistant/turn`, `GET/POST/DELETE /api/assistant/profile`, `GET /api/assistant/offline-cache`, `POST /api/loss/turn`, `POST /api/loss/reports` |
| [Voice call](http://localhost:3000/#simulator) | `/api/voice` | `POST /incoming` for signed IVR turns, `POST /completed` for a signed post-call SMS preview, `POST /cases` for the browser simulator |
| [WhatsApp chatbot](http://localhost:3000/#helper) | `/api/whatsapp` | `POST /messages` for demo conversation turns, `POST /incoming` for signed Twilio messages, `GET /updates` for approved posts |
| [District dashboard](http://localhost:3000/#officer) | `/api/district` | `POST/GET/DELETE /session`, `GET /state`, `GET /cases/{id}/photo`, `PATCH /cases/{id}` and `POST /posts` |
| [Mobile app](http://localhost:3000/#field) | `/api/mobile` | `POST /assistant/start` and `POST /assistant/turn` for Voice Saathi, `POST /advisories` for fresh guidance, `POST /reports` for offline sync, `GET /updates` and `GET /offline-assets` |

Each channel exposes its own speech status, transcription, translation and synthesis routes. WhatsApp and district also support Wispr dictation. The staff session cookie is scoped to the district API. The shared operational check is `GET /api/health`.

**WhatsApp.** Open the GramSetu conversation. Use chat settings to choose Hindi or Marathi and enter a village, select **Use sample report**, give permission to share the report and send it. The bot can ask follow-up questions, play a recorded reply and attach a photo for staff review. A JSON client can submit this same turn to `POST /api/whatsapp/messages` with `Content-Type: application/json`. Generate a random conversation ID per conversation and reuse a message ID when retrying a turn.

```json
{"conversationId":"8b5cbd75-5d61-4660-9c2b-f4793c46043b","messageId":"turn-1","language":"hi","consent":true,"village":"Khed","text":"When should I water my wheat?"}
```

The reply contains `text`, `language`, `stage`, `choices` and an `audioPath` when a matching recording is available. The optional `photo` field accepts a small JPEG data URL. Browser dictation produces an editable transcript before sending. Active conversations and message deduplication last one hour in memory.

**Mobile app.** In the phone simulator, open **Home → Field settings** to choose the crop, language and village. Open **Notebook** to select sample conditions and record a question. **Activity** holds the journal and inbox. Device controls let you resize the phone or pause report sync. **Hear guidance** calls the advisory API. **Save & share with officer** records permission to sync the question or observation. After offline setup finishes, disconnect, save a question, then reconnect and open **My reports** to read its answer. Daily field guidance is cached by crop, village, language and sample weather scenario. The journal, previously downloaded village advisories and stage checklists remain available offline. For a yield question, enter acreage and previous yield to see an illustrative harvest calculation.

```json
{"question":"When should I water my wheat?","language":"mr","crop":"Wheat","scenario":"dry"}
```

Send this object to `POST /api/mobile/advisories`. For `POST /api/mobile/reports`, add `id`, `village`, `type: "question"` and `shareConsent: true`. Reuse the report ID on retry. The sync response returns the advisory in `case.advice`.

**District dashboard.** Sign in with the officer key printed by the server, or configure `DISTRICT_OFFICER_KEY`. An optional separate `DISTRICT_KVK_KEY` enables KVK staff to review cases and save drafts. The heatmap counts reports by village and channel over a rolling seven days. Three reports of leaf symptoms in a village flag a possible cluster for review. An officer can review the reports, edit a village advisory and approve a simulated SMS, WhatsApp or voice broadcast. Approved posts appear in the farmer feeds. The broadcast record reports zero external sends.

**Prototype data.** The guidance is rule-based, the village readings are synthetic and photos go to human review. Live weather, an agronomist-validated RAG model, image classification, a trained yield model and outbound messaging are roadmap integrations.

## Review the cotton call

1. Open the call simulator. Select the sharing checkbox to include the crop report in the district register, then start a call. Select Hindi with **1** or say “मराठी” for Marathi.
2. Use the microphone to describe yellow, curling cotton leaves. For a repeatable walkthrough, the keypad accepts **1** for the sample problem, **1** for three days, and **1** for small white insects. The other insect answers lead to an uncertain assessment. The demo advice recommends checking more plants and avoiding spray decisions based on yellowing alone.
3. Press **1** to replay the advice or **2** to request a callback. Consent with **1** and say a village name or select the sample village. The simulator uses the synthetic line `DEMO-LINE-01`. Open the officer dashboard to see the request. Declining consent discards the phone and village.
4. Try a noisy call to hear a single question repeated. After two failed answers the helpline offers retry and callback options. Press **\*** during a call to switch languages and resume at the same question.

## Wispr Flow dictation

Set `WISPR_API_KEY` in a local `.env` file and run `docker compose up --build -d`. For a direct Python launch, use `python3 app.py`. Reload the browser after configuring the key.

In **WhatsApp chatbot** or **District dashboard**, select Hindi or Marathi, choose **Dictate with Flow**, speak, and select **Finish dictation**. Recording also ends after 29 seconds. The server sends a 16 kHz mono WAV to Wispr’s REST transcription API using a server-side bearer key. It provides the selected language and English as language hints for mixed speech. The response goes into the editable draft. The helper chooses **Send**. An officer chooses **Review**, then **Approve & share**. [Wispr REST API](https://api-docs.wisprflow.ai/rest_api_transcribe)

When the API key is absent, the editor offers its existing microphone fallback and supports dictation through an installed Wispr Flow shortcut. Microphone access requires localhost or HTTPS and browser permission. The browser WhatsApp conversation and callback queue are local simulations. Bundled call recordings work without service credentials.

## Storage and deployment

The FastAPI service keeps shared cases and officer entries in `.data/state.json`, replacing the file atomically. Docker mounts a named volume at `/app/.data` so records survive container restarts. Run a single application instance per data directory. Direct Python startup listens on loopback. Compose publishes port 3000 on the host by default. District sessions use an HttpOnly cookie and expire after eight hours. Callback numbers are encrypted with AES-256-GCM. Existing plaintext callback fields are migrated when the store opens. Back up the protected data directory, including its contact.key file, as a unit. The prototype does not retain call audio. The demo requests and approved publications stay in the prototype.

| Variable | Purpose |
| --- | --- |
| `DISTRICT_OFFICER_KEY` | Officer login secret. When omitted a temporary key is printed at startup. |
| `DISTRICT_KVK_KEY` | Optional KVK staff login secret for case review and drafting. |
| `PORT` | Browser port. Defaults to 3000. In Compose this selects the published host port. |
| `HOST` | Python server bind address. Defaults to 127.0.0.1 for direct startup. |
| `DATA_DIR` | Directory for the shared JSON store. Defaults to .data alongside the server. |
| `RETENTION_DAYS` | Days before old crop-loss cases and attached field photos are pruned automatically (defaults to `30`). |
| `WISPR_API_KEY` | Wispr Flow developer API key for helper and officer dictation. |
| `BHASHINI_INFERENCE_API_KEY` | Full Inference key for direct speech and translation requests from the server. |
| `BHASHINI_USER_ID` | Bhashini ULCA user ID for optional live speech support. |
| `BHASHINI_API_KEY` | Bhashini ULCA API key for discovery. |
| `BHASHINI_PIPELINE_ID` | Pipeline providing Hindi and Marathi ASR, translation and TTS. |
| `PUBLIC_BASE_URL` | Public HTTPS origin for a configured phone webhook and its audio. |
| `TWILIO_AUTH_TOKEN` | Twilio account token for validating inbound webhook signatures. |

Pass optional credentials in the process environment or in a local, ignored `.env` file used by Compose. For the GramSetu application in Bhashini’s API Key Repository, set the **Inference** value as `BHASHINI_INFERENCE_API_KEY` in the ignored local `.env`. Restart the Python server or recreate the Compose service. The server uses the Dhruva inference endpoint for Hindi and Marathi. [Bhashini authentication](https://bhashini-developer-portal.bhashini.co.in/docs/get-started/authentication) and [model catalog](https://bhashini-developer-portal.bhashini.co.in/docs/get-started/models).

With the existing ULCA credentials, server-side model discovery selects each language's service and obtains the inference credentials. When Marathi transcription succeeds, a translation request can normalize it to Hindi for the dialogue engine. Same-language prompts use speech synthesis. The packaged recordings cover the sample dialogue if a live service is unavailable. [Bhashini pipeline configuration](https://bhashini.gitbook.io/bhashini-apis/pipeline-config-call) and [inference request format](https://bhashini.gitbook.io/bhashini-apis/pipeline-compute-call/request-payload).

## Optional inbound telephone connection

To connect a voice-enabled Twilio line, configure its incoming-call webhook as an HTTP POST to `https://YOUR-HOST/api/voice/incoming`. Set `PUBLIC_BASE_URL` to that exact external origin and supply the matching `TWILIO_AUTH_TOKEN`. Configure the call status callback to POST to `/api/voice/completed` to record a simulated SMS summary when an advised call ends. The original signed `/phone/incoming` address also works for previously configured lines. Forward the webhook and read-only `/audio/` routes over HTTPS. The rest of the workspace can stay private. A working toll-free number requires separate number provisioning and billing with a carrier.

The adapter returns TwiML and verifies the provider signature before processing caller input. It uses the provider's speech recognition and keypad tones, plays the same local-language prompts as the simulator, and gives the caller additional time to inspect leaves. At first contact the caller can select a language to allow the crop report to be saved, or press 0 for an unlogged advisory. It stores caller ID only with callback consent and a village. If caller ID is withheld, the caller can then enter a ten-digit mobile number. Calls under way use transient in-memory sessions. Outbound officer calls remain simulated. [Twilio Gather](https://www.twilio.com/docs/voice/twiml/gather) and [webhook signature validation](https://www.twilio.com/docs/usage/security).

## Optional WhatsApp connection

Point the WhatsApp sender or Twilio Sandbox inbound webhook at `https://YOUR-HOST/api/whatsapp/incoming` with method POST. Use the matching `TWILIO_AUTH_TOKEN` and exact `PUBLIC_BASE_URL`. Send “Hi”, choose the language after the sharing prompt, then send the crop question. The adapter verifies the Twilio signature and keys the temporary conversation by an HMAC of the sender. STOP ends the session.

Supported inbound media are JPEG photos and short Ogg, WAV or MP3 notes, up to 2 MiB. Photos go to staff review. Voice notes require a configured Bhashini model that accepts the audio format. If media is unavailable, the bot asks for a text question or a smaller photo. The adapter serves recording links from the public audio route. [Twilio incoming message fields](https://www.twilio.com/docs/messaging/guides/webhook-request) and [WhatsApp media replies](https://www.twilio.com/docs/whatsapp/tutorial/send-and-receive-media-messages-whatsapp-python).

## Project map

- `app.py` is the FastAPI gateway serving the API and static PWA assets.
- `backend/store.py` handles atomic JSON persistence and AES-256-GCM callback encryption.
- `backend/engines/` contains the crop-loss slot-filling engine (`loss_form.py`), IVR dialogue (`dialogue.py`), and field advice (`field_advice.py`).
- `backend/services/speech.py` handles Wispr Flow dictation and Bhashini ASR/TTS/translation.
- `backend/channels/` contains the thin channel adapters (`loss.py`, `voice.py`, `whatsapp.py`, `mobile.py`, `district.py`, `http.py`).
- `public/` contains the browser workspace (`index.html`, `sw.js`, `manifest.webmanifest`), frontend ES modules (`public/js/`), stylesheets (`public/css/`), audio recordings (`public/audio/`), and artwork (`public/assets/`).
- `tests/` contains the Python `unittest` suite (`test_gramsetu.py`).
# GramSetu

# haaangry iOS app

SwiftUI app for the haaangry feed. See the [main README](../README.md) for what it
does and for the backend it talks to.

## Run

Needs Xcode 26: the deployment target is iOS 26.0. Xcode 16.4 can compile the
project with a warning, but its simulators are too old to run the app.

1. Start the backend.
2. `open HaaangryFrontend.xcodeproj`
3. Pick an iOS 26 simulator and press Cmd-R.

### On a phone

1. Set your team under Signing & Capabilities.
2. Start the backend with `HOST=0.0.0.0 ./run.sh`.
3. Set `APIBaseURL` in `HaaangryFrontend/Info.plist` to `http://<your Mac's IP>:8000`.

Voice orders need the microphone and speech recognition permissions, which iOS asks
for at the first recording.

## Layout

```
HaaangryFrontend/
  HaaangryFrontendApp.swift   entry point
  Views/                      feed, recommendations, recipes, orders, chat, voice, profile
  Stores/                     feed, cart and profile state
  Networking/                 API client, endpoints, fallback samples
  Models/                     types shared with the backend's schemas.py
  Utilities/                  video players, speech, saved orders
  Resources/fixtures/         samples shown when the server cannot be reached
```

`doc/llm_description.txt` is the original hackathon plan; parts of it were never built.

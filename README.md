# haaangry

A TikTok-style iPhone app that turns food videos into orders or recipes. Built at
CalHacks 12.0. Ordering is simulated: no restaurant is contacted and no money moves.

[Watch the demo](https://youtube.com/shorts/qiALzNWwzLU)

- Scroll a vertical feed of short food videos.
- Swipe right: 3 restaurants with 3 dishes each, matched to the video by Claude.
  Tap a dish to order, or open the restaurant's website.
- Swipe left: up to 3 recipe articles and 3 recipe videos, found by Claude.
- Order by chat or by voice, and see past orders in your profile.

| Folder | What it is |
| --- | --- |
| [`HaaangryFrontend/`](HaaangryFrontend/README.md) | iOS app: SwiftUI, AVFoundation, Speech |
| [`haaangry-backend/`](haaangry-backend/README.md) | FastAPI server: feed, matching, recipes, mock orders |

## Run

Start the backend (Python 3.11 or later):

```bash
cd haaangry-backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export ANTHROPIC_API_KEY="<your key>"   # optional, see Limits
./run.sh                                # http://127.0.0.1:8000
```

Then open `HaaangryFrontend/HaaangryFrontend.xcodeproj` in Xcode 26 and run it on
an iOS 26 simulator. To use a phone, see the app's README.

## Test

```bash
cd haaangry-backend && python -m unittest discover -s tests
```

The tests replace Claude with a fake, so they need no key. The app has no tests;
check that it builds:

```bash
xcodebuild -project HaaangryFrontend/HaaangryFrontend.xcodeproj -scheme HaaangryFrontend \
  -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' CODE_SIGNING_ALLOWED=NO build
```

## Limits

- The video files are not in the repository. Until you download them (see the
  backend README), the feed shows two sample cards without video.
- Without `ANTHROPIC_API_KEY`, or when Claude fails, restaurants are matched by
  shared words and the recipe list holds two search links.
- Chat and voice orders use keyword rules and a three-restaurant sample menu, not
  Claude.
- When the server cannot be reached, the app shows bundled samples.
- One fixed profile, no login, and order history is kept only on the phone.
